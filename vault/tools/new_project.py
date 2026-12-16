"""볼트에 새 프로젝트를 만든다: 다음 번호, 틀을 채운 report·detail·harness, 아카이브의 process·cps.

python vault/tools/new_project.py <볼트> <분야 또는 회사 묶음 폴더> <이름_snake_case> [--free] [--dry-run]
  예) new_project.py D:\\work_vault 2_Projects/100_Company_main/120_acme line_tracer     → 120_00N_line_tracer
      new_project.py D:\\work_vault 2_Projects/200_Company_side team_notes --free         → 20N_team_notes (main, harness)

볼트의 틀(2_Projects/000_Guide/003_templates/templates)을 쓴다. 만든 뒤 report·main_report·Home 갱신은 지침대로 한다.
"""
import argparse
import datetime
import json
import re
import sys
from pathlib import Path

TPL = "2_Projects/000_Guide/003_templates/templates"


def next_num(folder, pattern, start):
    nums = [int(m.group(1)) for p in folder.iterdir() if p.is_dir() and (m := re.match(pattern, p.name))] if folder.is_dir() else []
    return max(nums) + 1 if nums else start


def fill(text, folder, today, hub=None, org=None):
    text = text.replace('<% tp.date.now("YYYY-MM-DD") %>', today).replace("<% tp.file.folder() %>", folder)
    if hub:
        text = text.replace("projects: []", 'projects:\n  - "%s"' % hub, 1)
    if org:
        text = re.sub(r"^org:[ \t]*$", "org: " + org, text, count=1, flags=re.M)
    return text


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument("vault", type=Path)
    a.add_argument("parent", help="2_Projects 아래 분야 폴더나 회사 묶음 폴더 (볼트 기준 경로)")
    a.add_argument("name")
    a.add_argument("--free", action="store_true", help="자유 양식 (main, harness만)")
    a.add_argument("--dry-run", action="store_true")
    o = a.parse_args()
    v = o.vault.resolve()
    parent = (v / o.parent).resolve()
    if not re.fullmatch(r"[a-z0-9]+(_[a-z0-9]+)*", o.name):
        sys.exit("이름은 영어 소문자 snake_case다: %s" % o.name)
    if not (v / TPL).is_dir():
        sys.exit("틀 폴더가 없다. 볼트 루트가 맞나: %s" % (v / TPL))
    if parent.parent.name.endswith("Company_main") and (m := re.match(r"(\d{3})_", parent.name)):
        num = "%s_%03d" % (m.group(1), next_num(parent, r"%s_(\d{3})_" % m.group(1), 1))
    elif parent.parent == v / "2_Projects" and (m := re.match(r"(\d)00_", parent.name)) and m.group(1) != "0":
        n = next_num(parent, r"(\d{3})_", int(m.group(1)) * 100 + 1)
        if n % 100 == 0:
            sys.exit("이 분야는 99개를 다 썼다: %s" % parent.name)
        num = "%03d" % n
    else:
        sys.exit("분야 폴더(2_Projects/N00_...)나 회사 묶음 폴더(2_Projects/100_Company_main/NNN_...)가 아니다: %s" % o.parent)
    folder = "%s_%s" % (num, o.name)
    pdir = parent / folder
    today = datetime.date.today().isoformat()
    meta = v / ".vault.json"
    org = json.loads(meta.read_text(encoding="utf-8")).get("org") if meta.is_file() else None
    hub = "[[%s/%s|%s]]" % (folder, "main" if o.free else "report", folder)
    tpl = lambda n: (v / TPL / (n + ".md")).read_text(encoding="utf-8")

    out = {}
    if o.free:
        out[pdir / "main.md"] = fill(tpl("free_main"), folder, today, org=org)
        out[pdir / "harness.md"] = fill(tpl("free_harness"), folder, today)
    else:
        out[pdir / "report.md"] = fill(tpl("project_report"), folder, today, org=org)
        out[pdir / "detail.md"] = fill(tpl("project_detail"), folder, today)
        out[pdir / "harness.md"] = fill(tpl("project_harness"), folder, today)
        arch = v / "4_Archive/A_100_Project_changelog"
        k = next_num(arch, r"a_(\d{3})_", 101)
        adir = arch / ("a_%03d_%s" % (k, o.name))
        out[adir / ("a_%03d_001_process.md" % k)] = fill(tpl("record_process"), folder, today, hub=hub)
        out[adir / ("a_%03d_002_cps.md" % k)] = fill(tpl("record_cps"), folder, today, hub=hub)
        report = out[pdir / "report.md"]
        out[pdir / "report.md"] = report.replace("`4_Archive`의 같은 번호 묶음 폴더 (`process`, `cps`)",
                                                 "[[a_%03d_001_process|process]] · [[a_%03d_002_cps|cps]]" % (k, k))
    for p, text in out.items():
        if p.exists():
            sys.exit("이미 있다. 덮어쓰지 않는다: %s" % p)
    for p, text in out.items():
        print(("[dry] " if o.dry_run else "") + p.relative_to(v).as_posix())
        if not o.dry_run:
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text(text, encoding="utf-8")
    print("다음: report의 description, 2_Projects/main_report, Home의 프로젝트 표를 채운다.")


if __name__ == "__main__":
    main()
