# 이력 메모

배포하지 않는 기록이다. 규칙 본문에는 이력을 쓰지 않고 여기에 둔다.

- 2026-12-13: 최초 통합본(커밋 22a5565). 규칙 줄 끝의 `[cam]` `[isaac]` `[rby1]` `[wbm]` 표시는 그 규칙이 처음 나온 프로젝트였다 (camera_marker_calibration / isaac_ros2 / rby1_CS_ANALYZE / whole_body_mirroring). 원문은 그 커밋에서 볼 수 있다.
- 2026-12-14: 2차 정리. 출처 표시 삭제, 같은 규칙은 한 번만(CLAUDE.md 절대 규칙 + rules 세부), 검증 게이트 G1~G5 정의, 반복 측정 범위 명확화, 계정 허용 목록(`global/hooks/allowlist.json`), `projects/` 사본 삭제(각 프로젝트의 `.claude/harness.json`이 정본), lint에 중복·출처 표시 검사 추가.
- npc_Simulator의 옛 게이트 번호 G13~G17은 그 프로젝트 `verify` 스킬에서 G1~G5 대응으로 정리할 후보다.
- 2026-12-16: 회사 보안 때문에 지식창고를 나누기로 해서 `vault/` 키트를 더했다. 개인 볼트 `000_Guide`(vault_structure, metadata, obsidian_ai_rules, templates, project_doc_rules)와 틀 8개, `project_export.py`를 일반판으로 옮겼다 (회사 이름 없음). 반출(`export_bundle.py`)과 가져오기(`import_bundle.py`, 번호 다시 매기기·판정표·`.import_map.json`)는 새로 만들었다. hk.py에 PC별 `allowlist.local.json`을 더했다.
