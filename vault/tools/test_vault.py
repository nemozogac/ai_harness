"""지식창고 도구 테스트. python vault/tools/test_vault.py

임시 폴더에 회사 볼트와 개인 볼트를 만들어 새 볼트 → 새 프로젝트 → 반출 검사 → 묶음 → 판정표 → 옮김 → 다시 가져오기를 돌린다.
"""
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path

TOOLS = Path(__file__).resolve().parent


def run(script, *args):
    r = subprocess.run([sys.executable, str(TOOLS / script), *map(str, args)], capture_output=True, text=True,
                       env=dict(os.environ, PYTHONUTF8="1", PYTHONDONTWRITEBYTECODE="1"))
    return r.returncode, r.stdout + r.stderr


def write(path, text):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


CARD = """---
description: "기구학 카드"
status: completed
created: 2026-01-01
updated: 2026-01-01
tags:
  - robotics
projects:
  - "[[120_001_line_tracer/report|120_001_line_tracer]]"
related: []
source: "교재"
aliases: []
code: []
verified: false
---
# 기구학
![사진|200](../../../4_Archive/A_300_Images/a_301_photos/a_301_001_사진.png)
"""


class VaultFlow(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.tmp, True)
        self.work, self.home = self.tmp / "work", self.tmp / "home"
        code, out = run("new_vault.py", self.work, "--name", "회사 볼트", "--org", "acme", "--company", "120_acme")
        self.assertEqual(code, 0, out)
        code, out = run("new_vault.py", self.home, "--name", "개인 볼트", "--company", "120_acme")
        self.assertEqual(code, 0, out)

    def test_new_vault_refuses_non_empty(self):
        code, out = run("new_vault.py", self.work, "--name", "x")
        self.assertNotEqual(code, 0)
        self.assertIn("비어 있지 않다", out)

    def test_new_vault_fills_placeholders(self):
        for f in self.work.rglob("*.md"):
            if "templates/" not in f.as_posix():
                self.assertNotIn("{{", f.read_text(encoding="utf-8"), f)
        self.assertIn("`acme`", (self.work / "2_Projects/000_Guide/001_obsidian_manage_guide/tag_list.md").read_text(encoding="utf-8"))

    def test_new_project_numbers(self):
        run("new_project.py", self.work, "2_Projects/100_Company_main/120_acme", "line_tracer")
        code, out = run("new_project.py", self.work, "2_Projects/100_Company_main/120_acme", "vision")
        self.assertEqual(code, 0, out)
        report = (self.work / "2_Projects/100_Company_main/120_acme/120_002_vision/report.md").read_text(encoding="utf-8")
        self.assertIn("org: acme", report)
        self.assertNotIn("<%", report)
        self.assertIn("[[a_102_001_process|process]]", report)
        proc = (self.work / "4_Archive/A_100_Project_changelog/a_102_vision/a_102_001_process.md").read_text(encoding="utf-8")
        self.assertIn('"[[120_002_vision/report|120_002_vision]]"', proc)
        code, out = run("new_project.py", self.work, "2_Projects/200_Company_side", "notes", "--free")
        self.assertEqual(code, 0, out)
        self.assertTrue((self.work / "2_Projects/200_Company_side/201_notes/main.md").is_file())

    def make_company_content(self):
        run("new_project.py", self.work, "2_Projects/100_Company_main/120_acme", "line_tracer")
        card = self.work / "3_Resources/R_100_Engineering/r_101_robotics/r_101_001_기구학.md"
        write(card, CARD)
        img = self.work / "4_Archive/A_300_Images/a_301_photos/a_301_001_사진.png"
        img.parent.mkdir(parents=True)
        img.write_bytes(b"\x89PNG fake")
        rep = self.work / "2_Projects/100_Company_main/120_acme/120_001_line_tracer/report.md"
        rep.write_text(rep.read_text(encoding="utf-8") + "\n이론: [[r_101_001_기구학]]\n", encoding="utf-8")
        write(self.work / "export_list.txt", "# 고른 것\n2_Projects/100_Company_main/120_acme/120_001_line_tracer\n"
              "4_Archive/A_100_Project_changelog/a_101_line_tracer\n3_Resources/R_100_Engineering/r_101_robotics\n"
              "4_Archive/A_300_Images/a_301_photos\n0_Core/Home.md\n")
        return card

    def export(self, *extra):
        return run("export_bundle.py", self.work, "--out", self.tmp / "out", *extra)

    def test_export_blocks_secrets_and_unchecked_binaries(self):
        card = self.make_company_content()
        card.write_text(CARD + "\nrobot ip 192.168.30.1, token: abcdef\n", encoding="utf-8")
        write(self.work / "export_rules.json", json.dumps({"deny_words": ["ProjectFalcon"]}))
        write(self.work / "3_Resources/R_100_Engineering/r_101_robotics/r_101_002_메모.md", "고객 projectfalcon 일정\n")
        code, out = self.export("--check")
        self.assertEqual(code, 1, out)
        for word in ("내부 IP", "비밀 값", "금지어", "내용 검사 못 함", "0_Core/Home.md"):
            self.assertIn(word, out)
        self.assertNotIn("192.168.30.1", out)  # 걸린 값은 가려서 보인다
        self.assertFalse((self.tmp / "out").exists())

    def stage(self):
        z = next((self.tmp / "out").glob("*.zip"))
        code, out = run("import_bundle.py", "stage", z, "--vault", self.home, "--work", self.tmp / "imp")
        self.assertEqual(code, 0, out)
        table = sorted((self.home / "1_Inbox").glob("import_*.md"))[-1]
        return table, out

    def judge(self, table, verdicts):
        lines = []
        for line in table.read_text(encoding="utf-8").splitlines():
            c = re.split(r"(?<!\\)\|", line)
            if len(c) == 8 and c[1].strip().isdigit():
                kind = c[4].strip()
                c[6] = " %s " % verdicts.get(kind, "")
                line = "|".join(c)
            lines.append(line)
        table.write_text("\n".join(lines) + "\n", encoding="utf-8")

    def test_round_trip(self):
        card = self.make_company_content()
        # 개인 볼트에는 이미 같은 회사 프로젝트 하나, 같은 이름 묶음, 프로젝트 이력 묶음 하나가 있다
        run("new_project.py", self.home, "2_Projects/100_Company_main/120_acme", "older")
        write(self.home / "3_Resources/R_100_Engineering/r_101_robotics/r_101_001_다른_카드.md", "x\n")
        code, out = self.export("--with-binaries")
        self.assertEqual(code, 0, out)
        names = zipfile.ZipFile(next((self.tmp / "out").glob("*.zip"))).namelist()
        self.assertNotIn("files/0_Core/Home.md", names)

        table, out = self.stage()
        text = table.read_text(encoding="utf-8")
        self.assertIn("`2_Projects/100_Company_main/120_acme/120_002_line_tracer/report.md`", text)
        self.assertIn("`4_Archive/A_100_Project_changelog/a_102_line_tracer/a_102_001_process.md`", text)
        self.assertIn("`3_Resources/R_100_Engineering/r_101_robotics/r_101_002_기구학.md`", text)
        self.assertIn("새 묶음", text)  # a_301_photos는 개인 볼트에 없다
        self.assertFalse((self.home / "2_Projects/100_Company_main/120_acme/120_002_line_tracer").exists())  # stage는 옮기지 않는다

        self.judge(table, {"새로": "옮김"})
        code, out = run("import_bundle.py", "apply", table, "--vault", self.home)
        self.assertEqual(code, 0, out)
        rep = (self.home / "2_Projects/100_Company_main/120_acme/120_002_line_tracer/report.md").read_text(encoding="utf-8")
        self.assertIn("[[r_101_002_기구학]]", rep)
        self.assertIn("[[a_102_001_process|process]]", rep)
        new_card = self.home / "3_Resources/R_100_Engineering/r_101_robotics/r_101_002_기구학.md"
        c = new_card.read_text(encoding="utf-8")
        self.assertIn("[[120_002_line_tracer/report|120_002_line_tracer]]", c)
        self.assertIn("(../../../4_Archive/A_300_Images/a_301_photos/a_301_001_%EC%82%AC%EC%A7%84.png)", c)
        self.assertTrue((self.home / "4_Archive/A_300_Images/a_301_photos/a_301_001_사진.png").is_file())
        self.assertIn(self.work.joinpath(".vault.json").read_text(encoding="utf-8").split('"')[3], (self.home / ".import_map.json").read_text(encoding="utf-8"))

        # 회사 볼트에서 카드를 고치고 다시 가져오면 같은 자리에 '갱신'으로 나온다
        card.write_text(CARD + "\n덧붙인 내용\n", encoding="utf-8")
        shutil.rmtree(self.tmp / "out")
        table.unlink()
        self.assertEqual(self.export("--with-binaries")[0], 0)
        table, out = self.stage()
        self.assertIn("갱신 1", out)
        self.assertIn("새로 0", out)
        self.judge(table, {"갱신": "덮어씀"})
        code, out = run("import_bundle.py", "apply", table, "--vault", self.home)
        self.assertEqual(code, 0, out)
        self.assertIn("덧붙인 내용", new_card.read_text(encoding="utf-8"))
        self.assertEqual(len(list((self.tmp / "imp").rglob("replaced/**/r_101_002_기구학.md"))), 1)

    def test_apply_refuses_overwrite_without_verdict(self):
        self.make_company_content()
        self.assertEqual(self.export("--with-binaries")[0], 0)
        table, _ = self.stage()
        self.judge(table, {"새로": "옮김"})
        # 판정과 옮김 사이에 개인 볼트에 같은 자리 파일이 생겼다
        write(self.home / "3_Resources/R_100_Engineering/r_101_robotics/r_101_001_기구학.md", "개인 노트\n")
        code, out = run("import_bundle.py", "apply", table, "--vault", self.home)
        self.assertEqual(code, 1, out)
        self.assertIn("이미 있다", out)
        self.assertEqual((self.home / "3_Resources/R_100_Engineering/r_101_robotics/r_101_001_기구학.md").read_text(encoding="utf-8"), "개인 노트\n")


if __name__ == "__main__":
    unittest.main()
