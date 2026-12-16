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
verified: false
---
# process (진행)

<!-- 지금 어디까지 왔고, 언제 무엇을 했고, 무엇이 남았는지 기록한다. 맨 위에 현재 단계와 마지막 검증 수준(❌⚪🟠🟢), 기준일을 적는다. -->
**현재 단계**: 프로젝트 초기화 · 마지막 검증 수준: ❌ 미검증 · 기준일: <% tp.date.now("YYYY-MM-DD") %>

## 1. 재개 지점
<!-- 다음 세션(사람 또는 AI)이 여기서 바로 이어서 시작할 수 있게 쓴다. -->
**다음에 할 일**
-

**재개할 때 첫 명령**
```bash

```

**주의할 판단**
-

## 2. 일정
<!-- 실제 날짜가 기록된 작업만 넣는다. 날짜를 추정해서 넣지 않는다. -->
```mermaid
gantt
  title 일정
  dateFormat YYYY-MM-DD
  section 기반
  환경 구성 :active, g1, <% tp.date.now("YYYY-MM-DD") %>, 7d
```

## 3. 진행 기록
<!-- 작업과 문제를 항목 하나씩 쓴다. 새 항목은 끝에 추가하고, 상태가 바뀌어도 앞 항목은 고치지 않고 새 항목을 쓴다. 작업이면 Problem에 해결하려던 것, Solution에 한 일을 적고, 검증 수준과 커밋은 Solution 끝에 붙인다. 날짜가 기록되지 않았으면 날짜를 비워 둔다. -->

### <% tp.date.now("YYYY-MM-DD") %> · 무엇을 했나 (Context)
- 상태: 완료 / 진행 중 / 미해결 / 해결 / 정정
- **Problem**:
- **Solution**: (끝에 검증 수준 ❌⚪🟠🟢)

## 4. 남은 과제·결정 대기

### 4.1 결정 대기
<!-- 사용자 결정이 필요한 것. 결정되면 cps로 옮긴다. -->

### 4.2 남은 과제
**미해결 문제**
-

**아직 검증되지 않은 것**
-

**예정 작업**
- [ ]

### 4.3 알려진 구조 위반 (결정 대기)
<!-- 계층 규칙에 어긋나는 파일과 처리 계획 (리팩터링 / 예외 인정) -->
