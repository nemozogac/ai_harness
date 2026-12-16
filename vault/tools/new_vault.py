"""새 지식창고(옵시디언 볼트)를 ai_harness의 뼈대로 만든다. 회사 PC처럼 개인 볼트와 떨어진 곳에 같은 방식의 볼트가 필요할 때 쓴다.

python vault/tools/new_vault.py <새 볼트 폴더> --name <홈 화면 제목> [--org <org 값>] [--company <회사 묶음 폴더, 예 120_acme>]

폴더는 비어 있거나 .obsidian만 있어야 한다. 이미 있는 볼트를 덮어쓰지 않는다.
--company를 주면 2_Projects/100_Company_main/<묶음>/을 만든다. 개인 볼트에 같은 회사 묶음이 있으면 같은 이름을 쓴다 (가져올 때 이름으로 맞춘다).
"""
import argparse
import datetime
import json
import re
import shutil
import subprocess
import sys
import uuid
from pathlib import Path

KIT = Path(__file__).resolve().parents[1]
SKELETON = KIT / "skeleton"
FOLDERS = ["2_Projects/100_Company_main", "2_Projects/200_Company_side",
           "3_Resources/R_100_Engineering", "3_Resources/R_200_Computer_and_AI", "3_Resources/R_300_Coding",
           "3_Resources/R_700_Sensor_and_module",
           "4_Archive/A_100_Project_changelog", "4_Archive/A_200_Documents", "4_Archive/A_300_Images",
           "4_Archive/A_400_Videos", "4_Archive/A_500_Audio", "4_Archive/A_600_Links", "4_Archive/A_700_Programs"]


def kit_commit():
    try:
        return subprocess.run(["git", "-c", "safe.directory=*", "-C", str(KIT), "rev-parse", "--short", "HEAD"],
                              capture_output=True, text=True, check=True).stdout.strip()
    except (OSError, subprocess.CalledProcessError):
        return "알 수 없음"


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument("target", type=Path)
    a.add_argument("--name", required=True, help="홈 화면 제목")
    a.add_argument("--org", help="이 볼트 프로젝트의 org 값 (영어 소문자, 예: acme)")
    a.add_argument("--company", help="회사 묶음 폴더 이름 (예: 120_acme)")
    o = a.parse_args()
    if o.org and not re.fullmatch(r"[a-z0-9][a-z0-9-]*", o.org):
        sys.exit("org 값은 영어 소문자·숫자·-만 쓴다: %s" % o.org)
    if o.company and not re.fullmatch(r"\d{3}_[a-z0-9_]+", o.company):
        sys.exit("회사 묶음 폴더는 '세 자리 번호_영어 snake_case'다 (예: 120_acme): %s" % o.company)
    t = o.target.resolve()
    if t.exists() and any(p.name != ".obsidian" for p in t.iterdir()):
        sys.exit("폴더가 비어 있지 않다. 이미 있는 볼트를 덮어쓰지 않는다: %s" % t)

    vid = uuid.uuid4().hex
    today = datetime.date.today().isoformat()
    values = {"{{DATE}}": today, "{{VAULT_ID}}": vid, "{{KIT_COMMIT}}": kit_commit(), "{{VAULT_NAME}}": o.name}
    shutil.copytree(SKELETON, t, dirs_exist_ok=True)
    for f in t.rglob("*.md"):
        if "003_templates/templates" in f.as_posix():
            continue  # 틀의 Templater 표시는 그대로 둔다
        text = f.read_text(encoding="utf-8")
        for k, v in values.items():
            text = text.replace(k, v)
        f.write_text(text, encoding="utf-8")
    for d in FOLDERS + ([f"2_Projects/100_Company_main/{o.company}"] if o.company else []) + ["4_Archive/A_000_Obsidian_changelog"]:
        (t / d).mkdir(parents=True, exist_ok=True)
    if o.org:
        tags = t / "2_Projects/000_Guide/001_obsidian_manage_guide/tag_list.md"
        tags.write_text(tags.read_text(encoding="utf-8").replace("| `school` | 학교 |", "| `school` | 학교 |\n| `%s` | 이 볼트의 회사 |" % o.org), encoding="utf-8")
    (t / ".vault.json").write_text(json.dumps({"id": vid, "name": o.name, "org": o.org, "created": today,
                                               "kit_commit": values["{{KIT_COMMIT}}"]}, ensure_ascii=False, indent=2), encoding="utf-8")
    print("볼트를 만들었다: %s (id %s)" % (t, vid[:8]))
    print("다음: 옵시디언에서 이 폴더를 볼트로 열고, 플러그인 Dataview·Templater를 켠다 (없어도 new_project.py로 만들 수 있다).")


if __name__ == "__main__":
    main()
