"""공통 하네스를 ~/.claude에 배포하고, 원하면 지식창고에도 사본을 둔다.

python tools/install.py                 # ~/.claude에 배포 (기존 파일은 ~/.claude/backup/<시각>/에 보관)
python tools/install.py --vault <폴더>  # 지식창고 하네스 노트도 다시 만든다 (tools/vault_notes.py)
python tools/install.py --dry-run       # 무엇을 바꿀지만 보여 준다
"""
import argparse
import datetime
import json
import os
import shutil
import subprocess
import sys

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
GLOBAL = os.path.join(REPO, "global")
HOME = os.path.join(os.path.expanduser("~"), ".claude")
sys.path.insert(0, os.path.join(GLOBAL, "hooks"))
from preflight import PY, RECORD, digest  # noqa: E402

OUR_HOOKS = ("hk.py", "preflight.py")
ITEMS = ["CLAUDE.md", "rules", "hooks", "skills", "agents"]  # settings.json은 합쳐서 쓴다


def for_platform(settings):
    """공통 hook 명령의 python을 이 PC의 운영체제에 맞는 이름으로 바꾼다."""
    for groups in settings["hooks"].values():
        for h in (h for g in groups for h in g["hooks"]):
            h["command"] = PY + h["command"].removeprefix("python")
    return settings


def merge_settings(old, new):
    """사용자 기존 설정은 남기고, 권한은 합치고, 공통 hook은 새 것으로 바꾼다."""
    out = dict(old)
    perms = out.setdefault("permissions", {})
    for k, v in new.get("permissions", {}).items():
        perms[k] = sorted(set(perms.get(k, [])) | set(v))
    hooks = out.setdefault("hooks", {})
    for event, groups in new.get("hooks", {}).items():
        kept = [g for g in hooks.get(event, []) if not any(n in h.get("command", "") for h in g.get("hooks", []) for n in OUR_HOOKS)]
        hooks[event] = kept + groups
    return out


def git(*args):
    return subprocess.run(["git", "-c", "safe.directory=*", "-C", REPO, *args], capture_output=True, text=True, check=True).stdout.strip()


def write_record(settings):
    """사전점검(preflight.py)이 비교할 설치 기록을 남긴다."""
    files = {}
    for name in ITEMS:
        src = os.path.join(GLOBAL, name)
        paths = [src] if os.path.isfile(src) else [os.path.join(root, f) for root, _, fs in os.walk(src) for f in fs if not f.endswith(".pyc")]
        files.update({os.path.relpath(p, GLOBAL).replace(os.sep, "/"): digest(p) for p in paths})
    os.makedirs(os.path.dirname(RECORD), exist_ok=True)
    with open(RECORD, "w", encoding="utf-8") as f:
        json.dump({"commit": git("rev-parse", "HEAD"), "dirty": bool(git("status", "--porcelain")), "files": files, "settings": settings},
                  f, ensure_ascii=False, indent=2)


def install(dry):
    stamp = datetime.datetime.now().strftime("%Y%m%d-%H%M%S")
    backup = os.path.join(HOME, "backup", stamp)
    if not dry:
        os.makedirs(HOME, exist_ok=True)  # 새 PC에는 ~/.claude가 없을 수 있다
    for name in ITEMS:
        src, dst = os.path.join(GLOBAL, name), os.path.join(HOME, name)
        print(("[dry] " if dry else "") + "%s -> %s" % (src, dst))
        if dry:
            continue
        if os.path.exists(dst):
            shutil.copytree(dst, os.path.join(backup, name)) if os.path.isdir(dst) else (os.makedirs(backup, exist_ok=True), shutil.copy2(dst, backup))
        if os.path.isdir(src):
            for root, _, files in os.walk(src):
                rel = os.path.relpath(root, src)
                os.makedirs(os.path.join(dst, rel), exist_ok=True)
                for f in files:
                    if not f.endswith(".pyc"):
                        shutil.copy2(os.path.join(root, f), os.path.join(dst, rel, f))
        else:
            shutil.copy2(src, dst)
    path = os.path.join(HOME, "settings.json")
    old = json.load(open(path, encoding="utf-8")) if os.path.exists(path) else {}
    common = for_platform(json.load(open(os.path.join(GLOBAL, "settings.json"), encoding="utf-8")))
    merged = merge_settings(old, common)
    print(("[dry] " if dry else "") + "settings.json 합치기: hook %d개 그룹" % sum(len(v) for v in merged["hooks"].values()))
    if not dry:
        if os.path.exists(path):
            os.makedirs(backup, exist_ok=True)
            shutil.copy2(path, backup)
        with open(path, "w", encoding="utf-8") as f:
            json.dump(merged, f, ensure_ascii=False, indent=2)
        write_record(common)
        print("보관: " + backup if os.path.isdir(backup) else "보관할 기존 파일 없음")


def to_vault(vault, dry):
    """지식창고 하네스 노트를 다시 만든다 (tools/vault_notes.py)."""
    import subprocess, sys
    cmd = [sys.executable, os.path.join(REPO, "tools", "vault_notes.py"), vault] + (["--dry-run"] if dry else [])
    subprocess.run(cmd, check=True)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--vault")
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args()
    install(a.dry_run)
    if a.vault:
        to_vault(a.vault, a.dry_run)
