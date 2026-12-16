---
description: ""
status: inProgress
created: <% tp.date.now("YYYY-MM-DD") %>
updated: <% tp.date.now("YYYY-MM-DD") %>
tags: []
projects: []
related: []
source:
aliases: []
code: []
org:
---
# report (기획)

## 1. 개요와 문제 정의

### 1.1 개요
<!-- 이 일을 하게 된 계기를 최대 3줄로 쓴다. 모르는 값은 "확인 필요", 기록이 없으면 "기록 없음"으로 쓴다. 날짜를 추정해서 넣지 않는다. -->
-
-
-

### 1.2 목표 성능
<!-- 측정하기 전에 목표를 먼저 적고, 첫 baseline 결과로 조정한다. 측정 방법(횟수·조건)이 필요하면 열을 추가한다. -->
| 항목 | 목표 |
|---|---|

### 1.3 구성 스펙
<!-- 필요한 준비물이다 (사용자, 장비, 소프트웨어 환경 등). -->
| 구분 | 내용 |
|---|---|

### 1.4 해결 방안
-

## 2. 시스템 구성

### 2.1 시스템 환경
<!-- 버전은 실제 설치된 값을 확인해서 적고 확인일을 남긴다. -->
| 항목 | 값 | 확인일 |
|---|---|---|
| 저장소 / 작업 폴더 / 기본 브랜치 | | <% tp.date.now("YYYY-MM-DD") %> |
| OS / 하드웨어 | | |
| 언어·런타임 / 가상환경 경로 | | |
| 외부 장비·시뮬레이터·서비스 (주소·포트) | | |

### 2.2 라이브러리·의존성
<!-- 실제 requirements와 설치된 버전을 확인해서 적는다. -->
| 이름 | 버전 | 용도 | 비고 (lock 파일, 설치 주의) |
|---|---|---|---|

### 2.3 아키텍처
**호출 구조**
```mermaid
flowchart LR
  UI["ui"] --> SEQ["core/sequence"]
  SEQ --> COMM["core/comm<br>통신·센서"]
  SEQ --> CTRL["core/control<br>제어"]
  SEQ --> COMP["core/compute<br>연산"]
  CFG[("config")] --> SEQ
```

**데이터 흐름**
- 입력이 어떤 모듈을 거쳐 어떤 결과 파일로 나오는지

**화면 구성**
- (화면이 있으면)

**파일 트리와 역할**
<!-- 저장소 폴더·파일을 트리로 그리고 줄마다 `# 역할`을 붙인다. `[ ]`에 공통 하네스의 계층(ui / comm / control / compute / sequence / config)을, `(F번호)`에 detail 3장의 기능을 적는다. 실제 저장소에서 확인한 날짜를 함께 적는다. 구조 경계 규칙은 harness에, 알려진 위반은 process에 쓴다. -->
```plain text
project/                     # 프로젝트 한 줄 설명
├─ main.py                   # [ui] 진입점: UI 생성과 실행만
├─ ui/                       # [ui] 사용자 입력 → core 호출 → 결과 표시
│  └─ main_window.py         #   메인 창 (F?)
├─ core/
│  ├─ comm/                  # [comm] 장비·센서 데이터 취득·파싱
│  ├─ control/               # [control] SDK 기반 로봇·시뮬 제어
│  ├─ compute/               # [compute] 최적화·기하 계산 (I/O·SDK 없음)
│  └─ sequence/              # [sequence] 위 셋을 조합하는 작업 흐름
├─ config/                   # [config] 공유 변수·상수·경로 (yaml) + 로더
├─ tests/                    # 자동 테스트 (계층 규칙 테스트 포함)
├─ scripts/                  # 실행·재현·빌드 스크립트
├─ docs/progress.md          # 로컬 진행 파일
└─ result/                   # 실행 결과 (config에 저장하지 않음)
```

### 2.4 알고리즘
<!-- 전체 흐름과 단계별 순서. 주제마다 입력 → 절차 → 종료·수렴 조건 → 출력을 적는다. 파라미터와 역할은 detail 4.9의 표에 둔다. -->

### 2.5 명칭 사전
<!-- 문서의 용어와 코드 이름을 1:1로 맞춘다. 새 클래스·모듈·config 키를 만들 때 먼저 여기에 등록한다. -->
| 용어 | 코드 이름 | 종류 (클래스 / 모듈 / 변수 / config 키) | 정의 · 단위 |
|---|---|---|---|

## 문서
- 상세 (범위, 요구사항, 기능 구성, 모델 검증): [[<% tp.file.folder() %>/detail|detail]]
- 규칙: [[<% tp.file.folder() %>/harness|harness]]
- 진행 이력과 결정 기록(CPS): `4_Archive`의 같은 번호 묶음 폴더 (`process`, `cps`)

## 종료 시
허브에 결론, 보관 위치, 재개 방법을 적고 `status: completed`로 바꾼다. 폴더는 옮기지 않는다.
