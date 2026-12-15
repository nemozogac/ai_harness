# 항목 JSON 형식

`build.py`가 이 형식을 검사한다. 모르는 칸, 빠진 칸, 합계 불일치는 모두 오류이고 HTML을 만들지 않는다.

```json
{
  "title": "판교사무소 재고 로봇 묶기",
  "storage_key": "robot-grouping:9fc2167dc548",
  "group_word": "로봇",
  "group_counter": "대",
  "item_word": "품목",
  "blank_label": "재고 미기입",
  "meta": "기준: 재고 2026-12-14",
  "columns": [{"key": "code", "label": "품번"}, {"key": "name", "label": "품명"}, {"key": "spec", "label": "규격"}],
  "card": {"top": "code", "title": "name", "sub": "spec"},
  "search": ["code", "name", "spec"],
  "categories": ["본체", "손목"],
  "expect": {"total": 3, "blank": 1},
  "items": [
    {"no": 1, "cat": "본체", "qty": 3, "fields": {"code": "A-1", "name": "몸통", "spec": ""},
     "summary": "입고: 개발부 창고 11/26",
     "history": {"lines": ["A-1 · 규격", ["입고 3개 → ", {"text": "일치", "tone": "ok"}]],
                 "tables": [{"title": "이동 기록 1건", "head": ["날짜", "수량"], "rows": [["2026-11-26", 3]], "num": [1], "nowrap": [0]}]}},
    {"no": 2, "cat": "손목", "qty": null, "fields": {"code": "B-7", "name": "손목", "spec": "왼팔"}}
  ]
}
```

## 칸
| 칸 | 필수 | 뜻 |
|---|---|---|
| `title` | 예 | 화면 제목, 탭 제목 |
| `storage_key` | 예 | 묶음을 저장하는 localStorage 키. `<작업이름>:<원본 파일 sha256 앞 12자리>`로 짓는다. 같은 원본으로 다시 만들면 같은 키를 써야 묶음이 이어진다 |
| `group_word` | 예 | 묶음을 부르는 말. "로봇" → "로봇으로 묶기", "로봇 이름", CSV 파일 이름 "로봇묶음_…" |
| `group_counter` | | 묶음 수 단위. 기본 "개" ("3대") |
| `item_word` | | 항목을 부르는 말. 기본 "항목" |
| `blank_label` | | 수량을 모르는 항목 구역 이름. 기본 "수량 미기입" |
| `meta` | | 제목 옆 작은 글 (기준 날짜 등) |
| `columns` | 예 | 원본 열. CSV 열 순서이기도 하다. 앞에 No, 뒤에 수량이 붙는다 |
| `card` | 예 | 카드에 보일 열: `top` 왼쪽 위 작은 글, `title` 굵은 이름(필수), `sub` 아래 흐린 글 |
| `search` | | 검색할 열. 기본은 모든 열 |
| `categories` | 예 | 분류 순서. 왼쪽 목록, 묶음 안, CSV 표가 이 순서다. 빈 분류는 오류 |
| `expect` | 예 | **원본에서 따로 센** 수량 합계와 수량 미기입 종 수. 항목에서 더한 값과 다르면 오류 |
| `items` | 예 | 항목 목록 |

## 항목
| 칸 | 필수 | 뜻 |
|---|---|---|
| `no` | 예 | 1 이상 정수, 겹치지 않음. 낱개 id가 `no-순번`이라 **다시 만들 때 바꾸면 저장된 묶음이 깨진다** |
| `cat` | 예 | `categories` 중 하나 |
| `qty` | 예 | 1 이상 정수, 또는 원본에 수량이 없으면 `null`. null 항목은 카드 한 장, 합계에서 뺀다 |
| `fields` | 예 | `columns`의 key를 빠짐없이, 값은 문자열 (빈 값은 `""`) |
| `summary` | | 카드 아래 한 줄 |
| `history` | | 있으면 카드에 `이력` 버튼이 생긴다. `lines`(문단 목록)와 `tables`(표 목록) |

- `lines`의 한 줄: 문자열, `{"text", "tone": "ok"|"warn"}`, 또는 둘을 섞은 목록(한 문단 안에 이어 붙임).
- `tables`의 표: `head` 열 이름, `rows` 칸 수가 같은 행들, `num` 오른쪽 정렬할 열 번호, `nowrap` 줄바꿈하지 않을 열 번호, `fit` 표를 내용 폭으로, `title` 표 위 제목.
- 이력 내용은 변환할 때 계산해서 넣는다. 화면은 받은 대로만 그린다.
