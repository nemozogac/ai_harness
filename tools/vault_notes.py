"""레포의 공통 하네스를 지식창고 노트로 만든다. 노트는 손으로 고치지 않고 이 스크립트로 다시 만든다.

python tools/vault_notes.py <노트 폴더>        # 예: "G:\\내 드라이브\\jsm_knowledge_drive\\2_Projects\\000_Guide\\002_ai_rules\\harness"
python tools/vault_notes.py <노트 폴더> --dry-run

harness_overview(설명)는 사람이 쓰는 노트라 만들지 않는다. 이미 있는 노트의 created 값은 그대로 둔다.
"""
import argparse
import datetime
import glob
import os
import re

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LANG = {".md": "markdown", ".py": "python", ".json": "json"}
NOTES = [
    ("harness_claude_md", "CLAUDE.md와 설정", "전역 CLAUDE.md(절대 규칙·행동 지침), 공통 권한 settings.json, 새 프로젝트 틀(CLAUDE.md, harness.json)",
     ["global/CLAUDE.md", "global/settings.json", "templates/project/*"]),
    ("harness_rules", "rules", "전역 ~/.claude/rules 규칙: 코딩 원칙, 작업 흐름, 검증 게이트와 수준, 주석, 측정과 증거",
     ["global/rules/*.md"]),
    ("harness_skills", "skills", "전역 ~/.claude/skills 스킬: 필요할 때만 본문을 읽는 절차와 참고 규칙(verify, record, architecture, ui 등)",
     ["global/skills/*/*"]),
    ("harness_hooks", "hooks", "전역 hook 엔진 hk.py와 계정·앱 허용 목록 allowlist.json",
     ["global/hooks/*"]),
    ("harness_agents", "agents", "전역 ~/.claude/agents 서브에이전트: log-reader, test-runner, benchmark-runner",
     ["global/agents/*.md"]),
    ("harness_tools", "도구", "ai_harness 레포의 README, 배포 install.py, 점검 lint.py, 이 노트를 만드는 vault_notes.py, 이력 메모",
     ["README.md", "tools/*.py", "docs/*.md"]),
]


def files(patterns):
    out = []
    for p in patterns:
        out += sorted(f for f in glob.glob(os.path.join(REPO, p)) if os.path.isfile(f) and not f.endswith(".pyc"))
    return out


def created(path, today):
    if os.path.exists(path):
        m = re.search(r"^created: (\S+)", open(path, encoding="utf-8").read(), re.M)
        if m:
            return m.group(1)
    return today


def note(name, title, desc, patterns, out_dir, today):
    path = os.path.join(out_dir, name + ".md")
    head = """---
description: "공통 하네스 사본 · %s. ai_harness 레포에서 tools/vault_notes.py가 만든다."
status: inProgress
created: %s
updated: %s
tags:
  - harness
  - ai-rules
  - coding-guideline
projects: []
related:
  - "[[harness_overview]]"
source: "GitHub nemozogac/ai_harness"
aliases:
  - %s
code:
  - obsidian-vault
---
# 하네스 · %s

ai_harness 레포(https://github.com/nemozogac/ai_harness)의 사본이다. 여기서 고치지 말고 레포에서 고친 뒤 `python tools/vault_notes.py`로 다시 만든다. 언제 무엇이 읽히는지는 [[harness_overview]]에 있다.
""" % (desc, created(path, today), today, name, title)
    parts = [head]
    for f in files(patterns):
        rel = os.path.relpath(f, REPO).replace(os.sep, "/")
        body = open(f, encoding="utf-8").read().rstrip("\n")
        parts.append("\n## `%s`\n`````%s\n%s\n`````\n" % (rel, LANG.get(os.path.splitext(f)[1], ""), body))
    return path, "".join(parts)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("out_dir")
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args()
    today = datetime.date.today().isoformat()
    for spec in NOTES:
        path, text = note(*spec, a.out_dir, today)
        print(("[dry] " if a.dry_run else "") + "%s (%d바이트)" % (path, len(text.encode("utf-8"))))
        if not a.dry_run:
            with open(path, "w", encoding="utf-8", newline="\n") as fh:
                fh.write(text)


if __name__ == "__main__":
    main()
