# -*- coding: utf-8 -*-
"""프로젝트 하나를 볼트 밖 폴더와 zip으로 꺼낸다 (report.md, report.pdf, doc/, img/).

사용법:  python project_export.py <프로젝트 번호나 폴더 이름> [--vault 볼트] [--out 결과 폴더]
볼트를 주지 않으면 환경변수 VAULT_ROOT, 없으면 현재 폴더에서 위로 올라가며 찾는다.
볼트는 읽기만 한다. 종료 코드: 0 문제 없음 / 1 문제 있음(끊긴 링크, 안 그려진 그림) / 2 사용법 오류.
필요한 것: markdown-it-py, 크롬이나 엣지, 인터넷(mermaid·KaTeX를 받는다. 문서 내용은 보내지 않는다). 인터넷이 막혔으면 --assets.
"""
import argparse, collections, datetime, html, os, re, shutil, subprocess, sys, tempfile, zipfile
from pathlib import Path
from urllib.parse import quote, unquote
from markdown_it import MarkdownIt
from vaultlib import find_vault

sys.stdout.reconfigure(encoding="utf-8")
SKIP_DIRS = {".obsidian", ".smart-env", ".trash", ".git"}
IMG = {".png", ".jpg", ".jpeg", ".gif", ".svg", ".webp", ".bmp"}
BROWSERS = [r"%ProgramFiles%\Google\Chrome\Application\chrome.exe",
            r"%ProgramFiles(x86)%\Microsoft\Edge\Application\msedge.exe",
            r"%ProgramFiles%\Microsoft\Edge\Application\msedge.exe"]
CDN = {"katex": "https://cdn.jsdelivr.net/npm/katex@0.16.11/", "mermaid": "https://cdn.jsdelivr.net/npm/mermaid@11/"}
CODE = re.compile(r"(^[ \t>]*(`{3,}|~{3,})[^\n]*\n.*?^[ \t>]*\2[ \t]*$|(?<!`)(`+)(?!`).+?(?<!`)\3(?!`))", re.S | re.M)
LINK = re.compile(r"(?P<wbang>!?)\[\[(?P<wt>[^\]|#\\]*)(?:#(?P<wh>[^\]|\\]*))?(?:\\?\|(?P<wa>[^\]]*))?\]\]"
                  r"|(?P<mbang>!?)\[(?P<ma>(?:[^\[\]]|\[[^\]]*\])*)\]\((?P<mt><[^>]+>|[^)\s]+)\)")


def outside_code(text, fn):
    """코드 블록과 인라인 코드는 그대로 두고 나머지에만 fn을 적용한다."""
    out, pos = [], 0
    for m in CODE.finditer(text):
        out += [fn(text[pos:m.start()]), m.group(0)]
        pos = m.end()
    return "".join(out) + fn(text[pos:])


def split_props(text):
    m = re.match(r"---\r?\n(.*?)\r?\n---\r?\n", text, re.S)
    return (m.group(1), text[m.end():]) if m else ("", text)


class Exporter:
    def __init__(self, vault, project, out, assets=None):
        self.v, self.p, self.out = vault, project, out
        # 인터넷이 막힌 PC: npm install katex@0.16.11 mermaid@11 을 한 폴더의 node_modules를 --assets로 준다
        self.lib = {k: (assets / k).as_uri() + "/" for k in CDN} if assets else CDN
        self.names = collections.defaultdict(list)
        for root, ds, fs in os.walk(vault):
            ds[:] = [d for d in ds if d not in SKIP_DIRS]
            for f in fs:
                path = Path(root, f)
                self.names[f.lower()].append(path)
                if f.lower().endswith(".md"):
                    self.names[f[:-3].lower()].append(path)
        self.copied, self.used = {}, set()      # 원본 → 결과 폴더 안 경로
        self.problems, self.as_text = [], collections.Counter()

    def resolve(self, target, base):
        """위키링크 이름이나 상대 경로를 볼트 파일로 찾는다. 못 찾거나 여럿이면 문제로 남긴다."""
        t = target.strip()
        hits = self.names.get(t.split("/")[-1].lower(), [])
        want = "/" + t.lower()
        hits = [h for h in hits if ("/" + h.relative_to(self.v).as_posix().lower()).endswith((want, want + ".md"))]
        if len(hits) > 1:
            hits = [h for h in hits if h.parent == base.parent] or hits
        if len(hits) != 1:
            self.problems.append(f"{'같은 이름이 여럿' if hits else '끊긴 링크'}: {base.name} → {target}")
            return None
        return hits[0]

    def allowed(self, path):
        """다른 프로젝트, 000_Guide, Inbox, Home, main_report는 꺼내지 않는다."""
        top = path.relative_to(self.v).parts[0]
        return self.p in path.parents or (top in ("3_Resources", "4_Archive") and path.name != "main_report.md")

    def place(self, path):
        if path not in self.copied:
            sub, stem, n = ("img" if path.suffix.lower() in IMG else "doc"), path.stem, 2
            name = path.name
            while f"{sub}/{name}".lower() in self.used:
                name, n = f"{stem}_{n}{path.suffix}", n + 1
            self.used.add(f"{sub}/{name}".lower())
            self.copied[path] = f"{sub}/{name}"
        return self.copied[path]

    def rewrite(self, text, base, prefix, collect):
        """링크를 사본 경로로 바꾼다. collect가 거짓이면 이미지만 새로 모은다 (링크는 한 단계만)."""
        def sub(m):
            wiki = m["wt"] is not None
            if wiki:
                if not m["wt"].strip():
                    return m["wa"] or m["wh"] or ""
                target, label, bang = m["wt"], m["wa"] or m["wt"].split("/")[-1], m["wbang"]
                path = self.resolve(target, base)
            else:
                raw = m["mt"].strip("<>")
                if re.match(r"[a-z][a-z0-9+.-]*:|#", raw, re.I):
                    return m.group(0)
                target, label, bang = raw, m["ma"], m["mbang"]
                path = Path(os.path.normpath(base.parent / unquote(raw.split("#")[0])))
                if not path.is_file() or self.v not in path.parents:
                    self.problems.append(f"끊긴 링크: {base.name} → {unquote(raw)}")
                    path = None
            if path is None:
                return label
            if path.parent == self.p and path.name in ("report.md", "detail.md"):
                return f"[{label}]({'' if prefix == '' else prefix + 'report.md'}#{path.stem})"
            is_img = path.suffix.lower() in IMG
            if not self.allowed(path) or (path not in self.copied and not collect and not (is_img and bang)):
                self.as_text[path.relative_to(self.v).as_posix()] += 1
                return label
            rel = self.place(path)
            if prefix and rel.startswith("doc/"):
                rel = rel[4:]
            else:
                rel = prefix + rel
            return f"{'!' if is_img and bang else ''}[{label}]({quote(rel, safe='/')})"
        return outside_code(text, lambda s: LINK.sub(sub, s))

    def build_md(self):
        parts = []
        for name in ("report", "detail"):
            f = self.p / f"{name}.md"
            if f.is_file():
                body = split_props(f.read_text(encoding="utf-8"))[1].strip()
                parts.append(f'<a id="{name}"></a>\n\n' + self.rewrite(body, f, "", True))
            else:
                self.problems.append(f"{name}.md 없음")
        for f in sorted(self.p.rglob("*")):
            if f.is_file() and f.name not in ("report.md", "detail.md"):
                self.place(f)
        (self.out / "img").mkdir(parents=True)
        (self.out / "doc").mkdir()
        self.report = "\n\n---\n\n".join(parts) + "\n"
        (self.out / "report.md").write_text(self.report, encoding="utf-8")
        for src in [s for s in self.copied if s.suffix.lower() == ".md"]:
            props, body = split_props(src.read_text(encoding="utf-8"))
            keep = re.findall(r"^(?:source|verified):[ \t]*\S.*$", props, re.M)   # 카드의 출처와 확인 여부는 남긴다
            head = "".join(f"> {k}\n" for k in keep) + ("\n" if keep else "")
            (self.out / self.copied[src]).write_text(head + self.rewrite(body, src, "../", False), encoding="utf-8")
        for src, rel in self.copied.items():
            if src.suffix.lower() != ".md":
                shutil.copy2(src, self.out / rel)

    def check_links(self):
        for f in [self.out / "report.md", *(self.out / "doc").glob("*.md")]:
            def look(s):
                for m in LINK.finditer(s):
                    t = (m["mt"] or "").strip("<>")
                    if m["wt"] is not None:
                        self.problems.append(f"결과물에 위키링크가 남음: {f.name} → {m.group(0)}")
                    elif not re.match(r"[a-z][a-z0-9+.-]*:|#", t, re.I) and not (f.parent / unquote(t.split("#")[0])).is_file():
                        self.problems.append(f"결과물의 끊긴 링크: {f.name} → {t}")
                return s
            outside_code(f.read_text(encoding="utf-8"), look)

    def build_html(self):
        math = []
        def hide(s):
            def keep(m):
                tex = m[1] if m[1] is not None else m[2]
                tex = re.sub(r"^[ \t]*> ?", "", tex, flags=re.M)
                math.append(f'<span class="math" data-d="{int(m[1] is not None)}">{html.escape(tex)}</span>')
                return f"\ue000{len(math) - 1}\ue001"
            return re.sub(r"\$\$(.+?)\$\$|(?<![\\$])\$(?=\S)([^$\n]+?)(?<=\S)\$(?!\d)", keep, s, flags=re.S)
        h = MarkdownIt("commonmark", {"html": True, "breaks": True}).enable(["table", "strikethrough"]).render(
            outside_code(self.report, hide))
        h = re.sub("\ue000(\\d+)\ue001", lambda m: math[int(m[1])], h)
        h = re.sub(r'<pre><code class="language-mermaid">(.*?)</code></pre>', r'<pre class="mermaid">\1</pre>', h, flags=re.S)
        def img(m):
            alt, _, w = m[2].partition("|")
            style = f' style="width:{w}px"' if w.isdigit() else ""
            return f'<img src="{(self.out / unquote(html.unescape(m[1]))).as_uri()}" alt="{alt}"{style}>'
        h = re.sub(r'<img src="([^"]*)" alt="([^"]*)"[^>]*>', img, h)
        # PDF에 이 PC의 경로가 남지 않게 doc/ 링크는 글자로만 둔다
        h = re.sub(r'<a href="(?!https?:|#)[^"]*">(.*?)</a>', r'<span class="ref">\1</span>', h, flags=re.S)
        h = re.sub(r"<blockquote>\s*<p>\[!(\w+)\][+-]?[ \t]*(.*?)(?:<br ?/?>\n?|(?=</p>))",
                   r'<blockquote class="callout \1"><p class="ct">\2</p><p>', h, flags=re.S)
        h = h.replace("<li>[ ] ", "<li>☐ ").replace("<li>[x] ", "<li>☑ ")
        css = """@page{size:A4;margin:16mm 14mm}
body{font-family:"Malgun Gothic",sans-serif;font-size:9.5pt;line-height:1.55;word-break:keep-all;overflow-wrap:break-word}
h1{font-size:20pt;border-bottom:2px solid #333}h2{font-size:15pt;border-bottom:1px solid #bbb}h3{font-size:12pt}
h1,h2,h3,h4{break-after:avoid}#detail{display:block;break-before:page}hr{display:none}
table{border-collapse:collapse;width:100%;font-size:8.5pt}td,th{border:1px solid #bbb;padding:3px 5px;vertical-align:top}
td code{overflow-wrap:anywhere}th{background:#f0f2f5;white-space:nowrap}.katex-display>.katex{font-size:1em}tr{break-inside:avoid}img{max-width:100%;max-height:230mm}p>img{margin:2px}
code,pre{font-family:Consolas,"Malgun Gothic",monospace;font-size:8.5pt}code{background:#f3f4f6;padding:0 2px}
pre{background:#f6f7f9;padding:8px;white-space:pre-wrap}pre code{background:none}
pre.mermaid{background:none;text-align:center;break-inside:avoid}pre.mermaid svg{max-width:100%!important;max-height:230mm}
blockquote{margin:8px 0;padding:2px 12px;border-left:3px solid #bbb;color:#444}
.callout{background:#eef4fc;border-color:#3b7dd8;color:#222}.callout.warning{background:#fff6e5;border-color:#e09a1a}
.ct{font-weight:bold}.ref{color:#345}a{color:#1a5fb4;text-decoration:none}"""
        js = """<script>addEventListener('load',async()=>{let bad=[];
document.querySelectorAll('.math').forEach(e=>{try{katex.render(e.textContent,e,{displayMode:e.dataset.d=='1',throwOnError:true})}catch(x){bad.push('수식: '+x.message)}});
try{mermaid.initialize({startOnLoad:false});for(const e of document.querySelectorAll('pre.mermaid')){try{await mermaid.run({nodes:[e]})}catch(x){bad.push('mermaid: '+(x.message||x))}}}catch(x){bad.push('mermaid: '+x)}
document.querySelectorAll('img').forEach(e=>{if(!e.naturalWidth)bad.push('이미지: '+e.alt)});
const p=document.createElement('p');p.id='render-result';p.hidden=true;p.textContent=JSON.stringify(bad);document.body.append(p)})</script>"""
        self.counts = (h.count("<img "), h.count('class="mermaid"'), len(math))
        return (f'<!doctype html><html lang="ko"><meta charset="utf-8"><title>{html.escape(self.p.name)}</title>'
                f'<link rel="stylesheet" href="{self.lib["katex"]}dist/katex.min.css"><style>{css}</style>'
                f'<script src="{self.lib["katex"]}dist/katex.min.js"></script><script src="{self.lib["mermaid"]}dist/mermaid.min.js"></script>'
                f"<body>{h}{js}</body></html>")

    def build_pdf(self):
        exe = next((p for p in map(os.path.expandvars, BROWSERS) if os.path.exists(p)), None) or next(
            filter(None, map(shutil.which, ("google-chrome", "chromium", "chromium-browser", "microsoft-edge"))), None)
        if not exe:
            self.problems.append("크롬이나 엣지를 찾지 못해 PDF를 만들지 못함")
            return
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as t:
            t = Path(t)
            def run(page, *args):
                return subprocess.run([exe, "--headless=new", "--disable-gpu", f"--user-data-dir={t / 'profile'}",
                                       "--virtual-time-budget=60000", *args, page.as_uri()], capture_output=True, timeout=300)
            (t / "a.html").write_text(self.build_html(), encoding="utf-8")
            dom = run(t / "a.html", "--dump-dom").stdout.decode("utf-8", "replace")
            m = re.search(r'<p id="render-result"[^>]*>(.*?)</p>', dom, re.S)
            if not m:
                self.problems.append("PDF: 화면 그리기가 끝났다는 신호가 없음")
            elif m[1] != "[]":
                self.problems.append(f"PDF에서 못 그린 것: {html.unescape(m[1])}")
            # 그리기가 끝난 화면을 그대로 인쇄한다
            (t / "b.html").write_bytes(re.sub(r"<script.*?</script>", "", dom.replace("\r\n", "\n"), flags=re.S).encode("utf-8"))
            pdf = self.out / "report.pdf"
            run(t / "b.html", "--no-pdf-header-footer", "--generate-pdf-document-outline", f"--print-to-pdf={pdf}")
            if not pdf.is_file() or pdf.stat().st_size == 0:
                self.problems.append("report.pdf가 만들어지지 않음")


def main():
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument("project")
    a.add_argument("--vault", type=Path)
    a.add_argument("--out", type=Path, default=Path.home() / "Documents" / "project_export")
    a.add_argument("--assets", type=Path, help="인터넷 대신 쓸 katex·mermaid가 든 node_modules 폴더")
    if len(sys.argv) == 1:
        a.print_help()
        return 2
    o = a.parse_args()
    v = find_vault(o.vault)
    if not v or not (v / "CLAUDE.md").exists():
        print(f"볼트 루트가 아니다 (CLAUDE.md 없음): {v}")
        return 2
    found = [r.parent for r in (v / "2_Projects").rglob("report.md")
             if r.parent.name == o.project or r.parent.name.startswith(o.project + "_")]
    if len(found) != 1:
        print(f"report.md가 있는 프로젝트를 하나로 정하지 못함: {o.project} → {[f.name for f in found]}")
        return 2
    out = o.out.resolve() / f"{found[0].name}_{datetime.datetime.now():%Y%m%d_%H%M%S}"
    if v == out or v in out.parents:
        print("결과 폴더는 볼트 밖이어야 한다")
        return 2
    if o.assets and not all((o.assets / k / "dist").is_dir() for k in CDN):
        print("--assets 폴더에 katex/dist, mermaid/dist가 없다: %s" % o.assets)
        return 2
    e = Exporter(v, found[0], out, o.assets.resolve() if o.assets else None)
    e.build_md()
    e.check_links()
    e.build_pdf()
    z = out.with_name(out.name + ".zip")
    with zipfile.ZipFile(z, "w", zipfile.ZIP_DEFLATED) as zf:
        for f in sorted(out.rglob("*")):
            if f.is_file():
                zf.write(f, f"{found[0].name}/{f.relative_to(out).as_posix()}")
    n = collections.Counter(r.split("/")[0] for r in e.copied.values())
    print(f"결과: {out}\nzip: {z} ({z.stat().st_size / 1e6:.1f} MB)\ndoc {n['doc']}개, img {n['img']}개")
    if hasattr(e, "counts"):
        print("PDF: 이미지 %d, mermaid %d, 수식 %d" % e.counts)
    print(f"복사하지 않고 글자로 남긴 링크: {len(e.as_text)}곳")
    for k, c in e.as_text.most_common():
        print(f"  - {k} ({c})")
    print(f"문제 {len(e.problems)}건")
    for p in e.problems:
        print(f"  - {p}")
    return 1 if e.problems else 0


if __name__ == "__main__":
    sys.exit(main())
