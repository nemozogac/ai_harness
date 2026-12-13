"""하네스 길이·중복 점검. python tools/lint.py [프로젝트 폴더 ...]

- 길이: 항상 읽히는 글이 한도를 넘으면 경고한다.
- 중복: 프로젝트 글에 공통 하네스와 같은 줄이 있거나, 공통 hook과 같은 일을 하는 hook이 남아 있으면 알린다.
- 공통 안의 중복: global의 글끼리 같은(거의 같은) 줄, 같은 제목, CLAUDE.md 굵은 규칙을 되풀이한 제목·줄을 알린다.
- 출처 표시: `[isaac]` 같은 꼬리표가 다시 생기면 알린다. 이력은 docs/history.md에 둔다.
문제가 있으면 종료 코드 1.
"""
import difflib
import os
import re
import sys

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
G = os.path.join(REPO, "global")
LIMITS = {"global": 6000, "project": 8000, "skill": 5000}  # 바이트. 한글 1자는 3바이트
REPLACED_HOOKS = {"block_git", "loop_guard", "block_patch", "comment_check", "g1_after_edit", "protect_originals"}


def lines(path):
    with open(path, encoding="utf-8", errors="replace") as f:
        return [l.strip() for l in f if len(l.strip()) > 30 and not l.startswith(("#", "|", "---", "```"))]


def common_lines():
    s = set()
    for root, _, files in os.walk(G):
        for f in files:
            if f.endswith(".md"):
                s |= set(lines(os.path.join(root, f)))
    return s


def size(path):
    return os.path.getsize(path) if os.path.exists(path) else 0


def check_global(problems):
    n = size(os.path.join(G, "CLAUDE.md"))
    if n > LIMITS["global"]:
        problems.append("global/CLAUDE.md가 %d바이트다 (한도 %d)." % (n, LIMITS["global"]))
    for root, _, files in os.walk(os.path.join(G, "skills")):
        for f in files:
            p = os.path.join(root, f)
            if f == "SKILL.md" and size(p) > LIMITS["skill"]:
                problems.append("%s가 %d바이트다. 세부는 참조 파일로 뺀다." % (os.path.relpath(p, REPO), size(p)))


TAG = re.compile(r"`\[[a-z][a-z0-9_-]*\]`")


def global_md():
    for root, _, files in os.walk(G):
        for f in sorted(files):
            if f.endswith(".md"):
                yield os.path.join(root, f)


def norm_text(t):
    """비교용: 마크다운 기호·번호·문장부호·공백을 지운다."""
    t = re.sub(r"^\s*(?:[-*>]|\d+\.)\s*", "", t)
    return re.sub(r"[\s*`>.,:;()'\"\[\]·/~-]+", "", t)


def check_global_dups(problems):
    units = []  # (파일, 종류, 원문, 정규화)
    for p in global_md():
        rel = os.path.relpath(p, G)
        body = re.sub(r"\A---\n.*?\n---\n", "", open(p, encoding="utf-8").read(), flags=re.S)
        body = re.sub(r"```.*?```", "", body, flags=re.S)
        for line in body.splitlines():
            s = line.strip()
            if s.startswith("#"):
                h = norm_text(s.lstrip("#"))
                if len(h) >= 4:
                    units.append((rel, "제목", s, h))
            elif len(s) > 30 and not s.startswith("|"):
                units.append((rel, "줄", s, norm_text(s)))
        if rel == "CLAUDE.md":
            for b in re.findall(r"\*\*(.+?)\*\*", body):
                units.append((rel, "규칙", b, norm_text(b)))
    seen = set()
    for i, (fa, ka, ta, na) in enumerate(units):
        for fb, kb, tb, nb in units[i + 1:]:
            if fa == fb or not na or not nb:
                continue
            same = na == nb or (len(na) > 20 and len(nb) > 20 and difflib.SequenceMatcher(None, na, nb).ratio() > 0.7)
            restated = ka == "규칙" and kb in ("제목", "줄") and len(na) >= 8 and na in nb
            if (same and not (ka == kb == "제목" and len(na) < 6)) or restated:
                key = (fa, fb, na)
                if key not in seen:
                    seen.add(key)
                    problems.append("공통 안 중복: %s의 \"%s\" ↔ %s의 \"%s\"" % (fa, ta[:40], fb, tb[:40]))


def check_tags(paths, problems):
    for p in paths:
        for n, line in enumerate(open(p, encoding="utf-8", errors="replace"), 1):
            if TAG.search(line):
                problems.append("출처 표시: %s:%d %s (이력은 docs/history.md로)" % (os.path.relpath(p, REPO), n, TAG.search(line).group(0)))


def check_project(proj, common, problems):
    name = os.path.basename(os.path.abspath(proj))
    cm = os.path.join(proj, "CLAUDE.md")
    rules = os.path.join(proj, ".claude", "rules")
    always = size(cm)
    texts = [cm] if os.path.exists(cm) else []
    if os.path.isdir(rules):
        for f in os.listdir(rules):
            p = os.path.join(rules, f)
            texts.append(p)
            if not re.search(r"^paths:", open(p, encoding="utf-8", errors="replace").read(), re.M):
                always += size(p)
            if os.path.exists(os.path.join(G, "rules", f)):
                problems.append("%s: rules/%s는 공통에 같은 이름이 있다. 고유 내용만 남기고 지운다." % (name, f))
    if always > LIMITS["project"]:
        problems.append("%s: 항상 읽히는 글이 %d바이트다 (한도 %d). 설명은 docs/로 뺀다." % (name, always, LIMITS["project"]))
    for p in texts:
        dup = [l for l in lines(p) if l in common]
        if dup:
            problems.append("%s: %s에 공통과 같은 줄 %d개 (예: %s)" % (name, os.path.relpath(p, proj), len(dup), dup[0][:50]))
    hooks = os.path.join(proj, ".claude", "hooks")
    if os.path.isdir(hooks):
        left = sorted(os.path.splitext(f)[0] for f in os.listdir(hooks) if os.path.splitext(f)[0] in REPLACED_HOOKS)
        if left:
            problems.append("%s: 공통 hook과 겹치는 hook이 남아 있다: %s" % (name, ", ".join(left)))
    if not os.path.exists(os.path.join(proj, ".claude", "harness.json")):
        problems.append("%s: .claude/harness.json이 없다. 공통 hook이 보호 경로·검사를 모른다." % name)


def main(projects):
    problems = []
    check_global(problems)
    check_global_dups(problems)
    tmpl = [os.path.join(REPO, "templates", "project", "CLAUDE.md")]
    check_tags(list(global_md()) + [t for t in tmpl if os.path.exists(t)], problems)
    common = common_lines()
    for p in projects:
        check_project(p, common, problems)
    for m in problems:
        print("- " + m)
    print("문제 %d개" % len(problems) if problems else "통과")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
