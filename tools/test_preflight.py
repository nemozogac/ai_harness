"""사전점검 테스트. python tools/test_preflight.py

임시 홈에 설치해서 돌린다. 진짜 ~/.claude는 건드리지 않고, 네트워크도 쓰지 않는다 (레포 최신 커밋은 캐시로 정한다).
"""
import datetime
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


class Preflight(unittest.TestCase):
    def setUp(self):
        self.home = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.home, True)
        self.env = dict(os.environ, HOME=self.home, USERPROFILE=self.home, PYTHONUTF8="1", PYTHONDONTWRITEBYTECODE="1")
        self.claude = os.path.join(self.home, ".claude")
        self.run_py(os.path.join(REPO, "tools", "install.py"))
        self.record = self.load("state/harness_installed.json")
        self.record["dirty"] = False  # 개발 중에 돌려도 결과가 같게
        self.save("state/harness_installed.json", self.record)
        self.remote(self.record["commit"])
        # 외부 스킬은 받지 않고 시험용 폴더를 기준으로 삼는다
        self.write("skills/demo/SKILL.md", "demo\n")
        env = self.load("hooks/environment.json")
        env["external_skills"] = {"demo": {"source": "https://example.com/demo", "folder": "demo", "commit": "abc", "sha": self.demo_sha()}}
        env["catalog"] = [{"purpose": "시험", "skills": ["demo"], "from": "external"}]
        self.save("hooks/environment.json", env)
        self.record["files"].pop("hooks/environment.json")
        self.save("state/harness_installed.json", self.record)

    def run_py(self, *args, ok=(0,)):
        r = subprocess.run([sys.executable, *args], capture_output=True, env=self.env)
        self.assertIn(r.returncode, ok, r.stderr.decode("utf-8", "replace"))
        return r.stdout.decode("utf-8")

    def path(self, rel):
        return os.path.join(self.claude, rel)

    def load(self, rel):
        with open(self.path(rel), encoding="utf-8") as f:
            return json.load(f)

    def write(self, rel, text):
        os.makedirs(os.path.dirname(self.path(rel)), exist_ok=True)
        with open(self.path(rel), "w", encoding="utf-8", newline="") as f:
            f.write(text)

    def save(self, rel, obj):
        self.write(rel, json.dumps(obj, ensure_ascii=False))

    def remote(self, commit):
        self.save("state/harness_remote.json", {"date": datetime.date.today().isoformat(), "commit": commit})

    def demo_sha(self):
        code = "import sys; sys.path.insert(0, sys.argv[1]); import preflight; print(preflight.folder_digest(sys.argv[2]))"
        return self.run_py("-c", code, self.path("hooks"), self.path("skills/demo")).strip()

    def hook(self):
        return self.run_py(self.path("hooks/preflight.py"), "--hook")

    def assertTold(self, text):
        msg = json.loads(self.hook())
        self.assertIn(text, msg["systemMessage"])
        self.assertIn(text, msg["hookSpecificOutput"]["additionalContext"])

    def test_same_is_silent(self):
        self.assertEqual(self.hook(), "")
        self.assertIn("기준과 같음", self.run_py(self.path("hooks/preflight.py")))

    def test_line_endings_ignored(self):
        with open(self.path("CLAUDE.md"), "rb") as f:
            text = f.read().replace(b"\r\n", b"\n").decode("utf-8")
        self.write("CLAUDE.md", text.replace("\n", "\r\n"))
        self.assertEqual(self.hook(), "")

    def test_common_file_missing_and_changed(self):
        os.remove(self.path("hooks/hk.py"))
        self.write("CLAUDE.md", "다른 내용\n")
        self.assertTold("공통 파일 없음: hooks/hk.py")
        self.assertTold("설치 뒤 바뀐 공통 파일: CLAUDE.md")

    def test_external_skill_missing(self):
        shutil.rmtree(self.path("skills/demo"))
        self.assertTold("외부 스킬 없음: demo")
        self.assertIn("git clone https://example.com/demo", self.run_py(self.path("hooks/preflight.py"), ok=(1,)))

    def test_external_skill_changed(self):
        self.write("skills/demo/SKILL.md", "changed\n")
        self.assertTold("외부 스킬 내용이 기준과 다름: demo")

    def test_replaced_and_unknown_skill(self):
        self.write("skills/archify/SKILL.md", "old\n")
        self.write("skills/other/SKILL.md", "x\n")
        self.assertTold("옛 스킬 archify → diagram-design")
        self.assertTold("기준 목록에 없는 스킬: other")

    def test_repo_moved_on(self):
        self.remote("f" * 40)
        self.assertTold("공통 하네스가 레포 최신과 다르다")

    def test_settings_lost(self):
        s = self.load("settings.json")
        s["hooks"].pop("PreToolUse")
        s["permissions"]["deny"] = []
        self.save("settings.json", s)
        self.assertTold("hook 연결이 빠짐: PreToolUse")
        self.assertTold("권한 deny")

    def test_no_record(self):
        os.remove(self.path("state/harness_installed.json"))
        self.assertTold("설치 기록이 없다")

    def test_broken_list_is_reported(self):
        self.write("hooks/environment.json", "{")
        self.assertTold("사전점검을 끝내지 못했다")

    def test_reinstall_does_not_duplicate_hook(self):
        self.run_py(os.path.join(REPO, "tools", "install.py"))
        self.assertEqual(len(self.load("settings.json")["hooks"]["SessionStart"]), 1)

    def test_hooks_use_platform_python(self):
        want = "python " if os.name == "nt" else "python3 "
        groups = [g for event in self.load("settings.json")["hooks"].values() for g in event]
        commands = [h["command"] for g in groups for h in g["hooks"]]
        self.assertTrue(commands)
        self.assertEqual([c for c in commands if not c.startswith(want)], [])

    def test_g1_uses_project_venv(self):
        proj = os.path.join(self.home, "proj")
        self.run_py("-m", "venv", "--without-pip", os.path.join(proj, ".venv"))
        code = "import os, sys; sys.exit(os.path.basename(os.path.dirname(sys.prefix)) != 'proj')"
        os.makedirs(os.path.join(proj, ".claude"))
        with open(os.path.join(proj, ".claude", "harness.json"), "w", encoding="utf-8") as f:
            json.dump({"checks": [{"match": r"\.py$", "cmd": ["{python}", "-c", code]}]}, f)
        data = {"cwd": proj, "tool_input": {"file_path": os.path.join(proj, "a.py"), "content": "x = 1\n"}}
        r = subprocess.run([sys.executable, self.path("hooks/hk.py"), "post_edit"], input=json.dumps(data).encode("utf-8"), capture_output=True, env=self.env)
        self.assertIn("G1 통과", r.stdout.decode("utf-8"))

    def test_catalog_covers_common_skills(self):
        with open(os.path.join(REPO, "global", "hooks", "environment.json"), encoding="utf-8") as f:
            listed = {s for c in json.load(f)["catalog"] if c["from"] == "common" for s in c["skills"]}
        self.assertEqual(listed, set(os.listdir(os.path.join(REPO, "global", "skills"))))


if __name__ == "__main__":
    unittest.main()
