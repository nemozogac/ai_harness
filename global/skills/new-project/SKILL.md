---
name: new-project
description: 새 프로젝트에 하네스를 붙일 때 쓴다. 공통 하네스는 전역에 이미 있으니, 프로젝트 고유 부분(CLAUDE.md, harness.json)만 템플릿으로 만든다.
---
# 새 프로젝트에 하네스 붙이기
공통 규칙·hook·스킬은 `~/.claude`에 있어서 모든 프로젝트에 이미 적용된다. **공통 내용을 프로젝트로 복사하지 않는다.**
1. ai_harness 레포의 `templates/project/`의 `CLAUDE.md`는 프로젝트 루트에, `harness.json`은 `.claude/harness.json`으로 복사한다.
2. `CLAUDE.md`에는 이 프로젝트에만 해당하는 것만 쓴다: 한 줄 소개, 고유 절대 규칙, 실행·검사 명령, 구조 문서 링크, 🔴 트랩. 길어지는 설명은 `docs/`로 빼고 링크만 둔다. 목표 4k자 이하.
3. `.claude/harness.json`을 채운다: 보호 경로(`protect`), 수정 뒤 검사(`checks`), 소스 확장자(`source_ext`)는 공통 hook이, 게이트별 명령(`gates`)은 `verify` 스킬과 `test-runner`가, 볼트 위치(`vault`)는 `record` 스킬이 읽는다.
4. 프로젝트 고유 hook이 꼭 필요하면 `.claude/hooks/`에 두고 `harness.json`의 `extra_hooks`에 적는다. 공통 hook과 같은 일을 하는 hook은 만들지 않는다. 공통 스킬·에이전트(verify, record, test-runner 등)를 프로젝트에 복사하지 않는다.
5. `python tools/lint.py <프로젝트 경로>`가 통과하는지 본다. harness.json은 프로젝트 안에만 두고 ai_harness 레포에 사본을 두지 않는다.
- 규칙은 **검증 가능하게** 쓴다. "잘 짜라" 대신 "두 모듈 이상에서 쓰는 상수는 config에만 정의한다"처럼 테스트나 grep으로 확인할 수 있게 쓴다.
