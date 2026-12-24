# 쿠팡 파트너스 릴스 자동 발행

한국시간 11시·19시 무렵, 하루 2번 10초 릴스를 만들어 올립니다. 카드뉴스 코드와는 따로 움직입니다.

```
쿠팡 API로 새 상품 고르기 → Claude가 자막·본문 작성(금지어 검사) → 30초 영상 → 링크 페이지 갱신 → 인스타 게시
```

`reels/ready/`의 미리 만든 3편을 먼저 올리고, 그다음부터 새로 만듭니다.

## 설정 (Settings → Secrets and variables → Actions)

| 종류 | 이름 | 값 |
|---|---|---|
| Secret | `COUPANG_ACCESS_KEY` | 쿠팡 파트너스 → 파트너스 API의 Access Key |
| Secret | `COUPANG_SECRET_KEY` | 같은 화면의 Secret Key |
| Secret | `CLOUDFLARE_API_TOKEN` | Cloudflare API 토큰 (권한: Account → Cloudflare Pages → Edit) |
| Secret | `CLOUDFLARE_ACCOUNT_ID` | Cloudflare 계정 ID |
| Variable (선택) | `PAGES_PROJECT`, `LINK_PAGE_URL` | 링크 페이지 이름과 주소. 기본은 `4hoursbrief`, `https://4hoursbrief.pages.dev/` |
| Variable | `REELS_ENABLED` | `true`면 예약 게시를 함. 다른 값이거나 없으면 멈춤 |

`CLAUDE_CODE_OAUTH_TOKEN`, `IG_ACCESS_TOKEN`, `IG_USER_ID`는 카드뉴스와 같은 것을 씁니다. 키는 파일에 적지 마세요.

## 멈추기
Variable `REELS_ENABLED`를 `false`로 바꾸면 릴스만 멈춥니다. 카드뉴스는 계속 올라갑니다.

## 게시하지 않는 경우
- 본문 첫 줄에 `[광고]` 문구가 없거나, 링크가 파트너스 링크 형식이 아닐 때
- 링크 페이지에 새 상품이 보이지 않을 때
- 식품·영양제·의료기기 등 제외 단어가 상품 이름에 있을 때(`run.py`의 `BLOCK`)
- 직전 릴스가 올라간 지 2시간이 안 되었을 때

## 시험 실행
Actions → 쿠팡 릴스 자동 발행 → Run workflow. `mode`를 고릅니다: `test`는 게시하지 않고 결과만 Artifacts에 남기고, `page`는 링크 페이지만 올리고, `publish`는 실제로 게시합니다.

## 파일
`themes.py` 주제 18개(검색어·그림·기본 자막), `engine.html` 애니메이션, `sound.py` 배경음, `run.py` 실행, `state/reels.json` 게시 기록

## 6컷 이야기 릴스 (2026-12 추가)

- 그림이 준비된 종류(`reels/stories/<종류>/1~6.jpg`)를 먼저 올리고, 최근 두 편과 같은 카테고리는 뒤로 미룹니다.
- 종류·장면·자막은 `reels/stories.py`, 화면 틀은 `reels/story.html`.
- 그림은 제미나이(웹툰풍)로 만든 것이고, 영상 오른쪽 아래와 본문에 AI로 만든 그림이라고 밝힙니다.
- 그림이 없는 기존 18종류는 그대로 예전 방식으로 만들어집니다.
- 새 종류를 넣으려면 `stories.py`에 한 줄을 추가하고 그림 6장을 `reels/stories/<종류>/`에 넣으면 됩니다.

### 10초 구성 (2026-12-23 변경)

조회 7회, 평균 조회 4초인 릴스를 보고 바꿨습니다(21초 영상은 상품이 9.6초에야 나왔음).
영상은 `stories.py`의 `SHORT`에 정한 4컷(상품 보임 → 쓰는 모습 → 쓰기 전 → 결과)만 씁니다. 6컷 자막은 게시 본문에 씁니다.

### 광고 릴스 참고 반영 (2026-12-23)
- 첫 0.9초는 상품을 크게 보여준 뒤 전체 장면으로 바뀝니다. 위치와 확대 배율은 `stories.py` 의 `FOCUS`.
- 안내 띠('링크' 댓글)는 인스타 아래쪽 글에 가리지 않게 상품 이름 바로 밑에 둡니다.
- 만화풍 그림 테마는 영상에 '광고 · AI로 만든 연출 그림' 표시가 계속 나오고 '가상인물' 문구는 넣지 않습니다.
- 실제 사람처럼 보이는 AI 인물 테마는 `stories.py` 의 `VIRTUAL` 에 적습니다. 영상 오른쪽 맨 위에 '광고 · AI 가상인물', 게시글 첫머리에 가상인물 안내가 자동으로 붙습니다. 지금은 `frother`(거품기) 하나를 시험 중입니다(2026-12-23).
- 6컷 이야기 방식 영상에는 쿠팡 API 의 상품 사진을 쓰지 않습니다.

### 코드로 그린 릴스 (2026-12-24 추가)

- `drawn.py` 의 `STYLES` 에 적은 테마는 B(3D) → C(손그림) → E(8비트) 순서로 번갈아 만듭니다. 지금은 `frother`(거품기)만 있고, 화면은 `frother_b.html`, `frother_c.html`, `frother_e.html` 입니다.
- 마지막 장면에 쿠팡 검색 API 가 준 상품 대표사진 1장을 넣습니다. 사진 이용 범위는 쿠팡 파트너스 확인이 필요합니다. 빼려면 `drawn.py` 의 `PHOTO_ON = False`.
- 사진을 못 받으면 사진 없이 만들고, 그림 방식 자체가 실패하면 기존 6컷 방식으로 만듭니다.
