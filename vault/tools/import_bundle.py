"""export_bundle.py가 만든 묶음을 개인 볼트로 가져온다. 두 단계다: 판정표를 만들고(stage), 사용자가 판정한 것만 옮긴다(apply).

python vault/tools/import_bundle.py stage <bundle.zip> --vault <개인 볼트> [--work <작업 폴더>]
python vault/tools/import_bundle.py apply <판정표 노트> --vault <개인 볼트>

stage
- 번호를 개인 볼트에 맞게 다시 매긴다: 프로젝트·묶음은 이름(번호 뒤)이 같은 것을 찾아 붙이고, 없으면 다음 번호를 쓴다.
  카드·기록은 같은 묶음의 다음 순번을 쓴다. 바뀐 이름에 맞춰 위키링크와 상대 경로 링크를 고친다.
- 고친 파일은 볼트 밖 작업 폴더(기본 내 문서/vault_import/)에 두고, 판정표만 1_Inbox/에 쓴다. 볼트에는 아직 아무것도 옮기지 않는다.
- 같은 회사 볼트에서 전에 가져온 노트는 볼트 루트의 .import_map.json으로 알아보고 같은 자리에 '갱신'으로 제안한다.
apply
- 판정표의 '내 판정' 칸이 옮김(새 파일) 또는 덮어씀(갱신·같은 이름)인 줄만 옮긴다. 덮어쓴 원래 파일은 작업 폴더 replaced/에 남긴다.
- 옮긴 뒤 report·main_report·Home, tag_list·code_list 갱신은 지침대로 한다.
종료 코드: 0 문제 없음 / 1 문제 있음 / 2 사용법 오류.
"""
import argparse
import datetime
import hashlib
import json
import os
import re
import shutil
import sys
import zipfile
from pathlib import Path
from urllib.parse import quote, unquote

from vaultlib import MDLINK, URL, WIKI, prop_list, split_props, walk

MAP = ".import_map.json"
ACTIONS = {"옮김", "덮어씀", "버림", "보류", ""}


def sha(data):
    return hashlib.sha256(data).hexdigest()


class Planner:
    """옛 경로(회사 볼트) → 새 경로(개인 볼트)를 정한다."""

    def __init__(self, vault, known):
        self.v, self.known = vault, known      # known: 전에 가져온 옛 경로 → 새 경로
        self.dirs, self.taken, self.flags = {}, {}, {}

    def children(self, rel):
        d = self.v / rel
        return [p.name for p in d.iterdir()] if d.is_dir() else []

    def num_for(self, parent, pattern, start, width=3):
        """parent(새 경로) 안에서 pattern의 다음 번호. 이번에 이미 정한 번호도 피한다."""
        used = {int(m.group(1)) for n in self.children(parent) if (m := re.match(pattern, n))}
        used |= self.taken.setdefault((parent, pattern), set())
        n = max(max(used) + 1, start) if used else start
        self.taken[(parent, pattern)].add(n)
        return "%0*d" % (width, n)

    def match_name(self, parent, prefix_re, name):
        """parent 안에서 번호 뒤 이름이 같은 폴더·파일을 찾는다."""
        for n in sorted(self.children(parent)):
            m = re.match(prefix_re + r"_(.+)$", n)
            if m and m.group(m.lastindex) == name:
                return n
        return None

    def folder(self, old_dir, new_parent, prefix_re, make, flag_new=None):
        """번호 붙은 폴더 하나를 정한다. 이번 실행 안에서는 같은 옛 폴더를 같은 새 폴더로 둔다."""
        if old_dir in self.dirs:
            return self.dirs[old_dir]
        name = re.match(prefix_re + r"_(.+)$", old_dir.split("/")[-1])
        name = name.group(name.lastindex) if name else old_dir.split("/")[-1]
        hit = self.match_name(new_parent, prefix_re, name)
        new = hit or make(name)
        if not hit and flag_new:
            self.flags.setdefault(old_dir, flag_new)
        self.dirs[old_dir] = new
        return new

    def plan(self, old):
        if old in self.known:
            return self.known[old], []
        p = old.split("/")
        notes = []
        top = p[0]
        if top == "2_Projects" and len(p) >= 4:
            cat = p[1]
            if not (self.v / top / cat).is_dir():
                notes.append("새 분야 폴더 %s" % cat)
            if cat.endswith("Company_main") and len(p) >= 5:
                bundle = p[2]
                if not (self.v / top / cat / bundle).is_dir():
                    notes.append("새 회사 묶음 %s" % bundle)
                b = bundle.split("_")[0]
                parent = "/".join([top, cat, bundle])
                proj = self.folder("/".join(p[:4]), parent, r"(\d{3})_(\d{3})",
                                   lambda n: "%s_%s_%s" % (b, self.num_for(parent, r"%s_(\d{3})_" % b, 1), n))
                return "/".join([parent, proj] + p[4:]), notes
            h = int(cat[0]) if cat[:1].isdigit() else 0
            parent = "/".join([top, cat])
            proj = self.folder("/".join(p[:3]), parent, r"(\d{3})",
                               lambda n: "%s_%s" % (self.num_for(parent, r"(\d{3})_", h * 100 + 1), n))
            return "/".join([parent, proj] + p[3:]), notes
        if top in ("3_Resources", "4_Archive") and len(p) >= 4:
            x = "r" if top == "3_Resources" else "a"
            cat = p[1]
            if not (self.v / top / cat).is_dir():
                notes.append("새 분류 폴더 %s" % cat)
            parent = "/".join([top, cat])
            start = int(cat.split("_")[1][0]) * 100 + 1 if re.match(r"[RA]_\d00", cat) else 101
            bundle = self.folder("/".join(p[:3]), parent, r"%s_(\d{3})" % x,
                                 lambda n: "%s_%s_%s" % (x, self.num_for(parent, r"%s_(\d{3})_" % x, start), n),
                                 flag_new=None if cat == "A_100_Project_changelog" else "새 묶음 (만들기 전에 확인)")
            if "/".join(p[:3]) in self.flags:
                notes.append(self.flags["/".join(p[:3])])
            bnum = bundle.split("_")[1]
            rest = p[3:]
            bpath = "/".join([parent, bundle])
            new_rest, base = [], None
            # 번호 붙은 하위 폴더(r_301_100_nav), 카드·기록 파일(r_301_101_이름.md), 여러 파일 기록 폴더(a_302_001_이름/)
            for i, seg in enumerate(rest):
                m = re.match(r"%s_\d{3}_(\d{3})_(.+)$" % x, seg)
                if not m:
                    new_rest.append(seg)
                    continue
                key, here = "/".join(p[:4 + i]), "/".join([bpath] + new_rest)
                if key in self.dirs:
                    new = self.dirs[key]
                elif i < len(rest) - 1 and int(m.group(1)) % 100 == 0 and base is None and not rest[i + 1].startswith(seg):
                    new = "%s_%s_%s_%s" % (x, bnum, m.group(1), m.group(2))   # 하위 폴더는 백 단위를 그대로 둔다
                    if not (self.v / here / new).is_dir():
                        notes.append("새 하위 폴더 %s" % new)
                    base = int(m.group(1))
                else:
                    hit = self.match_name(here, r"%s_\d{3}_(\d{3})" % x, m.group(2))
                    lo = base or 0
                    new = hit or "%s_%s_%s_%s" % (x, bnum, self.num_for(here, r"%s_\d{3}_(\d{3})_" % x, lo + 1), m.group(2))
                    if not hit and int(new.split("_")[2]) > lo + 99:
                        notes.append("번호가 넘친다: 자리를 직접 정한다")
                self.dirs[key] = new
                new_rest.append(new)
            return "/".join([bpath] + new_rest), notes
        if top == "1_Inbox":
            return old, notes
        return old, ["알 수 없는 위치: 직접 정한다"]


def rewrite(text, old_rel, new_rel, plan, renames):
    """위키링크의 이름과 상대 경로 링크를 새 이름·새 위치에 맞춘다."""
    def wiki(m):
        rest = re.sub(r"(\\?\|)(.*)$", lambda r: r[1] + renames.get(r[2], r[2]), m["rest"])  # 보이는 이름이 옛 이름 그대로면 같이 바꾼다
        return "%s[[%s%s]]" % (m["bang"], "/".join(renames.get(s, s) for s in m["target"].split("/")), rest)

    def md(m):
        raw = m["target"].strip("<>")
        if URL.match(raw):
            return m.group(0)
        path, _, frag = unquote(raw).partition("#")
        target = os.path.normpath(os.path.join(os.path.dirname(old_rel), path)).replace("\\", "/")
        if target not in plan:
            return m.group(0)
        rel = os.path.relpath(plan[target], os.path.dirname(new_rel) or ".").replace("\\", "/")
        return "%s[%s](%s%s)" % (m["bang"], m["label"], quote(rel, safe="/"), "#" + frag if frag else "")
    return MDLINK.sub(md, WIKI.sub(wiki, text))


def listed(vault, name):
    for f in walk(vault):
        if f.name == name:
            return f.read_text(encoding="utf-8")
    return None


def stage(o):
    v = o.vault.resolve()
    with zipfile.ZipFile(o.bundle) as zf:
        man = json.loads(zf.read("bundle.json"))
        data = {rel: zf.read("files/" + rel) for rel in man["files"]}
    bad = [r for r, h in man["files"].items() if sha(data[r]) != h]
    if bad:
        print("묶음이 깨졌다 (해시가 다름): %s" % ", ".join(bad))
        return 2
    src = man["source_id"]
    maps = json.loads((v / MAP).read_text(encoding="utf-8")) if (v / MAP).is_file() else {}
    pl = Planner(v, maps.get(src, {}))
    plan, notes = {}, {}
    for old in sorted(man["files"]):
        plan[old], notes[old] = pl.plan(old)
    renames = {}
    for old, new in plan.items():
        for a, b in zip(old.split("/"), new.split("/")):
            if a != b:
                renames[a] = b
                if a.endswith(".md"):
                    renames[a[:-3]] = b[:-3]
    tags, codes = listed(v, "tag_list.md"), listed(v, "code_list.md")
    work = (o.work or Path.home() / "Documents" / "vault_import").resolve() / ("%s_%s" % (src[:8], datetime.datetime.now().strftime("%Y%m%d_%H%M%S")))
    if work == v or v in work.parents:
        print("작업 폴더는 볼트 밖이어야 한다")
        return 2
    rows = []
    for i, old in enumerate(sorted(plan), 1):
        new, body = plan[old], data[old]
        if old.endswith(".md"):
            text = rewrite(body.decode("utf-8"), old, new, plan, renames)
            props = split_props(text)[0]
            for key, lst, label in (("tags", tags, "태그"), ("code", codes, "code")):
                for t in prop_list(props, key):
                    if lst is not None and "`%s`" % t not in lst:
                        notes[old].append("%s %s가 목록에 없음" % (label, t))
            body = text.encode("utf-8")
        dest = v / new
        if not dest.exists():
            kind = "새로"
        elif sha(dest.read_bytes()) == sha(body):
            kind = "같음"
        elif old in pl.known:
            kind = "갱신"
        else:
            kind = "같은 이름"
            notes[old].append("개인 볼트에 같은 자리 파일이 있다. 합칠지 정한다")
        (work / "files" / new).parent.mkdir(parents=True, exist_ok=True)
        (work / "files" / new).write_bytes(body)
        rows.append({"n": i, "old": old, "new": new, "kind": kind, "notes": sorted(set(notes[old]))})
    json.dump({"source_id": src, "bundle": str(Path(o.bundle).resolve()), "rows": rows},
              open(work / "plan.json", "w", encoding="utf-8"), ensure_ascii=False, indent=2)
    today = datetime.date.today().isoformat()
    note = v / "1_Inbox" / ("import_%s_%s.md" % (today, src[:8]))
    if note.exists():
        print("판정표가 이미 있다: %s" % note)
        return 2
    cell = lambda s: s.replace("|", "\\|")
    lines = ["---", 'description: "처리 후 이동할 곳: 표의 제안 위치. 회사 볼트 묶음 가져오기 판정표 (%d개)."' % len(rows),
             "status: inbox", "created: " + today, "updated: " + today, "tags:", "  - obsidian", "projects: []",
             "related: []", "source: \"%s\"" % Path(o.bundle).name, "aliases: []", "code: []", "---",
             "# 가져오기 판정표 (%s)" % Path(o.bundle).name, "",
             "작업 폴더: `%s`" % work, "",
             "'내 판정' 칸에 **옮김**(새로), **덮어씀**(갱신·같은 이름), **버림**, **보류** 중 하나를 쓰고 다음을 돌린다.",
             "```bash", "python vault/tools/import_bundle.py apply \"%s\" --vault \"%s\"" % (note, v), "```",
             "구분: 새로 = 개인 볼트에 없음 / 갱신 = 전에 가져온 노트의 새 판 / 같은 이름 = 다른 노트가 그 자리에 있음 / 같음 = 할 일 없음.", "",
             "| # | 원래 위치 | 제안 위치 | 구분 | 확인할 것 | 내 판정 |", "|---|---|---|---|---|---|"]
    for r in rows:
        lines.append("| %d | `%s` | `%s` | %s | %s | |" % (r["n"], cell(r["old"]), cell(r["new"]), r["kind"], cell("; ".join(r["notes"]))))
    note.parent.mkdir(exist_ok=True)
    note.write_text("\n".join(lines) + "\n", encoding="utf-8")
    count = {k: sum(r["kind"] == k for r in rows) for k in ("새로", "갱신", "같은 이름", "같음")}
    print("판정표: %s" % note)
    print("작업 폴더: %s" % work)
    print("새로 %(새로)d, 갱신 %(갱신)d, 같은 이름 %(같은 이름)d, 같음 %(같음)d" % count)
    print("확인할 것이 있는 줄: %d" % sum(bool(r["notes"]) for r in rows))
    return 0


def apply(o):
    v = o.vault.resolve()
    text = Path(o.table).read_text(encoding="utf-8")
    m = re.search(r"^작업 폴더: `([^`]+)`", text, re.M)
    if not m:
        print("판정표에서 작업 폴더를 찾지 못했다")
        return 2
    work = Path(m.group(1))
    plan = json.loads((work / "plan.json").read_text(encoding="utf-8"))
    verdict = {}
    for line in text.splitlines():
        c = [x.strip() for x in re.split(r"(?<!\\)\|", line)[1:-1]]
        if len(c) == 6 and c[0].isdigit():
            verdict[int(c[0])] = c[5]
    problems, done = [], []
    maps = json.loads((v / MAP).read_text(encoding="utf-8")) if (v / MAP).is_file() else {}
    known = maps.setdefault(plan["source_id"], {})
    for r in plan["rows"]:
        act = verdict.get(r["n"], "")
        if act not in ACTIONS:
            problems.append("%d: 모르는 판정 '%s'" % (r["n"], act))
            continue
        dest, staged = v / r["new"], work / "files" / r["new"]
        if r["kind"] == "같음":
            known[r["old"]] = r["new"]
            continue
        if act == "옮김":
            if dest.exists():
                problems.append("%d: 이미 있다 (덮어쓰려면 덮어씀): %s" % (r["n"], r["new"]))
                continue
        elif act == "덮어씀":
            if not dest.exists():
                problems.append("%d: 덮어쓸 파일이 없다 (새 파일은 옮김): %s" % (r["n"], r["new"]))
                continue
            keep = work / "replaced" / r["new"]
            keep.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(dest, keep)
        else:
            continue
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(staged, dest)
        known[r["old"]] = r["new"]
        done.append("%s %s" % (act, r["new"]))
    (v / MAP).write_text(json.dumps(maps, ensure_ascii=False, indent=2), encoding="utf-8")
    print("옮긴 것 %d개" % len(done))
    for d in done:
        print("  - " + d)
    print("문제 %d건" % len(problems))
    for p in problems:
        print("  - " + p)
    if done:
        print("다음: 옮긴 노트의 프로젝트 report, main_report, Home, tag_list·code_list를 지침대로 고친다. 판정표는 다 끝나면 사용자 확인 뒤 지운다.")
    return 1 if problems else 0


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = a.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("stage")
    s.add_argument("bundle", type=Path)
    s.add_argument("--vault", type=Path, required=True)
    s.add_argument("--work", type=Path)
    p = sub.add_parser("apply")
    p.add_argument("table", type=Path)
    p.add_argument("--vault", type=Path, required=True)
    o = a.parse_args()
    return stage(o) if o.cmd == "stage" else apply(o)


if __name__ == "__main__":
    sys.exit(main())
