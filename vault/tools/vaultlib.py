"""볼트 도구들이 같이 쓰는 것: 볼트 루트 찾기, 프론트매터, 링크 찾기."""
import json
import os
import re
from pathlib import Path

SKIP_DIRS = {".obsidian", ".smart-env", ".trash", ".git"}
WIKI = re.compile(r"(?P<bang>!?)\[\[(?P<target>[^\]|#\\]*)(?P<rest>(?:#[^\]|\\]*)?(?:\\?\|[^\]]*)?)\]\]")
MDLINK = re.compile(r"(?P<bang>!?)\[(?P<label>(?:[^\[\]]|\[[^\]]*\])*)\]\((?P<target><[^>]+>|[^)\s]+)\)")
URL = re.compile(r"[a-z][a-z0-9+.-]*:|#", re.I)


def find_vault(start=None):
    """--vault, 환경변수 VAULT_ROOT, 현재 폴더에서 위로 올라가며 CLAUDE.md와 2_Projects가 있는 곳 순으로 찾는다."""
    if start:
        return Path(start).resolve()
    if os.environ.get("VAULT_ROOT"):
        return Path(os.environ["VAULT_ROOT"]).resolve()
    here = Path.cwd().resolve()
    for p in (here, *here.parents):
        if (p / "CLAUDE.md").is_file() and (p / "2_Projects").is_dir():
            return p
    return None


def vault_id(vault):
    f = Path(vault) / ".vault.json"
    return json.loads(f.read_text(encoding="utf-8"))["id"] if f.is_file() else None


def split_props(text):
    m = re.match(r"---\r?\n(.*?)\r?\n---\r?\n", text, re.S)
    return (m.group(1), text[m.end():]) if m else ("", text)


def prop_list(props, key):
    """프론트매터에서 배열 속성(key: [a] 또는 - a 줄)의 값을 읽는다."""
    m = re.search(r"^%s:[ \t]*(.*)$((?:\n[ \t]+-.*)*)" % re.escape(key), props, re.M)
    if not m:
        return []
    inline = m.group(1).strip()
    if inline.startswith("["):
        return [v.strip().strip("\"'") for v in inline.strip("[]").split(",") if v.strip()]
    return [l.strip()[1:].strip().strip("\"'") for l in m.group(2).splitlines() if l.strip()]


def walk(vault):
    for root, ds, fs in os.walk(vault):
        ds[:] = sorted(d for d in ds if d not in SKIP_DIRS)
        for f in sorted(fs):
            yield Path(root, f)
