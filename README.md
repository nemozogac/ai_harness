# ai_harness

모든 프로젝트가 같이 쓰는 Claude Code 하네스의 단일 원본. 여기서 고치고 `tools/install.py`로 배포한다.

## 구조
| 경로 | 내용 | 배포 위치 |
|---|---|---|
| `global/CLAUDE.md` | 절대 규칙 + 행동 지침 (항상 읽힘, 6k바이트 이하) | `~/.claude/CLAUDE.md` |
| `global/rules/` | 세부 규칙. `paths:`가 있으면 해당 파일을 다룰 때만 읽힘 | `~/.claude/rules/` |
| `global/hooks/hk.py` | 공통 hook 엔진: 허용 목록에 없는 계정의 git·gh 최종 반영 차단, 치환 스크립트 확인, 반복 명령 차단, 원본 보호, 수정 뒤 검사(G1), 주석 검사 | `~/.claude/hooks/` |
| `global/hooks/allowlist.json` | 계정·앱 허용 목록 (hk.py가 읽음) | `~/.claude/hooks/` |
| `global/hooks/preflight.py` | PC 사전점검. 세션 시작 때 이 PC가 기준과 다르면 알린다 (설치는 하지 않음) | `~/.claude/hooks/` |
| `global/hooks/environment.json` | 목적별 스킬 목록, 외부 스킬의 레포 주소와 고정 커밋 | `~/.claude/hooks/` |
| `global/skills/` | 절차: session-start, verify, report-result, record, ratchet, new-project, promote. 필요할 때 읽는 규칙: architecture, ui-pyside6, ui-web | `~/.claude/skills/` |
| `global/agents/` | log-reader, test-runner, benchmark-runner | `~/.claude/agents/` |
| `global/settings.json` | 공통 권한 + hook 연결 (기존 설정과 합침) | `~/.claude/settings.json` |
| `templates/project/` | 새 프로젝트용 얇은 CLAUDE.md + harness.json | 새 프로젝트 루트 |
| `vault/` | 지식창고 키트: 새 볼트 뼈대, 새 프로젝트, 보고서 PDF, 회사 볼트 → 개인 볼트 가져오기 ([vault/README.md](vault/README.md)) | 새 볼트 폴더 (`new_vault.py`) |
| `docs/` | 이력 메모 (배포하지 않음) | |
| `tools/` | `install.py`(배포), `lint.py`(길이·중복 점검), `vault_notes.py`(지식창고 노트 만들기), `test_preflight.py`(사전점검 테스트) | |

## 두 층 원칙
- **공통**: 모든 프로젝트에 맞는 규칙과 장치. 프로젝트와 부딪히면 프로젝트 쪽을 지운다.
- **프로젝트**: 그 프로젝트에만 있는 것. 값(보호 경로, 검사, 게이트 명령 `gates`, 볼트 위치 `vault`)은 프로젝트 안의 `.claude/harness.json`(이 레포에 사본을 두지 않는다), 글은 짧은 `CLAUDE.md`, 긴 설명은 `docs/`.
- **같은 규칙은 한 번만**: 절대 규칙은 `global/CLAUDE.md`에 한 줄로, `rules/`에는 세부와 예시만 둔다. `lint.py`가 중복과 출처 표시를 잡는다.
- hook은 편집하는 파일(또는 명령의 작업 폴더)에서 위로 올라가며 가장 가까운 `.claude/harness.json`을 찾는다. 세션을 상위 폴더에서 열어도 프로젝트 설정이 적용된다.

## 레포 규칙 (hk.py가 강제, `global/hooks/allowlist.json`)
- `accounts.allow`에 있는 계정(기본 `nemozogac`)의 레포: 커밋·푸시 허용. 강제 푸시·태그 지우기는 막음.
- 그 밖의 레포와 `accounts.deny`의 계정: 파일 수정까지. `git commit/push/merge/rebase`, `gh pr|issue|release create/merge/...`는 막음.
- 이 PC에만 다른 값은 `~/.claude/hooks/allowlist.local.json`에 쓴다 (install.py가 덮어쓰지 않는다). 회사 PC는 `{"accounts": {"allow": []}}`로 개인 레포 푸시도 막는다.
- `apps.deny` / `apps.ask`: 명령으로 실행하면 막거나 물어볼 프로그램 이름. 기본은 비어 있다.
- 원격이 없는 폴더: 로컬 커밋 허용 (밖으로 나가는 것이 없음).

## 사용
명령은 윈도우 기준이다. 리눅스에서는 `python`을 `python3`로 바꿔 쓴다.
```
python tools/install.py --dry-run                  # 바뀔 것 확인
python tools/install.py --vault "G:\내 드라이브\jsm_knowledge_drive\2_Projects\000_Guide\002_ai_rules\harness"
python3 tools/install.py --vault ~/GoogleDrive/jsm_knowledge_drive/2_Projects/000_Guide/002_ai_rules/harness   # 리눅스
python tools/lint.py E:\side_project\tarot_ai      # 프로젝트 점검
```

## PC마다 같은 환경 맞추기
```
git clone https://github.com/nemozogac/ai_harness   # 새 PC에서 처음 한 번
python tools/install.py                            # 공통 하네스 배포. 업데이트도 git pull 뒤 같은 명령
python ~/.claude/hooks/preflight.py                # 다른 것, 외부 스킬 설치 명령, 목적별 스킬 목록
```
- 설치한 뒤로는 세션을 시작할 때마다 저절로 점검하고, 다를 때만 알린다.
- 외부 스킬을 더하거나 버전을 올릴 때는 `environment.json`의 `commit`과 `sha`를 같이 고친다. `sha`는 `preflight.folder_digest(스킬 폴더)` 값이다.
- 플러그인과 커넥터는 Claude 계정 설정이라 점검하지 않는다.

규칙을 공통으로 올릴 때는 `promote` 스킬, 새 프로젝트는 `new-project` 스킬을 쓴다.
