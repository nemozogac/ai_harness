---
name: ui-web
description: 웹 화면(React·TypeScript·Vite)을 만들거나 고칠 때 먼저 읽는다. 색 토큰(다크·라이트), 공용 부품, 따라 하지 말 것, 새 화면 체크리스트를 담는다.
---
# UI 규칙 (웹: React·TypeScript·Vite)

웹 화면의 색·버튼·테마 규칙이다. 역할 이름과 버튼 동작 규칙(확인 창 등)은 `ui-pyside6` 스킬의 `tokens.md` 버튼 규칙과 같다. 기준 구현(템플릿)은 RBY1_utils 저장소 `rby1_dev2_platform/shared/web/`의 `theme/`(색 토큰)와 `ui/`(공용 부품)이고, 서비스 양식은 같은 저장소의 `rby1_dev2_platform/docs/MODULE_GUIDE.md`다. 새 웹 프로젝트는 이 두 폴더를 복사해서 시작한다. 템플릿을 고칠 때는 기준 구현을 먼저 고치고 다른 곳에 옮긴다.

## 색
- 색 값은 `theme/tokens.css` 한 곳에만 쓴다. 다크(`:root`)와 라이트(`:root[data-theme="light"]`) 두 블록에 같은 이름으로 둔다. 화면 CSS·코드에 hex·rgba를 직접 쓰지 않는다.
- 토큰 이름은 쓰임으로 짓는다. 배경 `bg` `panel` ~ `panel-5`, 테두리 `line-soft` ~ `line-heavy`, 글자 `text-strong` `text` `text-2` `text-3` `muted` `subtle` `faint`, 강조색 계열마다 `색` `색-solid` `색-bright` `색-line` `색-bg`.
- 투명도는 `color-mix(in srgb, var(--토큰) N%, transparent)`로 준다. `rgba`로 쓰면 라이트에서 뒤집히지 않는다.
- 라이트 글자는 바탕 대비 4.5:1 이상, 흐린 보조 글자도 3:1 이상. 새 토큰을 더하면 두 테마의 대비를 잰다.
- 차트(ECharts)·3D(three.js)처럼 CSS 변수를 못 읽는 곳은 `tokenColor("이름")`으로 값을 꺼내고, 옵션을 만드는 hook 의존성에 `useThemeName()`을 넣어 테마가 바뀌면 다시 그린다. 색 배열을 모듈 최상단 상수로 만들지 않는다.
- 토큰 값은 문자열로 파싱하지 않고 계산된 `rgb()`로 읽는다. 빌드가 `#00ff66`을 `#0f6`처럼 줄인다.

## 공용 부품 (`ui/`)

| 부품 | 역할 속성 |
|---|---|
| `Button` | `variant`: `default` `move` 이동·열기 / `primary` 다음 단계·첫 동작 / `run` 시작·계산·확인 / `apply` 되돌리기 어려운 반영 / `save` 저장 / `neutral` 이전·취소·초기화 / `danger` 정지·삭제·재시작. `scale`: `sm` `md` `lg` `xl`. 선택된 토글은 `active` 클래스 |
| `Tag`, `Message` | `status`: `idle` `running` `success` `warning` `error`. `Message`의 `warning`·`error`는 `role="alert"` |
| `Card` | 패널 하나, `title`을 주면 제목 줄 |
| `BackButton` | 상세 화면에서 목록으로 돌아가기 ("← 목록으로", 문구는 공용) |

- 목록에서 들어가는 상세 화면에는 맨 위 왼쪽에 `BackButton`을 둔다. 모든 모듈이 같은 자리·같은 문구다.
- 버튼은 `<button className=...>`을 새로 만들지 말고 `Button`을 쓴다. 버튼 색은 중요도가 아니라 "무엇을 하는가"로 고른다.
- 화면 CSS는 버튼의 크기·간격만 덮어쓴다 (`.영역 .ui-btn`, `.smallBtn`). 역할 색을 화면 클래스로 바꾸지 않는다.
- 진행 중은 `running`(파랑). 주황·노랑은 `warning`에만 쓴다.

## 따라 하지 말 것

| 하지 말 것 | 왜 | 대신 |
|---|---|---|
| `index.html`·컴포넌트 inline style에 글자색 | 화면 전체가 물려받아 한쪽 테마에서 글자가 사라진다 | 토큰과 클래스 |
| 모듈마다 홈·테마 버튼 | 블록마다 자리와 동작이 달라진다 | 플랫폼 상단 바 하나 |
| 접두사 없는 모듈 CSS 클래스 | 모든 모듈 CSS가 한 페이지에 올라와 이름이 겹친다 | 모듈 접두사 (`insp...`) |
| 버튼 문구에 이모지 | 글꼴·OS마다 폭과 모양이 다르다 | 문구만 |
| 화면에 문자열 직접 | 언어 전환 때 일부만 바뀐다 | `i18n/ko`·`i18n/en` |

## 새 웹 화면 체크리스트
- [ ] 색은 토큰으로만. 토큰 밖 색을 막는 검사 테스트가 통과한다
- [ ] 버튼은 `Button`과 역할 표에서 골랐다
- [ ] 상세 화면 맨 위 왼쪽에 `BackButton`이 있다
- [ ] 라이트·다크 두 테마에서 화면과 차트를 봤고, 글자 대비를 쟀다
- [ ] 캔버스 그림은 테마를 바꾸면 새로고침 없이 다시 그려진다
- [ ] 문구는 `i18n`에 있다
