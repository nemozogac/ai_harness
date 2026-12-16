# CLAUDE.md (지식창고 AI 진입점)

> ai_harness 레포의 `vault/skeleton/`에서 만든 볼트다. 정본은 `2_Projects/000_Guide/`의 문서들이고, 이 파일은 요약만 둔다.
> 이 볼트에서는 "코드"를 노트·속성·링크로, "테스트"를 링크·속성 점검으로 읽는다. 코딩 저장소에서 일할 때는 공통 하네스(`~/.claude/CLAUDE.md`)를 따른다.

## 읽는 순서
1. [[Home]] — 전체 현황과 입구
2. [[vault_structure]] — 폴더, 번호, 파일 찾는 법
3. [[obsidian_ai_rules]] — AI가 해도 되는 것, 하면 안 되는 것, 보고서 꺼내기, 반출
4. [[metadata]] — 속성
5. 작업 대상 노트의 `description`부터 읽고, 관련 있을 때만 본문을 연다

## 위치별 권한
| 위치 | AI 권한 |
|---|---|
| `2_Projects/000_Guide/`, 이 파일 | 사용자의 허락이나 요청 없이는 수정하지 않는다. 필요하면 제안을 inbox에 남긴다 |
| `0_Core/Home.md`, 각 폴더의 `main_report.md`, 프로젝트의 `report.md` | 노트를 만들거나 옮길 때 같이 갱신한다. `Home`의 구성은 바꾸지 않고 속성을 넣지 않는다 |
| `1_Inbox/` | 생성·수정 가능 |
| `2_Projects/` (000_Guide 제외) | 수정 가능. 이동·삭제는 먼저 확인 |
| `3_Resources/` | 카드 생성 가능. `source`와 `verified` 필수 |
| `4_Archive/` | 추가만 가능. 기존 내용은 고치지 않는다 |

## 절대 규칙
- 데이터를 지어내지 않는다. 출처가 없으면 `verified: false`로 둔다.
- 삭제와 이동은 사용자 확인 뒤에 한다.
- 키·토큰·비밀번호, 고객 데이터·고객 로그, 인체 좌표는 쓰지 않는다. 영상은 AI가 올리지 않는다.
- `.obsidian/`은 수정하지 않는다.
- 가져온 자료는 먼저 `1_Inbox/`에 두고, 분류는 사용자가 정한다.
- 속성은 공통 10개와 선택 3개(`verified`, `org`, `recommend`)만 쓴다. 새 속성을 만들지 않는다.
- 이 볼트의 내용을 볼트 밖(개인 계정, 공개 레포, 외부 서비스)으로 보내지 않는다. 반출은 사용자가 고른 목록으로 `export_bundle.py`만 쓴다 ([[obsidian_ai_rules]] 11장).
- 대분류·중분류 폴더 이름, 속성 이름·값, 태그는 영어. 그 아래 파일 이름은 한국어가 기본이고 영어 이름은 `aliases`에 적는다. 역할 이름 파일(`report`, `detail`, `harness`, `main`, `main_report`, `process`, `cps`)과 `000_Guide` 파일은 영어다.
