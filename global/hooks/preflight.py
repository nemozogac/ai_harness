"""PC 사전점검: 이 PC의 ~/.claude가 공통 하네스 기준과 같은지 본다. 고치거나 설치하지 않는다.

python ~/.claude/hooks/preflight.py         # 전체 결과, 설치 명령, 목적별 스킬 목록
python ~/.claude/hooks/preflight.py --hook  # 세션 시작용. 다를 때만 JSON으로 알린다

기준은 둘이다: install.py가 남긴 설치 기록(state/harness_installed.json)과 environment.json(외부 스킬).
종료 코드: 0 같음 / 1 다른 것이 있음 (--hook은 세션을 막지 않도록 항상 0)
"""
import datetime
import hashlib
import json
import os
import subprocess
import sys

PY = "python" if os.name == "nt" else "python3"  # 리눅스에는 python 명령이 없을 수 있다
HOME = os.path.join(os.path.expanduser("~"), ".claude")
RECORD = os.path.join(HOME, "state", "harness_installed.json")
REMOTE_CACHE = os.path.join(HOME, "state", "harness_remote.json")
ENV_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "environment.json")
FROM = {"common": "공통 하네스", "external": "외부 레포", "account": "Claude 계정 (이 점검으로는 확인 못 함)"}


def load(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def digest(path):
    """줄바꿈 차이는 무시한다 (Windows와 리눅스에서 같은 값)."""
    with open(path, "rb") as f:
        return hashlib.sha256(f.read().replace(b"\r\n", b"\n")).hexdigest()


def folder_digest(folder):
    h = hashlib.sha256()
    files = []
    for root, dirs, names in os.walk(folder):
        dirs[:] = [d for d in dirs if d != "__pycache__"]
        files += [os.path.join(root, n) for n in names if not n.endswith(".pyc") and n != "LICENSE"]
    for rel, p in sorted((os.path.relpath(p, folder).replace(os.sep, "/"), p) for p in files):
        h.update(("%s %s\n" % (rel, digest(p))).encode("utf-8"))
    return h.hexdigest()[:16]


def remote_commit(repo):
    """레포 최신 커밋. 하루 한 번만 묻는다. 확인하지 못하면 None."""
    today = datetime.date.today().isoformat()
    try:
        c = load(REMOTE_CACHE)
        if c["date"] == today:
            return c["commit"]
    except (OSError, ValueError, KeyError):
        pass
    env = dict(os.environ, GIT_TERMINAL_PROMPT="0", GCM_INTERACTIVE="never")
    try:
        r = subprocess.run(["git", "ls-remote", repo, "refs/heads/main"], capture_output=True, text=True, timeout=10, env=env)
    except (OSError, subprocess.TimeoutExpired):
        return None
    if r.returncode or not r.stdout.strip():
        return None
    commit = r.stdout.split()[0]
    with open(REMOTE_CACHE, "w", encoding="utf-8") as f:
        json.dump({"date": today, "commit": commit}, f)
    return commit


def check_common(env):
    """(다른 것, 확인 못 한 것)"""
    if not os.path.exists(RECORD):
        return ["공통 하네스 설치 기록이 없다. 레포에서 install.py를 한 번 돌린다"], []
    rec = load(RECORD)
    diffs, unknown = [], []
    for rel, sha in rec["files"].items():
        p = os.path.join(HOME, rel)
        if not os.path.exists(p):
            diffs.append("공통 파일 없음: " + rel)
        elif digest(p) != sha:
            diffs.append("설치 뒤 바뀐 공통 파일: " + rel)
    try:
        now = load(os.path.join(HOME, "settings.json"))
    except (OSError, ValueError):
        now = {}
    for kind, want in rec["settings"].get("permissions", {}).items():
        lost = set(want) - set(now.get("permissions", {}).get(kind, []))
        if lost:
            diffs.append("settings.json 권한 %s에서 %d개 빠짐" % (kind, len(lost)))
    for event, groups in rec["settings"].get("hooks", {}).items():
        if any(g not in now.get("hooks", {}).get(event, []) for g in groups):
            diffs.append("settings.json에 공통 hook 연결이 빠짐: " + event)
    if rec["dirty"]:
        diffs.append("커밋하지 않은 레포로 설치했다. 다른 PC와 다를 수 있다")
    latest = remote_commit(env["repo"])
    if latest is None:
        unknown.append("레포 최신 버전을 확인하지 못했다 (네트워크 또는 로그인)")
    elif latest != rec["commit"]:
        diffs.append("공통 하네스가 레포 최신과 다르다 (이 PC %s, 레포 %s). 레포를 받아 install.py를 돌린다" % (rec["commit"][:7], latest[:7]))
    return diffs, unknown


def check_skills(env):
    base = os.path.join(HOME, "skills")
    here = {d for d in (os.listdir(base) if os.path.isdir(base) else []) if os.path.exists(os.path.join(base, d, "SKILL.md"))}
    common = {s for s in os.listdir(base) if os.path.exists(RECORD) and "skills/%s/SKILL.md" % s in load(RECORD)["files"]} if here else set()
    diffs, install = [], []
    for name, want in env["external_skills"].items():
        if name not in here:
            diffs.append("외부 스킬 없음: " + name)
            install.append(name)
        elif folder_digest(os.path.join(base, name)) != want["sha"]:
            diffs.append("외부 스킬 내용이 기준과 다름: " + name)
            install.append(name)
    for name in sorted(here - common - set(env["external_skills"])):
        new = env["replaced_skills"].get(name)
        diffs.append("옛 스킬 %s → %s로 바꾼다" % (name, new) if new else "기준 목록에 없는 스킬: %s (계속 쓰면 environment.json에 더한다)" % name)
    return diffs, install


def commands(name, s):
    if os.name == "nt":
        return ['git clone %s "$env:TEMP\\%s"' % (s["source"], name),
                'git -C "$env:TEMP\\%s" checkout %s' % (name, s["commit"]),
                'New-Item -ItemType Directory -Force "$HOME\\.claude\\skills", "$HOME\\.claude\\skills_backup" | Out-Null',
                'if (Test-Path "$HOME\\.claude\\skills\\{0}") {{ Move-Item "$HOME\\.claude\\skills\\{0}" "$HOME\\.claude\\skills_backup\\{0}-$(Get-Date -Format yyyyMMdd-HHmmss)" }}'.format(name),
                'Copy-Item -Recurse "$env:TEMP\\%s\\%s" "$HOME\\.claude\\skills\\%s"' % (name, s["folder"].replace("/", "\\"), name)]
    return ["git clone %s /tmp/%s" % (s["source"], name),
            "git -C /tmp/%s checkout %s" % (name, s["commit"]),
            "mkdir -p ~/.claude/skills ~/.claude/skills_backup",
            "[ -e ~/.claude/skills/{0} ] && mv ~/.claude/skills/{0} ~/.claude/skills_backup/{0}-$(date +%Y%m%d-%H%M%S)".format(name),
            "cp -r /tmp/%s/%s ~/.claude/skills/%s" % (name, s["folder"], name)]


def run_hook():
    try:
        env = load(ENV_FILE)
        diffs, unknown = check_common(env)
        diffs += check_skills(env)[0]
    except (OSError, ValueError, KeyError) as e:
        diffs, unknown = ["사전점검을 끝내지 못했다: %r" % e], []
    if not diffs and not unknown:
        return
    text = "PC 사전점검: 기준과 다른 것 %d건, 확인 못 한 것 %d건\n" % (len(diffs), len(unknown)) + "\n".join("- " + d for d in diffs + unknown)
    guide = text + ("\n첫 답에서 사용자에게 위 내용을 짧게 알린다. 설치·배포는 사용자가 직접 한다. "
                    "설치 명령은 `%s ~/.claude/hooks/preflight.py`로 본다." % PY)
    print(json.dumps({"systemMessage": text, "hookSpecificOutput": {"hookEventName": "SessionStart", "additionalContext": guide}}, ensure_ascii=False))


def report():
    env = load(ENV_FILE)
    diffs, unknown = check_common(env)
    more, install = check_skills(env)
    diffs += more
    print("다른 것 %d건" % len(diffs) if diffs else "기준과 같음")
    for d in diffs:
        print("- " + d)
    for u in unknown:
        print("- 확인 못 함: " + u)
    for name in install:
        print("\n[%s 설치]" % name)
        print("\n".join(commands(name, env["external_skills"][name])))
    print("\n[목적별 스킬]")
    for c in env["catalog"]:
        src = " ".join(env["external_skills"][s]["source"] for s in c["skills"]) if c["from"] == "external" else FROM[c["from"]]
        print("- %s: %s · %s" % (c["purpose"], ", ".join(c["skills"]), src))
    return 1 if diffs else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    if "--hook" in sys.argv[1:]:
        run_hook()
    else:
        sys.exit(report())
