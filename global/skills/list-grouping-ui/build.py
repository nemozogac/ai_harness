"""항목 JSON을 검사하고 template.html에 넣어 단일 HTML을 만든다.

python3 -I build.py data.json out.html [--overwrite]
형식은 schema.md. 어긋나면 이유를 모두 적고 종료 코드 1로 끝나며 HTML을 만들지 않는다.
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
PLACEHOLDER = "const DATA = null; // __DATA__"
TOP = {"title", "storage_key", "group_word", "group_counter", "item_word", "blank_label", "meta",
       "columns", "card", "search", "categories", "expect", "items"}
ITEM = {"no", "cat", "qty", "fields", "summary", "history"}
TONES = {"ok", "warn"}


def is_int(v):
    return isinstance(v, int) and not isinstance(v, bool)


def check_segment(s, where, err):
    if isinstance(s, str):
        return
    if isinstance(s, dict) and set(s) <= {"text", "tone"} and isinstance(s.get("text"), str) and s.get("tone", "ok") in TONES:
        return
    err.append(f"{where}: 글은 문자열이나 {{\"text\", \"tone\": ok|warn}}이어야 한다")


def check_history(h, where, err):
    if not isinstance(h, dict) or not set(h) <= {"lines", "tables"}:
        err.append(f"{where}: history는 lines·tables만 가진 객체여야 한다")
        return
    for i, line in enumerate(h.get("lines", [])):
        for s in line if isinstance(line, list) else [line]:
            check_segment(s, f"{where}.lines[{i}]", err)
    for i, t in enumerate(h.get("tables", [])):
        w = f"{where}.tables[{i}]"
        if not isinstance(t, dict) or not set(t) <= {"title", "head", "rows", "num", "nowrap", "fit"}:
            err.append(f"{w}: title·head·rows·num·nowrap·fit만 쓴다")
            continue
        head = t.get("head")
        if not isinstance(head, list) or not head or not all(isinstance(x, str) for x in head):
            err.append(f"{w}.head: 비지 않은 문자열 목록이어야 한다")
            continue
        for j, r in enumerate(t.get("rows", [])):
            if not isinstance(r, list) or len(r) != len(head) or not all(isinstance(x, (str, int, float)) and not isinstance(x, bool) for x in r):
                err.append(f"{w}.rows[{j}]: 칸 {len(head)}개짜리 문자열·숫자 목록이어야 한다")
        for k in ("num", "nowrap"):
            if not all(is_int(x) and 0 <= x < len(head) for x in t.get(k, [])):
                err.append(f"{w}.{k}: 0~{len(head) - 1} 사이 열 번호 목록이어야 한다")


def validate(d):
    """틀린 곳을 모두 모아 돌려준다. 첫 오류에서 멈추면 고치고 다시 돌리는 횟수가 늘어난다."""
    err = []
    if not isinstance(d, dict):
        return ["최상위는 객체여야 한다"]
    for k in sorted(set(d) - TOP):
        err.append(f"모르는 칸: {k}")
    for k in ("title", "storage_key", "group_word"):
        if not isinstance(d.get(k), str) or not d[k].strip():
            err.append(f"{k}: 비지 않은 문자열이어야 한다")
    for k in ("group_counter", "item_word", "blank_label", "meta"):
        if k in d and not isinstance(d[k], str):
            err.append(f"{k}: 문자열이어야 한다")
    cols = d.get("columns")
    keys = []
    if not isinstance(cols, list) or not cols:
        err.append("columns: 비지 않은 목록이어야 한다")
    else:
        for i, c in enumerate(cols):
            if not isinstance(c, dict) or set(c) != {"key", "label"} or not all(isinstance(c[x], str) and c[x] for x in c):
                err.append(f"columns[{i}]: {{\"key\", \"label\"}} 둘 다 비지 않은 문자열이어야 한다")
            else:
                keys.append(c["key"])
        if len(set(keys)) != len(keys):
            err.append("columns: key가 겹친다")
    card = d.get("card")
    if not isinstance(card, dict) or not set(card) <= {"top", "title", "sub"} or "title" not in card:
        err.append("card: title(필수)·top·sub만 가진 객체여야 한다")
    else:
        for k, v in card.items():
            if v not in keys:
                err.append(f"card.{k}: columns에 없는 key {v!r}")
    for k in d.get("search", []):
        if k not in keys:
            err.append(f"search: columns에 없는 key {k!r}")
    cats = d.get("categories")
    if not isinstance(cats, list) or not cats or not all(isinstance(c, str) and c for c in cats) or len(set(cats)) != len(cats):
        err.append("categories: 겹치지 않는 비지 않은 문자열 목록이어야 한다")
        cats = []
    exp = d.get("expect")
    if not isinstance(exp, dict) or set(exp) != {"total", "blank"} or not all(is_int(exp[k]) and exp[k] >= 0 for k in exp):
        err.append("expect: {\"total\", \"blank\"} 둘 다 0 이상 정수여야 한다 (원본에서 따로 센 값)")
        exp = None
    items = d.get("items")
    if not isinstance(items, list) or not items:
        return err + ["items: 비지 않은 목록이어야 한다"]
    seen, total, blank, used = set(), 0, 0, set()
    for i, it in enumerate(items):
        w = f"items[{i}]"
        if not isinstance(it, dict):
            err.append(f"{w}: 객체여야 한다")
            continue
        for k in sorted(set(it) - ITEM):
            err.append(f"{w}: 모르는 칸 {k}")
        no = it.get("no")
        if not is_int(no) or no < 1:
            err.append(f"{w}.no: 1 이상 정수여야 한다")
        elif no in seen:
            err.append(f"{w}.no: {no}가 겹친다")
        seen.add(no)
        if it.get("cat") not in cats:
            err.append(f"{w}.cat: categories에 없는 {it.get('cat')!r}")
        used.add(it.get("cat"))
        if "qty" not in it:
            err.append(f"{w}.qty: 없다. 수량을 모르면 null로 적는다")
        elif it["qty"] is None:
            blank += 1
        elif not is_int(it["qty"]) or it["qty"] < 1:
            err.append(f"{w}.qty: 1 이상 정수나 null이어야 한다 (0개 항목은 목록에서 뺀다)")
        else:
            total += it["qty"]
        f = it.get("fields")
        if not isinstance(f, dict):
            err.append(f"{w}.fields: 객체여야 한다")
        else:
            if set(f) != set(keys):
                err.append(f"{w}.fields: columns의 key를 빠짐없이 가져야 한다 (빈 값은 \"\"). 다른 key: {sorted(set(f) ^ set(keys))}")
            if not all(isinstance(v, str) for v in f.values()):
                err.append(f"{w}.fields: 값은 문자열이어야 한다")
        if "summary" in it and not isinstance(it["summary"], str):
            err.append(f"{w}.summary: 문자열이어야 한다")
        if "history" in it:
            check_history(it["history"], f"{w}.history", err)
    for c in cats:
        if c not in used:
            err.append(f"categories: {c!r}에 든 항목이 없다")
    if exp is not None:
        if total != exp["total"]:
            err.append(f"수량 합계 {total}이 expect.total {exp['total']}과 다르다")
        if blank != exp["blank"]:
            err.append(f"수량 미기입 {blank}종이 expect.blank {exp['blank']}과 다르다")
    return err


def main(argv):
    args = [a for a in argv if a != "--overwrite"]
    if len(args) != 2:
        sys.exit(__doc__)
    src, out = args
    if os.path.exists(out) and "--overwrite" not in argv:
        sys.exit(f"{out}이 이미 있다. 덮어쓰려면 --overwrite")
    with open(src, encoding="utf-8") as f:
        data = json.load(f)
    err = validate(data)
    if err:
        print(f"HTML을 만들지 않았다. 형식 오류 {len(err)}건:", file=sys.stderr)
        for e in err:
            print(" -", e, file=sys.stderr)
        sys.exit(1)
    with open(os.path.join(HERE, "template.html"), encoding="utf-8") as f:
        tpl = f.read()
    if tpl.count(PLACEHOLDER) != 1:
        sys.exit("template.html에 데이터 자리가 정확히 한 번 있어야 한다")
    # 문자열 안의 </script>와 JS 줄바꿈 문자가 스크립트를 끊지 않게 한다
    js = json.dumps(data, ensure_ascii=False).replace("</", "<\\/").replace("\u2028", "\\u2028").replace("\u2029", "\\u2029")
    html = tpl.replace(PLACEHOLDER, f"const DATA = {js};")
    with open(out, "w", encoding="utf-8") as f:
        f.write(html)
    items = data["items"]
    print(f"만듦: {out} (항목 {len(items)}종, 수량 {data['expect']['total']}개, 수량 미기입 {data['expect']['blank']}종, 분류 {len(data['categories'])}개)")


if __name__ == "__main__":
    main(sys.argv[1:])
