# vault — 지식창고 키트

개인 볼트(`jsm_knowledge_drive`)와 **같은 구조·속성·번호 방식**의 볼트를 다른 PC(회사 PC 등)에 새로 만들고, 거기서 보고서를 만들고, 나중에 고른 것만 개인 볼트로 가져오는 도구 모음이다.
이 레포는 **공개 레포**다. 여기에는 빈 뼈대와 도구만 두고, 회사 이름·회사 노트는 절대 넣지 않는다.

```mermaid
flowchart LR
  K["ai_harness/vault<br>뼈대 + 도구"] -->|new_vault.py| W["회사 볼트<br>(회사 PC, 회사 저장소)"]
  W -->|project_export.py| R["보고서<br>report.md · PDF · zip"]
  W -->|export_bundle.py<br>고른 것만 · 검사 통과 시| Z["묶음 zip"]
  Z -->|회사 규정에 맞는 방법으로| H["개인 PC"]
  H -->|import_bundle.py stage| T["1_Inbox 판정표"]
  T -->|내 판정 → apply| P["개인 볼트<br>번호 다시 매김"]
```

## 구성
| 경로 | 내용 |
|---|---|
| `skeleton/` | 새 볼트의 뼈대: 루트 `CLAUDE.md`, `Home`, `main_report` 4개, `000_Guide`(볼트 구조, 속성, 태그·code 목록, AI 지침, 프로젝트 구성·문서 쓰는 법·시각화, 틀 8개), 변경 기록 |
| `tools/new_vault.py` | 뼈대로 새 볼트를 만든다 (빈 폴더만, 볼트 id `.vault.json`) |
| `tools/new_project.py` | 다음 번호로 프로젝트를 만든다: `report`·`detail`·`harness` + 아카이브 `process`·`cps` |
| `tools/project_export.py` | 프로젝트를 보고서로 꺼낸다: `report.md`(report + detail), `report.pdf`, `doc/`, `img/`, zip |
| `tools/export_bundle.py` | 회사 볼트에서 고른 노트만 비밀·내부 주소·금지어를 검사해 묶는다 |
| `tools/import_bundle.py` | 묶음을 개인 볼트 번호에 맞게 바꿔 판정표를 만들고(stage), 판정한 것만 옮긴다(apply) |
| `tools/test_vault.py` | 위 흐름 전체를 임시 폴더에서 돌리는 테스트 |

명령은 윈도우 기준이다. 리눅스는 `python3`로 바꾼다. `<harness>`는 이 레포를 받은 폴더다.

## 1. 회사 PC 준비 (한 번)
1. 레포를 받는다: `git clone https://github.com/nemozogac/ai_harness` (github가 막혔으면 zip으로 받는다). 회사 PC에서는 **받기만** 한다.
2. 공통 하네스 배포: `python tools\install.py`
3. 이 PC에서는 개인 레포로 커밋·푸시를 막는다. `%USERPROFILE%\.claude\hooks\allowlist.local.json`을 만든다 (install.py가 덮어쓰지 않는다):
   ```json
   {"accounts": {"allow": []}}
   ```
4. 볼트를 만든다. 위치는 회사가 허락한 저장소(로컬 디스크, 회사 드라이브)이고 개인 구글 드라이브가 아니다. `--company`와 `--org`는 **개인 볼트의 회사 묶음 폴더·org 값과 같게** 쓴다 (가져올 때 이름으로 맞춘다).
   ```
   python <harness>\vault\tools\new_vault.py D:\work_vault --name "회사 지식창고" --org <org 값> --company <120_회사이름>
   setx VAULT_ROOT D:\work_vault
   ```
5. 옵시디언에서 `D:\work_vault`를 볼트로 연다. Dataview(홈 화면 표), Templater(틀 넣기)는 있으면 좋고 없어도 된다.
6. 코딩 프로젝트의 `.claude/harness.json`에 `"vault": {"root": "D:\\work_vault", "project": "2_Projects/...", "archive": "4_Archive/..."}`를 적으면 `record` 스킬이 이 볼트에 기록한다 (`root`가 없으면 `VAULT_ROOT`).

## 2. 매일 쓰기
- 새 프로젝트: `python <harness>\vault\tools\new_project.py %VAULT_ROOT% 2_Projects/100_Company_main/<120_회사이름> <이름>`
- 기록: 코딩 중에는 저장소 `docs/progress.md`, 정리할 때 Claude에게 "볼트 기록 정리" (`record` 스킬). 어디를 고치는지는 볼트의 `templates` 2장.
- 보고서: `python <harness>\vault\tools\project_export.py 120_001` → `내 문서\project_export\`에 PDF·zip.
  - 회사 망에서 jsdelivr가 막혀 그림·수식이 "못 그린 것"으로 나오면, 한 번 `npm install katex@0.16.11 mermaid@11`을 한 폴더에서 하고 `--assets <그 폴더>\node_modules`를 준다.
  - 밖으로 보내기 전에 `doc/`의 내부 기록(`harness`, `process`, `cps`)을 뺄지 정한다.

## 3. 개인 볼트로 가져오기
**무엇을 가져와도 되는지는 회사 보안 규정이 정한다.** 도구는 실수로 섞인 것을 잡을 뿐 허락을 대신하지 않는다. 일반 지식 카드, 내가 배운 일하는 방식, 공개해도 되는 요약처럼 회사 자산이 아닌 것만 고르는 것을 권한다.

회사 PC에서:
1. 볼트 루트에 `export_list.txt`를 쓴다 (볼트 기준 경로, 파일이나 폴더, 한 줄에 하나). `000_Guide`, `Home`, `main_report`, `CLAUDE.md`는 자동으로 빠진다.
2. 볼트 루트에 `export_rules.json`을 쓴다: `{"deny_words": ["고객사 이름", "제품 코드명", "내부 서버 이름"]}`. 이 파일은 회사 볼트에만 둔다.
3. `python <harness>\vault\tools\export_bundle.py %VAULT_ROOT% --check` → 걸린 것은 노트를 고치거나 목록에서 뺀다. 그림·PDF는 내용 검사를 못 하므로 직접 보고 `--with-binaries`를 준다.
4. 통과하면 `--check` 없이 다시 돌려 zip을 만든다. 옮기는 방법은 회사 규정에 맞게 정한다.

개인 PC에서:
1. `python vault\tools\import_bundle.py stage <zip> --vault "G:\내 드라이브\jsm_knowledge_drive"`
   - 번호를 개인 볼트에 맞게 다시 매긴다 (프로젝트·묶음은 이름이 같으면 붙이고, 없으면 다음 번호). 링크도 새 이름에 맞춘다.
   - 고친 파일은 볼트 밖 작업 폴더에, 판정표만 `1_Inbox/import_<날짜>_<id>.md`에 생긴다.
2. 판정표의 '내 판정' 칸을 채운다: 옮김 / 덮어씀 / 버림 / 보류. Claude에게 "판정표대로 옮겨"라고 해도 된다.
3. `python vault\tools\import_bundle.py apply <판정표> --vault "G:\내 드라이브\jsm_knowledge_drive"` → 옮긴 뒤 Claude가 `report`·`main_report`·`Home`과 태그 목록을 지침대로 고친다.
- 같은 회사 볼트에서 다시 가져오면 볼트 루트의 `.import_map.json`으로 알아보고 같은 자리에 '갱신'으로 제안한다. 덮어쓴 원래 파일은 작업 폴더 `replaced/`에 남는다.
- 회사에서 얻은 하네스 교훈은 레포에 바로 넣지 않는다. 노트로 가져온 뒤 개인 PC에서 `promote` 스킬로 공통 하네스에 올린다.

## 개인 볼트와 다른 점
- `000_Guide`는 개인 볼트 가이드의 일반판이다 (개인 분야 300~700, 노션 이관, 플러그인·PC 설정 노트는 없다). 속성 13개, 폴더·번호·이름 규칙, 틀은 같다.
- 개인 볼트의 `000_Guide`는 이 키트로 바꾸지 않았다. 규칙을 바꿀 때는 둘 다 고친다 (`skeleton`을 고친 뒤 개인 볼트의 같은 문서를 확인).
