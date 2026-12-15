"""xlsx를 시트별 행 목록 JSON으로 푼다. 표준 라이브러리만 쓴다 (openpyxl이 없는 PC가 있다).

python3 -I read_xlsx.py 원본.xlsx 결과.json
- 행마다 엑셀 행 번호 `r`을 남긴다. 빈 행은 빠지므로 원본 위치는 `r`로 찾는다.
- 칸 값은 엑셀에 저장된 그대로다. 날짜는 일련번호(예: 46000)로 나올 수 있고, 수식은 마지막 계산 값이다.
"""
import json
import os
import posixpath
import re
import sys
import xml.etree.ElementTree as ET
import zipfile

NS = "{http://schemas.openxmlformats.org/spreadsheetml/2006/main}"
REL = "{http://schemas.openxmlformats.org/officeDocument/2006/relationships}id"


def col_index(ref):
    c = 0
    for ch in re.match(r"[A-Z]+", ref)[0]:
        c = c * 26 + ord(ch) - 64
    return c - 1


def read(path):
    z = zipfile.ZipFile(path)
    names = z.namelist()
    shared = []
    if "xl/sharedStrings.xml" in names:
        shared = ["".join(t.text or "" for t in si.iter(NS + "t")) for si in ET.fromstring(z.read("xl/sharedStrings.xml"))]
    rels = {x.get("Id"): x.get("Target") for x in ET.fromstring(z.read("xl/_rels/workbook.xml.rels"))}
    out = {}
    for sheet in ET.fromstring(z.read("xl/workbook.xml")).iter(NS + "sheet"):
        target = rels[sheet.get(REL)]
        target = target.lstrip("/") if target.startswith("/") else posixpath.normpath("xl/" + target)
        root = ET.fromstring(z.read(target))
        rows = []
        for row in root.iter(NS + "row"):
            cells = {}
            for c in row.iter(NS + "c"):
                v, t = c.find(NS + "v"), c.get("t")
                if t == "s" and v is not None:
                    x = shared[int(v.text)]
                elif t == "inlineStr":
                    x = "".join(i.text or "" for i in c.iter(NS + "t"))
                else:
                    x = v.text if v is not None else None
                if x is not None:
                    cells[col_index(c.get("r"))] = x
            if cells:
                rows.append({"r": int(row.get("r")), "cells": cells})
        width = max((max(r["cells"]) + 1 for r in rows), default=0)
        out[sheet.get("name")] = {
            "state": sheet.get("state") or "visible",
            "merged": [m.get("ref") for m in root.iter(NS + "mergeCell")],
            "rows": [{"r": r["r"], "cells": [r["cells"].get(i, "") for i in range(width)]} for r in rows],
        }
    return out


if __name__ == "__main__":
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    if os.path.exists(sys.argv[2]):
        sys.exit(f"{sys.argv[2]}이 이미 있다")
    with open(sys.argv[2], "w", encoding="utf-8") as f:
        json.dump(read(sys.argv[1]), f, ensure_ascii=False, indent=1)
    print(sys.argv[2])
