"""공통 하네스를 ~/.claude에 배포하고, 원하면 지식창고에도 사본을 둔다.

python tools/install.py                 # ~/.claude에 배포 (기존 파일은 ~/.claude/backup/<시각>/에 보관)
python tools/install.py --vault <폴더>  # 지식창고 폴더에도 레포 사본을 덮어쓴다
python tools/install.py --dry-run       # 무엇을 바꿀지만 보여 준다
"""
import argparse
import datetime
import json
import os
import shutil

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
GLOBAL = os.path.join(REPO, "global")
HOME = os.path.join(os.path.expanduser("~"), ".claude")
ITEMS = ["CLAUDE.md", "rules", "hooks", "skills", "agents"]  # settings.json은 합쳐서 쓴다


def merge_settings(old, new):
    """사용자 기존 설정은 남기고, 권한은 합치고, hk.py hook은 새 것으로 바꾼다."""
    out = dict(old)
    perms = out.setdefault("permissions", {})
    for k, v in new.get("permissions", {}).items():
        perms[k] = sorted(set(perms.get(k, [])) | set(v))
    hooks = out.setdefault("hooks", {})
    for event, groups in new.get("hooks", {}).items():
        kept = [g for g in hooks.get(event, []) if not any("hk.py" in h.get("command", "") for h in g.get("hooks", []))]
        hooks[event] = kept + groups
    return out


def install(dry):
    stamp = datetime.datetime.now().strftime("%Y%m%d-%H%M%S")
    backup = os.path.join(HOME, "backup", stamp)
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
    merged = merge_settings(old, json.load(open(os.path.join(GLOBAL, "settings.json"), encoding="utf-8")))
    print(("[dry] " if dry else "") + "settings.json 합치기: hook %d개 그룹" % sum(len(v) for v in merged["hooks"].values()))
    if not dry:
        if os.path.exists(path):
            os.makedirs(backup, exist_ok=True)
            shutil.copy2(path, backup)
        json.dump(merged, open(path, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
        print("보관: " + backup if os.path.isdir(backup) else "보관할 기존 파일 없음")


def to_vault(vault, dry):
    dst = os.path.join(vault, "ai_harness")
    print(("[dry] " if dry else "") + "레포 사본 -> " + dst)
    if dry:
        return
    shutil.rmtree(dst, ignore_errors=True)
    shutil.copytree(REPO, dst, ignore=shutil.ignore_patterns(".git", "__pycache__", "*.pyc", "state"))


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--vault")
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args()
    install(a.dry_run)
    if a.vault:
        to_vault(a.vault, a.dry_run)
