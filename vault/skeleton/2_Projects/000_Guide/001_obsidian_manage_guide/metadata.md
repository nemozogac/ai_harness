---
description: "이 볼트에서 쓰는 속성 13개(공통 10개, 선택 3개), 값 목록, 작성 규칙."
status: inProgress
created: {{DATE}}
updated: {{DATE}}
tags:
  - obsidian
projects: []
related:
  - "[[tag_list]]"
  - "[[code_list]]"
source: "ai_harness 레포 vault/skeleton"
aliases:
  - metadata
code:
  - obsidian-vault
---
# 메타데이터

속성은 아래 13개만 쓴다. 개인 볼트와 같아야 가져올 때 그대로 맞는다. 홈 화면과 루트 `CLAUDE.md`만 속성이 없다.

## 1. 공통 속성 (모든 노트, 값이 없어도 줄은 지우지 않는다)
| 속성 | 값 | 설명 |
|---|---|---|
| `description` | 한국어 1~2문장, 큰따옴표 | AI가 본문을 열지 않고 관련성을 판단하는 요약 |
| `status` | inbox / inProgress / completed | 현재 상태 |
| `created`, `updated` | `YYYY-MM-DD` | 만든 날, 고친 날 |
| `tags` | [[tag_list]]의 태그 배열 | 무엇에 관한 내용인가 |
| `projects` | 프로젝트 허브 위키링크 배열 | 첫 번째가 주 프로젝트. 허브와 `main_report`는 비운다 |
| `related` | 위키링크 배열 | 직접 관련된 노트만, 한쪽에만, 보통 5개 이하 |
| `source` | URL 또는 짧은 설명 | 출처. 리소스는 필수 |
| `aliases` | 배열 | 영어 이름, 다른 표기, 예전 이름 |
| `code` | [[code_list]]의 키워드 배열 | 둘 이상의 프로젝트·노트를 묶을 때만 |

## 2. 선택 속성 (그 영역에서만 줄을 쓴다)
| 속성 | 영역 | 값 |
|---|---|---|
| `verified` | 3_Resources(필수), 4_Archive(가져온 기록) | true / false. 직접 원문을 대조했을 때만 true |
| `org` | 프로젝트 허브(`report`, `main`) | 소속 조직. 값은 [[tag_list]] 아래의 org 목록에서 고른다 |
| `recommend` | 독후감 노트 | yes / no / 빈칸 |

## 3. 작성 규칙
1. 속성 이름과 값은 영어, `description`은 한국어. 날짜는 `YYYY-MM-DD`.
2. 배열은 `- 값`, 위키링크는 큰따옴표로 감싼다 (`"[[노트]]"`).
3. `description`, `status`, `created`, `updated`, `tags`는 항상 채운다. `projects`는 프로젝트 문서에서(000_Guide 제외), `source`는 리소스에서 채운다.
4. 영역은 최상위 폴더가, 허브인지는 파일 이름이 알려 준다. 그것을 태그로 쓰지 않는다.
5. 새 태그·code는 목록에 먼저 더한다. 값을 지어내지 않는다. 개수·목록 같은 파생 값은 속성에 적지 않는다.
6. 카드가 어디에 쓰이는지는 본문이 아니라 속성(`projects`, `code`, `related`)으로 적는다.
