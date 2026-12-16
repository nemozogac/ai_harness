---
description: "tags 속성에 쓸 수 있는 태그와 org 속성의 값 목록. 새 태그는 여기에 먼저 더한다."
status: inProgress
created: {{DATE}}
updated: {{DATE}}
tags:
  - obsidian
projects: []
related: []
source:
aliases:
  - tag_list
code:
  - obsidian-vault
---
# 태그 목록

태그는 영어 소문자, 낱말 사이는 `-`다. 가져올 때(`import_bundle.py`) 개인 볼트 목록에 없는 태그는 판정표에 "확인할 것"으로 나온다. 개인 볼트에 이미 있는 이름을 쓰면 그대로 맞는다.

| 태그 | 뜻 |
|---|---|
| `obsidian` | 볼트 자체의 구조·규칙 |
| `ai-rules` | AI가 따르는 규칙 |
| `template` | 노트 틀 |
| `project-docs` | 프로젝트 문서 작성법 |
| `harness` | 코딩 하네스 |
| `robotics` | 로봇 |
| `coding-guideline` | 코딩 원칙 |

## org 값
| 값 | 뜻 |
|---|---|
| `personal` | 개인 |
| `school` | 학교 |

회사 이름은 `new_vault.py --org <값>`으로 이 표에 더해진다.
