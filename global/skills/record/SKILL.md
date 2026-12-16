---
name: record
description: 사용자가 볼트 기록 정리를 요청했을 때만 쓴다. 프로젝트의 볼트 문서(process, cps, report, detail, harness)에 이번 작업을 기록한다.
disable-model-invocation: true
---
# 볼트 기록 정리
> **AI는 볼트 문서를 스스로 갱신하지 않는다.** 사용자가 요청할 때만 이 절차대로 기록한다.
> 볼트 위치는 가장 가까운 `.claude/harness.json`의 `vault`에 있다: `root`(없으면 환경변수 `VAULT_ROOT`, 그것도 없으면 윈도우는 `G:\내 드라이브\jsm_knowledge_drive\`, 리눅스는 `~/GoogleDrive/jsm_knowledge_drive/`), `project`(report·detail·harness가 있는 폴더), `archive`(process·cps가 있는 폴더), `collect`(이 프로젝트에서 더 모을 곳). 볼트 루트의 `CLAUDE.md` 규칙을 먼저 따른다 (아카이브는 추가만, 속성은 정해진 것만).
> 작업 중 상태는 저장소의 `docs/progress.md`에 갱신한다. 세션이 끊겨도 이 파일로 이어서 작업하고, 볼트 정리 때 근거로 쓴다.

## 절차
1. **수집**: 마지막 볼트 기록 이후의 작업을 모은다 (`docs/progress.md`, 대화의 결과 보고, `git log`의 커밋·태그, 결과 파일, `vault.collect`).
2. **process — 진행 기록**: 작업과 문제를 시간순으로 한 항목씩 추가한다 (`### 날짜 · 무엇을 했나` 아래 상태·Problem·Solution). 검증 수준과 커밋·태그는 Solution 끝에 붙인다. 상태가 바뀌면(미해결 → 해결) 옛 항목을 고치지 않고 새 항목을 추가한다.
3. **process — 현황**: 현재 단계, 재개 지점, 일정, 남은 과제·결정 대기를 갱신한다.
4. **해당하면 갱신**: 아래 표.
5. **보고**: 볼트에서 무엇을 바꿨는지 요약한다.

| 발생한 일 | 갱신할 문서 |
|---|---|
| 설계 결정(문제와 해결) | cps: 결정 기록 끝에 C번호 추가 |
| 문제 정의·목표 성능·구성 스펙·해결 방안 | report 1장 |
| 환경·라이브러리·아키텍처·알고리즘·명칭 | report 2장 |
| 범위·요구사항·기능 구성·모델(수식)·검증 결과 | detail |
| 명령·권한·검증 명령·새 규칙·새 트랩 | harness (저장소 `CLAUDE.md`·`.claude/harness.json`도 함께) |
| 여러 프로젝트에 통하는 새 교훈 | 공통 하네스. 추천만 하고 반영은 사용자가 정한다 (`promote` 스킬) |
