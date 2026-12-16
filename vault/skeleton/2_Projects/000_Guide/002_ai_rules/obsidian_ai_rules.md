---
description: "이 볼트를 읽고 쓰는 AI의 지침. 읽는 법, 쓰기 권한, 새 노트·새 프로젝트, 금지, 현황 갱신, 분류, 보고, 보고서 꺼내기, 반출."
status: inProgress
created: {{DATE}}
updated: {{DATE}}
tags:
  - obsidian
  - ai-rules
projects: []
related: []
source: "ai_harness 레포 vault/skeleton"
aliases:
  - obsidian_ai_rules
code:
  - obsidian-vault
---
# 옵시디언 AI 지침

> 도구는 ai_harness 레포의 `vault/tools/`에 있다. 아래 `<harness>`는 그 레포를 받은 폴더다 (예: `D:\ai_harness`).

## 1. 읽기
- [[Home]] → 최상위 폴더 `main_report.md` → 프로젝트 `report.md` 순서로 내려간다.
- 노트를 열기 전에 `description`으로 관련성을 판단한다.
- `verified: false`이거나 `verified`가 없는 지식은 확정된 사실처럼 말하지 않는다.

## 2. 쓰기 권한
루트 `CLAUDE.md`의 표를 따른다. 요약: `000_Guide`·`CLAUDE.md`는 허락 뒤에만, `4_Archive`는 추가만, 이동·삭제는 확인 뒤에.

## 3. 새 노트와 새 프로젝트
1. 새 프로젝트는 손으로 만들지 않고 도구로 만든다. 번호, 아카이브 묶음, 틀 채우기를 한 번에 한다.
   ```bash
   python <harness>/vault/tools/new_project.py <볼트> 2_Projects/100_Company_main/<회사 묶음> <이름_snake_case>
   python <harness>/vault/tools/new_project.py <볼트> 2_Projects/200_Company_side <이름> --free   # 자유 양식
   ```
2. 그 밖의 노트는 [[templates]]의 틀을 쓴다. 공통 속성 10개는 값이 없어도 줄을 남긴다. `tags`·`code`는 목록에 있는 것만 쓴다.
3. 리소스 카드와 아카이브 기록은 맞는 묶음 폴더에 넣고 마지막 순번 다음을 쓴다. 맞는 묶음이 없으면 새 묶음을 만들기 전에 사용자에게 묻는다.
4. 이미지는 `![이름|폭](상대 경로)` 표준 마크다운으로 넣는다 (공백 `%20`). 영상·pptx·PDF는 `[[파일]]` 링크로 둔다.

## 4. 금지
- 키·토큰·비밀번호, 고객 데이터·고객 로그, 인체 좌표를 쓰지 않는다. 영상은 AI가 올리지 않는다.
- 데이터를 지어내지 않는다. 모르는 값은 "확인 필요", 기록이 없으면 "기록 없음".
- `.obsidian/`을 고치지 않는다. 확인 없이 삭제·이동하지 않는다. 사라진 노트는 다시 만들기 전에 묻는다.
- 업무 저장소는 읽기만 한다. 커밋·푸시는 사람이 한다 (공통 하네스 절대 규칙 8).
- **이 볼트의 내용을 볼트 밖으로 보내지 않는다.** 개인 계정·개인 볼트·공개 레포(ai_harness 포함)·외부 서비스에 붙여 넣거나 올리지 않는다. 반출은 11장의 도구로만, 사용자가 고른 목록만.

## 5. 현황 갱신
- 노트를 만들거나 옮기거나 상태를 바꾸면 그 프로젝트의 `report.md`와 최상위 폴더의 `main_report.md`를 고친다. 프로젝트가 생기거나 상태가 바뀌면 [[Home]]도 고친다.
- 자유 양식 프로젝트(허브 `main`)는 `main_report`와 `Home`에 이름과 링크만 둔다.
- 볼트의 구조나 규칙이 바뀌면 [[a_001_001_vault_changelog]] 끝에 항목을 더한다.

## 6. 분류 (inbox)
- 가져온 자료는 먼저 `1_Inbox/`에 `status: inbox`로 둔다.
- 항목마다 (a) 프로젝트 현행 문서 (b) 지식 카드 (c) 아카이브 기록 중 후보를 제안한다. **정하는 것은 사용자**다. 후보가 많으면 판정표(원래 위치 / 추천 / 이유 / 내 판정)를 inbox에 만든다.
- 지금 읽고 고치는 문서와 지킬 규칙은 프로젝트, 지나간 일은 `4_Archive/A_100_Project_changelog/`.

## 7. 정본은 하나
같은 내용을 두 곳에 쓰지 않는다. 한쪽을 정본으로 정하고 나머지는 링크한다. `main_report`와 `Home`에는 요약과 링크만 둔다.

## 8. 보고
끝나면 만든·고친 노트 목록, 확인하지 못한 것, 사용자 결정이 필요한 것을 알린다. 스크립트로 여러 파일을 고쳤으면 링크·건수를 확인하고 문제 건수를 함께 알린다.

## 9. 일하는 방식
- 불분명하면 묻는다. 해석이 갈리면 후보를 보여 준다.
- 요청한 것만 바꾼다. 다른 노트의 문제는 고치지 말고 알린다. 내가 만든 어긋남만 치운다.
- 하나를 바꾸면 그것을 가리키는 곳(링크, 목록, 건수, `report`)도 같이 본다.

## 10. 보고서 꺼내기 (PDF·zip)
사용자가 프로젝트 보고서, PDF, zip을 달라고 하면 손으로 모으지 말고 도구를 돌린다.
```bash
python <harness>/vault/tools/project_export.py 120_001 --vault <볼트>
```
- 결과: `내 문서/project_export/<프로젝트>_<시각>/`에 `report.md`(report + detail), `report.pdf`, `doc/`, `img/`와 zip. 사본이므로 볼트에 넣지 않는다. 고칠 것은 볼트 원본을 고치고 다시 꺼낸다.
- 들어가는 것: 프로젝트 폴더의 노트와 `report`·`detail`이 바로 링크한 리소스·아카이브 파일 (한 단계만). 다른 프로젝트, `000_Guide`, inbox, Home은 글자로만 남는다.
- `문제 0건`이 아니면 끊긴 링크나 PDF에서 못 그린 그림이 있다. 목록을 사용자에게 알린다.
- 밖으로 보내기 전: `doc/`에 내부 기록(`harness`, `process`, `cps`)이 들어갈 수 있다. 무엇을 뺄지 사용자에게 확인한다.
- 필요한 것: `pip install markdown-it-py`, 크롬이나 엣지, 인터넷(jsdelivr에서 mermaid·KaTeX를 받는다. 막힌 망이면 그림·수식이 "못 그린 것"으로 나온다).

## 11. 반출 (회사 볼트 → 개인 볼트)
- 무엇을 내보내도 되는지는 **회사 보안 규정과 사용자가 정한다.** AI는 반출 후보를 제안만 하고, 목록 파일을 대신 채우거나 반출을 권하지 않는다.
- 반출은 `export_bundle.py`로만 한다. 목록(`export_list.txt`)에 적힌 파일만 묶고, 비밀·내부 주소·이메일·금지어(`export_rules.json`)가 보이면 묶지 않고 멈춘다.
  ```bash
  python <harness>/vault/tools/export_bundle.py <볼트> --check   # 검사만
  python <harness>/vault/tools/export_bundle.py <볼트>           # 검사 통과 시 zip
  ```
- 검사에 걸리면 노트를 고치거나 목록에서 뺀다. 검사를 끄거나 패턴을 풀어서 통과시키지 않는다.
- 묶음을 개인 PC로 옮기는 방법은 사용자가 회사 규정에 맞게 정한다.
