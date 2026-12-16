# 🏠 {{VAULT_NAME}}

## 📂 폴더
| 폴더 | 역할 | 현황 |
|---|---|---|
| `1_Inbox/` | 분류 전 임시 보관 | [[1_Inbox/main_report\|Inbox 현황]] |
| `2_Projects/` | 작업 기록 | [[2_Projects/main_report\|Projects 현황]] |
| `3_Resources/` | 참고 지식 (지식 카드) | [[3_Resources/main_report\|Resources 현황]] |
| `4_Archive/` | 이력과 자료 | [[4_Archive/main_report\|Archive 현황]] |

## 🚀 프로젝트
| 번호 | 이름 | 상태 | 수정일 | 개요 |
|---|---|---|---|---|

## 🧭 볼트 사용법 (000 Guide)
| 문서 | 언제 보나 |
|---|---|
| [[vault_structure]] | 폴더 역할, 번호 붙이는 법, 파일 찾는 법 |
| [[metadata]] | 속성의 종류와 뜻 |
| [[tag_list]] · [[code_list]] | 태그·묶음 키워드를 붙이거나 새로 만들 때 |
| [[obsidian_ai_rules]] | AI 권한과 절차, 보고서 꺼내기, 반출 |
| [[templates]] | 프로젝트 구성, 문서 쓰는 법, 새 노트의 틀 |
| [[a_001_001_vault_changelog]] | 구조와 규칙이 언제 바뀌었나 |

## ✅ 진행 중인 일
사용자가 직접 보고 정할 것을 모은다.
- [ ]

## 🕒 최근 수정
```dataview
TABLE split(file.folder, "/")[0] AS 영역, updated AS 수정일
FROM "2_Projects" OR "3_Resources" OR "4_Archive" OR "1_Inbox"
WHERE !contains(file.path, "003_templates/templates")
SORT updated DESC, file.mtime DESC
LIMIT 10
```

## 📥 inbox 대기
```dataview
LIST description
FROM "1_Inbox"
WHERE status = "inbox"
SORT created ASC
```

---
이 화면은 `main_report` 4곳을 모은 것이다. 노트를 만들거나 옮기면 프로젝트 `report` → 최상위 `main_report` → 이 화면 순서로 같이 고친다. 표로 보이지 않는 구역은 Dataview 플러그인이 꺼져 있는 것이다.
