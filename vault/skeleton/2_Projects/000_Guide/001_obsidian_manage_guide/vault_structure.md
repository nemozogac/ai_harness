---
description: "이 볼트의 폴더 구성, 번호 붙이는 법, 이름 규칙, 노트가 흐르는 방향, 파일 찾는 법."
status: inProgress
created: {{DATE}}
updated: {{DATE}}
tags:
  - obsidian
projects: []
related: []
source: "ai_harness 레포 vault/skeleton"
aliases:
  - vault_structure
code:
  - obsidian-vault
---
# 볼트 구성

> 개인 볼트와 **같은 구조와 번호 방식**을 쓴다. 그래야 나중에 `import_bundle.py`가 번호만 바꿔 그대로 옮길 수 있다.

## 1. 전체 구성
```plain text
CLAUDE.md            AI 진입점 (루트에 있어야 자동으로 읽힌다, 속성 없음)
.vault.json          볼트 고유 id (new_vault.py가 만든다. 가져오기 기록이 이 id로 묶인다)
0_Core/Home.md       홈 화면 (속성 없음)
1_Inbox/             분류 전 자료 + main_report.md
2_Projects/          작업 기록 + main_report.md
  000_Guide/         볼트 규칙·AI 지침·템플릿 (허브 없음)
  100_Company_main/  회사 메인. 회사 묶음 폴더 <번호>_<회사>/ 안에 <번호>_<순번 3자리>_<이름>/
  200_Company_side/  회사 사이드. 201_<이름>/ ...
3_Resources/         지식 카드 + main_report.md. R_<분류>/r_<묶음>_<이름>/r_<묶음>_<순번>_<이름>.md
4_Archive/           이력과 자료 + main_report.md. A_<분류>/a_<묶음>_<이름>/a_<묶음>_<순번>_<이름>.md
```

## 2. 번호
- 프로젝트, 리소스, 아카이브는 **각자의 분류표**를 쓴다. 백의 자리가 분류, 뒤 두 자리가 분류 안의 순번이다. 세 분류표는 서로 독립이고, 어느 프로젝트 것인지는 `projects` 속성으로 잇는다.
- 회사 메인 프로젝트 번호는 **회사 묶음 번호 + 세 자리 순번**이다 (`120_001_이름`). 묶음 폴더에는 허브를 두지 않는다.
- 리소스·아카이브는 묶음 폴더 안에서 `r_101_001`, `a_101_001`처럼 001부터 붙인다. 카드가 많으면 묶음 안에 번호 붙은 하위 폴더(`r_301_100_nav/`, 안의 카드는 101~199)를 둔다. 번호 없는 하위 폴더는 만들지 않는다.
- 새 번호는 그 폴더의 마지막 번호 다음 것이다. 번호를 바꾸는 것은 빈 번호를 당겨 메울 때만 된다 (링크·목록을 같이 고치고 변경 기록에 옛 번호를 적는다).
- 번호는 이름에만 있다. `id` 속성은 없다. inbox 노트는 번호가 없다.

| 분류표 | 폴더 |
|---|---|
| 프로젝트 | `000_Guide`, `100_Company_main`, `200_Company_side` (개인 볼트에는 300 개인 개발 ~ 700 학교가 더 있다) |
| 리소스 | `R_100_Engineering`, `R_200_Computer_and_AI`, `R_300_Coding`, `R_700_Sensor_and_module` |
| 아카이브 | `A_000_Obsidian_changelog`, `A_100_Project_changelog`, `A_200_Documents`, `A_300_Images`, `A_400_Videos`, `A_500_Audio`, `A_600_Links`, `A_700_Programs` |

새 분류 폴더가 필요하면 개인 볼트에 같은 이름이 있는지 먼저 본다 (가져올 때 이름으로 맞춘다).

## 3. 파일 이름
| 종류 | 이름 | 예 |
|---|---|---|
| 프로젝트 | 폴더 `번호_이름/`, 허브 `report.md`, 문서 `detail.md`·`harness.md` (번호 없이) | `120_001_line_tracer/report.md` |
| 자유 양식 프로젝트 | 허브 `main.md`와 `harness.md` 둘만 | `201_team_notes/main.md` |
| 리소스 | `r_묶음번호_순번_한국어_이름.md` | `r_101_001_강체_변환과_순기구학.md` |
| 아카이브 | `a_묶음번호_순번_이름.md`, 프로젝트 이력은 `a_번호_001_process.md`, `a_번호_002_cps.md` | `a_101_001_process.md` |

- 대분류·중분류(최상위, 분류, 묶음, 프로젝트 폴더) 이름은 영어 snake_case. 그 아래 파일 이름은 한국어가 기본이고 영어 이름은 `aliases`에 적는다. 역할 이름 파일과 `000_Guide` 파일은 영어다.
- 링크를 깨는 글자(`[ ]`, `#`, `|`, `^`)와 괄호는 이름에 넣지 않는다.
- 모든 파일은 최상위 폴더부터 다섯 단계 안에 둔다 (`2_Projects/100_Company_main/120_x/120_001_y/report.md`가 가장 깊다). 그래서 회사 메인 프로젝트 폴더 안에는 하위 폴더를 두지 않는다.
- 프로젝트 문서는 이름이 겹치므로 링크에 폴더를 붙인다: `[[120_001_line_tracer/detail|detail]]`.

## 4. 노트가 흐르는 방향
```mermaid
flowchart LR
  I["1_Inbox<br>분류 전"] -->|현행 문서| P["2_Projects"]
  I -->|다시 쓸 지식| R["3_Resources"]
  I -->|이력·자료| A["4_Archive"]
  P -. 자료는 링크 .-> A
```
- 프로젝트에는 지금 읽고 고치는 문서와 지금 지킬 규칙만 둔다. 지나간 이력(진행 기록, 결정, 폐기된 설계, 해결된 문제)은 아카이브로 보낸다.
- 아카이브는 저장소다. 자료 파일은 아카이브에 두고 프로젝트·리소스에서 링크한다. 아카이브는 추가만 한다.
- 프로젝트가 끝나도 폴더는 옮기지 않는다. 허브의 `status`만 `completed`로 바꾼다.

## 5. 찾는 법
현황은 프로젝트 `report.md` → 최상위 폴더 `main_report.md` → `0_Core/Home.md` 순서로 모인다. 찾을 때는 위에서 아래로 내려간다.
- 번호를 알면: 첫 글자와 백의 자리로 폴더가 정해진다 (`r_2xx` → `R_200_...`, `a_1xx` → `A_100_...`, `120_xxx` → `100_Company_main/120_.../`).
- 주제로 찾을 때: `tags`와 `description`으로 좁힌 뒤 본문을 연다.
- 프로젝트의 관련 자료: `projects`에 그 프로젝트 허브가 들어 있는 노트.
