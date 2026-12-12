# ai_harness

모든 프로젝트가 같이 쓰는 Claude Code 하네스의 단일 원본. 여기서 고치고 `tools/install.py`로 배포한다.

## 구조
| 경로 | 내용 | 배포 위치 |
|---|---|---|
| `global/CLAUDE.md` | 절대 규칙 + 행동 지침 (항상 읽힘, 6k바이트 이하) | `~/.claude/CLAUDE.md` |
| `global/rules/` | 세부 규칙. `paths:`가 있으면 해당 파일을 다룰 때만 읽힘 | `~/.claude/rules/` |
| `global/hooks/hk.py` | 공통 hook 엔진: git·gh 최종 반영 차단, 치환 스크립트 확인, 반복 명령 차단, 원본 보호, 수정 뒤 검사(G1), 주석 검사 | `~/.claude/hooks/` |
| `global/skills/` | session-start, ratchet, report-result, new-project, promote | `~/.claude/skills/` |
| `global/agents/` | log-reader (긴 로그 요약) | `~/.claude/agents/` |
| `global/settings.json` | 공통 권한 + hook 연결 (기존 설정과 합침) | `~/.claude/settings.json` |
| `projects/<이름>/harness.json` | 프로젝트별 값: 보호 경로, 검사 명령, 확장자 | 각 프로젝트 `.claude/harness.json` |
| `templates/project/` | 새 프로젝트용 얇은 CLAUDE.md + harness.json | 새 프로젝트 루트 |
| `tools/` | `install.py`(배포), `lint.py`(길이·중복 점검) | |

## 두 층 원칙
- **공통**: 모든 프로젝트에 맞는 규칙과 장치. 프로젝트와 부딪히면 프로젝트 쪽을 지운다.
- **프로젝트**: 그 프로젝트에만 있는 것. 값은 `harness.json`, 글은 짧은 `CLAUDE.md`, 긴 설명은 `docs/`.
- hook은 편집하는 파일(또는 명령의 작업 폴더)에서 위로 올라가며 가장 가까운 `.claude/harness.json`을 찾는다. 세션을 상위 폴더에서 열어도 프로젝트 설정이 적용된다.

## 레포 규칙 (hk.py가 강제)
- `nemozogac` 레포: 커밋·푸시 허용. 강제 푸시·태그 지우기는 막음.
- 그 밖의 레포: 파일 수정까지. `git commit/push/merge/rebase`, `gh pr|issue|release create/merge/...`는 막음.
- 원격이 없는 폴더: 로컬 커밋 허용 (밖으로 나가는 것이 없음).

## 사용
```
python tools/install.py --dry-run                  # 바뀔 것 확인
python tools/install.py --vault "G:\내 드라이브\jsm_knowledge_drive\000_Guide\002_ai_rules"
python tools/lint.py E:\side_project\tarot_ai      # 프로젝트 점검
```
규칙을 공통으로 올릴 때는 `promote` 스킬, 새 프로젝트는 `new-project` 스킬을 쓴다.
