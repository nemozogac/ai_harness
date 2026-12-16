"""회사 볼트에서 사용자가 고른 노트만 검사해 묶음(zip)으로 꺼낸다. 개인 볼트로 가져갈 때 import_bundle.py가 읽는다.

python vault/tools/export_bundle.py <볼트> --check          # 검사만 (zip을 만들지 않는다)
python vault/tools/export_bundle.py <볼트> [--out 폴더]     # 검사를 통과하면 zip

- 목록: 볼트 루트의 export_list.txt (볼트 기준 경로, 파일이나 폴더, 한 줄에 하나, # 주석). --list로 바꿀 수 있다.
- 검사: 비밀 키·비밀 값·토큰, 내부 IP, 이메일, 공유 폴더 경로, 그리고 export_rules.json의 deny_words(고객사·제품 코드명 등).
  하나라도 걸리면 zip을 만들지 않는다. 노트를 고치거나 목록에서 뺀다. 검사를 끄는 옵션은 없다.
- 그림·PDF 같은 글자가 아닌 파일은 내용을 검사하지 못한다. 사람이 직접 보고 --with-binaries를 줄 때만 넣는다.
- 무엇을 내보내도 되는지는 회사 보안 규정이 정한다. 이 도구는 실수로 섞인 것을 잡을 뿐 허락을 대신하지 않는다.
종료 코드: 0 통과 / 1 걸림 / 2 사용법 오류.
"""
import argparse
import datetime
import hashlib
import json
import re
import sys
import zipfile
from pathlib import Path

from vaultlib import WIKI, split_props, vault_id

TEXT = {".md", ".txt", ".json", ".yaml", ".yml", ".csv", ".py", ".cpp", ".hpp", ".h", ".c", ".js", ".ts", ".sh", ".bat",
        ".ps1", ".xml", ".html", ".css", ".toml", ".ini", ".cfg", ".launch", ".urdf", ".xacro", ".canvas"}
SKIP = ("CLAUDE.md", "GEMINI.md", ".vault.json", "export_list.txt", "export_rules.json", ".import_map.json")
SKIP_DIRS = ("0_Core", "2_Projects/000_Guide", ".obsidian", ".trash", ".git", ".smart-env")
PATTERNS = [
    ("비밀 키", re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----")),
    ("비밀 값", re.compile(r"(?i)\b(api[_-]?key|secret|token|password|passwd|pwd)\b\s*[:=]\s*\S+|비밀번호\s*[:=]\s*\S+")),
    ("토큰 모양", re.compile(r"\b(ghp_[A-Za-z0-9]{20,}|github_pat_\w{20,}|sk-[A-Za-z0-9_-]{20,}|AKIA[0-9A-Z]{16}|xox[abprs]-[A-Za-z0-9-]{10,})")),
    ("내부 IP", re.compile(r"\b(?:10\.\d{1,3}|192\.168|172\.(?:1[6-9]|2\d|3[01]))\.\d{1,3}\.\d{1,3}\b")),
    ("이메일", re.compile(r"[\w.+-]+@[\w-]+\.[\w.-]*[a-z]{2,}", re.I)),
    ("공유 폴더", re.compile(r"\\\\[\w.-]+\\[\w$]")),
]


def mask(s):
    return s[:2] + "***" if len(s) > 2 else "***"


def chosen(vault, list_file):
    """목록의 경로를 파일로 펼친다. 개인 볼트에 이미 있는 것(가이드, 홈, 현황)은 뺀다."""
    files, notes = [], []
    for n, line in enumerate(list_file.read_text(encoding="utf-8").splitlines(), 1):
        line = line.split("#", 1)[0].strip().replace("\\", "/").strip("/")
        if not line:
            continue
        p = (vault / line).resolve()
        if vault not in p.parents:
            notes.append("목록 %d줄: 볼트 밖 경로라 뺐다: %s" % (n, line))
            continue
        if not p.exists():
            notes.append("목록 %d줄: 없는 경로: %s" % (n, line))
            continue
        for f in ([p] if p.is_file() else sorted(x for x in p.rglob("*") if x.is_file())):
            rel = f.relative_to(vault).as_posix()
            if f.name in SKIP or f.name == "main_report.md" or rel.startswith(SKIP_DIRS):
                notes.append("뺐다 (개인 볼트에 이미 있거나 볼트 설정): %s" % rel)
            elif f not in files:
                files.append(f)
    return files, notes


def scan(vault, files, deny):
    hits, binaries = [], []
    pats = PATTERNS + ([("금지어", re.compile("|".join(map(re.escape, deny)), re.I))] if deny else [])
    for f in files:
        rel = f.relative_to(vault).as_posix()
        if f.suffix.lower() not in TEXT:
            binaries.append(rel)
            continue
        try:
            text = f.read_text(encoding="utf-8")
        except UnicodeDecodeError:
            binaries.append(rel)
            continue
        for i, line in enumerate(text.splitlines(), 1):
            for name, pat in pats:
                for m in pat.finditer(line):
                    hits.append("%s:%d  %s  %s" % (rel, i, name, mask(m.group(0))))
    return hits, binaries


def outside_links(vault, files):
    names = {f.stem.lower() for f in files} | {f.parent.name.lower() for f in files}
    out = set()
    for f in (x for x in files if x.suffix == ".md"):
        for m in WIKI.finditer(split_props(f.read_text(encoding="utf-8"))[1]):
            t = m["target"].strip().split("/")[-1].lower()
            if t and t.removesuffix(".md") not in names and not any(n.lower() == t for n in (x.name for x in files)):
                out.add("%s → %s" % (f.relative_to(vault).as_posix(), m["target"].strip()))
    return sorted(out)


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument("vault", type=Path)
    a.add_argument("--list", type=Path)
    a.add_argument("--out", type=Path, default=Path.home() / "Documents" / "vault_export")
    a.add_argument("--check", action="store_true", help="검사만 한다")
    a.add_argument("--with-binaries", action="store_true", help="그림·PDF 등을 직접 확인했고 넣는다")
    o = a.parse_args()
    v = o.vault.resolve()
    vid = vault_id(v)
    if not vid:
        print("볼트 id(.vault.json)가 없다. new_vault.py로 만든 볼트가 아니면 .vault.json에 {\"id\": \"<임의 문자열>\"}을 만든다.")
        return 2
    lst = o.list or v / "export_list.txt"
    if not lst.is_file():
        print("목록 파일이 없다: %s (볼트 기준 경로를 한 줄에 하나씩 적는다)" % lst)
        return 2
    out = o.out.resolve()
    if out == v or v in out.parents:
        print("결과 폴더는 볼트 밖이어야 한다")
        return 2
    rules = v / "export_rules.json"
    deny = json.loads(rules.read_text(encoding="utf-8")).get("deny_words", []) if rules.is_file() else []

    files, notes = chosen(v, lst)
    hits, binaries = scan(v, files, deny)
    print("고른 파일 %d개 (글자 %d, 그림 등 %d)%s" % (len(files), len(files) - len(binaries), len(binaries),
                                                 "" if rules.is_file() else " · export_rules.json 없음: 금지어 검사 안 함"))
    for n in notes:
        print("  - " + n)
    links = outside_links(v, files)
    if links:
        print("묶음 밖을 가리키는 링크 %d곳 (가져가면 끊긴다):" % len(links))
        for l in links:
            print("  - " + l)
    if binaries and not o.with_binaries:
        hits += ["%s  내용 검사 못 함 (직접 확인하고 --with-binaries)" % b for b in binaries]
    if hits:
        print("걸린 것 %d건. zip을 만들지 않는다:" % len(hits))
        for h in hits:
            print("  - " + h)
        return 1
    if not files:
        print("내보낼 파일이 없다")
        return 2
    print("검사 통과")
    if o.check:
        return 0
    out.mkdir(parents=True, exist_ok=True)
    z = out / ("bundle_%s_%s.zip" % (vid[:8], datetime.datetime.now().strftime("%Y%m%d_%H%M%S")))
    manifest = {"format": 1, "source_id": vid, "created": datetime.datetime.now().isoformat(timespec="seconds"), "files": {}}
    with zipfile.ZipFile(z, "w", zipfile.ZIP_DEFLATED) as zf:
        for f in files:
            rel = f.relative_to(v).as_posix()
            data = f.read_bytes()
            manifest["files"][rel] = hashlib.sha256(data).hexdigest()
            zf.writestr("files/" + rel, data)
        zf.writestr("bundle.json", json.dumps(manifest, ensure_ascii=False, indent=2))
    print("zip: %s (%d개)" % (z, len(files)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
