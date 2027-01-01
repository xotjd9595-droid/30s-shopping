# 30초 쇼핑비교 — 번호별 상품 링크 페이지

유튜브 채널 [30초 쇼핑비교](https://www.youtube.com/@30s_shopping) 의 영상 번호(#1~)별로 비교한
상품 2종의 가격·단가·후기 수와 정리된 상품 링크를 모아 둔 정적 페이지입니다.

- 공개 주소: https://xotjd9595-droid.github.io/30s-shopping/
- 유튜브: https://www.youtube.com/@30s_shopping
- 틱톡: https://www.tiktok.com/@30s_shopping

## 구성

| 파일 | 설명 |
| --- | --- |
| `data/episodes.json` | 회차 데이터 원본. 새 회차는 `episodes` 배열에 추가합니다. `id`는 영상 번호이고 내림차순으로 자동 정렬됩니다. |
| `build.py` | `data/episodes.json` → `index.html` 빌드 스크립트. Python 3 표준 라이브러리만 사용합니다. |
| `index.html` | 빌드 결과(정적 HTML). GitHub Pages가 이 파일을 그대로 서빙합니다. |
| `favicon.svg` | 사이트 아이콘. |

## 새 회차(EP06~) 추가 방법

1. `data/episodes.json` 의 `episodes` 배열에 새 항목을 추가합니다.
   - 필드: `id`(영상 번호), `title`(비교 주제), `checked`(확인 날짜 `YYYY-MM-DD`),
     `hook`(후킹 문구), `shorts`(쇼츠 URL, 없으면 `null`),
     `items`(상품 2종: `name`, `price`, `unit`, `reviews`, `url`)
2. `python3 build.py` 실행 → `index.html` 재생성 및 자동 검증.
3. 커밋·푸시 → GitHub Pages 반영(보통 30~90초).

## 편집 규칙

- 페이지 제목·헤더·소개·버튼·메타·URL·저장소명에는 서비스명을 쓰지 않습니다(필수 대가성 고지 문구 안의 표기 제외). 로켓 이모지도 쓰지 않습니다.
- 클릭을 유도하는 표현을 쓰지 않습니다. 상품 버튼 문구는 `① {가격} 상품 보러 가기` / `② {가격} 상품 보러 가기`(상품 번호·가격으로 구분), 영상 링크는 `비교 영상 보기`로 고정합니다.
- 번호 칩(`.jump`)은 한 줄 가로 스크롤 스트립입니다(모바일에서 첫 상품 버튼이 첫 화면에 보이도록). 위에 `영상 속 #번호를 눌러 바로 이동하세요` 안내를 둡니다.
- 외부 링크는 모두 `target="_blank"` 를 가지며, 상품·영상 링크는 `rel="noopener noreferrer sponsored"`, 채널 링크(유튜브·틱톡)는 `rel="noopener noreferrer"` 를 유지합니다.
- 채널 링크(유튜브·틱톡)는 헤더와 푸터에 함께 둡니다(`site.youtubeUrl`, `site.tiktokUrl`, `site.handle`).
- 가격·단가·후기 수는 확인 시점에 검증한 값만 그대로 적습니다. 평점 숫자는 표기하지 않습니다.
- 대가성 고지 문구는 페이지 상단 배너에 공정거래위원회 표준 문구 그대로 1회 표기합니다.
- `build.py` 가 위 규칙 위반, 누락, 링크 속성, 카드 순서를 자동 검사하고 실패 시 `index.html` 을 쓰지 않습니다.
- `link.coupang.com` 단축링크는 절대 HTTP 요청·브라우저 클릭으로 열어 확인하지 않습니다(클릭 통계 오염 방지). `href` 문자열만 검사합니다.
