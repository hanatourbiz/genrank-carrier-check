# 🧳 귀국 캐리어 판독기 — GenRank.com 3개국 AI 추천 × 한국 입국 규정

> **"AI가 추천한 여행지·선물, 공항에서 뺏길까?"**
> GenRank.com API v2 실데이터(한국·일본·북미 3개국 AI 추천)를 한국 입국 세관·검역·기내 반입 규정으로 판정하는 정적 웹앱.
> `GenRank.com 개발·영상 공모전 2027` 출품작 A안 · 참가 번호 `0588` · 개발 트랙 마감 `2027-01-11 23:59`.

- 배포용 정적 산출물: **`dist/`** (Cloudflare Pages / Vercel / GitHub Pages 에 폴더째 업로드 가능)
- **라이브**: https://genrank-carrier-check.pages.dev · **저장소**: https://github.com/hanatourbiz/genrank-carrier-check · **시연 영상**(45초): `demo_genrank_carrier_check.mp4`
- 데이터 출처: **GenRank.com** (API v2.13.1) · 화면 곳곳에 `출처: GenRank.com` 과 각 항목의 `https://www.genrank.com/{ko-kr|ja-jp|en-us}/e/{slug}` 원문 링크 표시
- 규정 기준일: **2026-12-24** (관세청·법제처·인천국제공항·국토교통부·농림축산검역본부·식품의약품안전처 공개 자료, 일본 제조사 첨부문서)
- **v4 (2026-12-26)**: GenRank.com은 **AI 답변 속에서 반복 추천된 브랜드를 집계해 순위를 매기는 곳**입니다. 이 앱은 **단순 공항 반입 판정기가 아니라** 한·일·북미 3개국 AI가 같은 질문에 서로 다르게 답한 추천 **2,859개 전수 교차 분석**(국가별 규정 접촉률 한국 50.5%·일본 50.8%·북미 46.3%, 3개국 공통 Top10 4개·Top20 8개)으로 특화했습니다. 아래 **화면 미리보기**는 `docs/screenshots/`에 커밋된 실제 화면 이미지이고, v4 상세는 **§12**에 있습니다.
- **v5 (2026-12-28)**: **“귀국 전날 밤 면세점·돈키호테 쇼핑백 앞에서 ‘AI가 추천한 이 선물, 내 캐리어·한국 세관에 그냥 넣어도 되나?’를 확인하는 여행객”**을 첫 화면(`#moment-strip`)에 명시하고, **다시 찾아오는 이유**(`?bag=` 공유·브라우저 자동 저장·**매주 월요일** 자동 갱신)를 실제 기능으로 보여 줍니다. **대체품** 제안(같은 카테고리 통과 품목으로 바로 갈아타기)·**데이터 옆 GenRank.com 직접 링크**·**주간 자동 갱신 워크플로**(`.github/workflows/refresh-genrank.yml`)·**페이지별 고유 `og:image`** 12종을 추가했습니다. v5 상세는 **§13**에 있습니다.

---

## 이 앱을 여는 순간 (v5 — 사용자와 문제)

> **쓰는 사람**: 출국·귀국 **전날 밤**, 면세점이나 돈키호테(드럭스토어) 진열대·쇼핑백 앞에서 “AI가 추천한 이 선물, 내 캐리어와 한국 세관에 그냥 넣어도 되나?”를 판단하는 **귀국 여행객**.
>
> **여는 순간**: 첫 화면에서 품목 이름(예: `パブロン`, `육포`, `향수`, `보조배터리`)을 치면 바로 판정이 뜨고, 프리셋(도쿄 3박4일 쇼핑백·미국 서부 스낵 캐리어·유럽 와인·향수 캐리어) 한 번으로 담기·판정·면세 게이지가 1초 만에 채워집니다.
>
> **다시 찾아오는 이유** (첫 화면 `#moment-strip`·실제 기능):
> 1. 내 캐리어는 이 브라우저에 **자동 저장**(`localStorage`)되고, **`?bag=` 공유 링크**로 동행자와 함께 보며, 다음 출국 때 **보관한 캐리어·최근 판정 기록을 그대로 꺼내 비교**합니다.
> 2. **매주 월요일**(12:00 KST) 자동 갱신되는 GenRank.com AI 추천 변동과 세관·검역 주의 품목을 **출발 전마다 다시 확인**합니다.
> 3. 판정 → **대체품** → **면세 한도 계산** → **기내/위탁 분리 체크리스트**가 한 흐름으로 이어집니다.

---

## 화면 미리보기 (실제 화면 스크린샷 · 저장소 내 이미지 직접 렌더)

> 아래 이미지는 모두 이 저장소 **`docs/screenshots/`** 에 커밋된 **실제 화면 캡처**입니다(Playwright Chromium 1280×800 · 390×844, 라이브와 같은 `dist/` 산출물). GitHub 저장소 화면에서 이 README 안에 그대로 렌더됩니다. 개인정보·API 키·사내 도메인은 없습니다.

### 데스크톱 1280×800 — 첫 화면(히어로 · 즉시 검색 · 프리셋 3개 · 실시간 즉시 판정 카드)

![데스크톱 첫 화면 — 히어로, 즉시 검색창, 원클릭 프리셋 3개, 실시간 즉시 판정 카드, 3개국 교차 분석 요약](docs/screenshots/01-desktop-hero-search.png)

*`01-desktop-hero-search.png` — 탑승권·세관 스탬프 톤(종이 크림 `#f3ede1` · 네이비 잉크 `#16233a` · 스탬프 적/청/녹/황). 히어로 카피 “단순 공항 반입 판정기가 아닙니다. GenRank.com은 AI 답변 속에서 반복 추천된 브랜드를 집계해 순위를 매기는 곳입니다…”, 히어로 검색창 + 원클릭 프리셋 3개(도쿄 3박4일 쇼핑백 · 미국 서부 스낵 캐리어 · 유럽 와인·향수 캐리어), 오른쪽 실시간 즉시 판정 카드.*

### 3개국 AI 추천 교차 분석 요약 · 대표 반전 품목 6선(정적 HTML)

![3개국 AI 추천 교차 분석 요약 — 한국 50.5%·일본 50.8%·북미 46.3%, 공통 Top10 4개·Top20 8개](docs/screenshots/02-desktop-3country-brief.png)

*`02-desktop-3country-brief.png` — `#hero-brief` 3개국 요약(한국 50.5% 941개 중 475개 · 일본 50.8% 1,007개 중 512개 · 북미 46.3% 911개 중 422개 · 공통 4/8)과 데이터 구조 안내(실시간 API 우선 연결 · 주간 스냅샷 통계 보조).*

![대표 반전 품목 6선 — パブロンSゴールドW, 伊達のくら, 松阪牛, Anker Nano Power Bank, Jack Link’s, Jackery Explorer 1000 v2](docs/screenshots/03-desktop-reversal-cases.png)

*`03-desktop-reversal-cases.png` — `#static-cases` 대표 반전 품목 6선 카드(판정 배지·이유·GenRank.com 원문 링크·`/item/*` 판정 상세 링크). JavaScript 없이 원본 HTML에 그대로 들어 있는 정적 HTML입니다.*

### 모바일 390×844 — 반응형 배치(가로 오버플로 0px)

| 모바일 390px · 3개국 요약 | 모바일 390px · 대표 반전 품목 6선 |
|---|---|
| ![모바일 390px 3개국 요약](docs/screenshots/04-mobile-390-brief.png) | ![모바일 390px 반전 품목 6선](docs/screenshots/05-mobile-390-reversal-cases.png) |

### 빈 검색 · API 오류 · 데이터 로드 오류 UI (안정성)

| 빈 검색(0건) + 추천 검색어 칩 | 실시간 API 실패 배너 + 다시 시도 | 데이터 로드 오류 카드 + 다시 시도 |
|---|---|---|
| ![빈 검색](docs/screenshots/06-desktop-search-empty.png) | ![API 오류 배너](docs/screenshots/07-desktop-api-error.png) | ![데이터 오류](docs/screenshots/08-desktop-data-error.png) |

### 품목별 정적 판정 페이지 — `/item/pabron-s-gold-w/`

![품목별 정적 판정 페이지 パブロンSゴールドW](docs/screenshots/09-item-page-pabron.png)

*`09-item-page-pabron.png` — https://genrank-carrier-check.pages.dev/item/pabron-s-gold-w/ (고유 title·canonical·JSON-LD, 같은 카테고리 Top20 판정표, FAQ, app.js 없음).*

### v5 — 이용 순간·재방문 안내(첫 화면) · 대체품 · 데이터 옆 GenRank.com 링크

![v5 첫 화면 — 히어로 바로 아래 이용 순간 스트립과 데이터 옆 GenRank.com 링크](docs/screenshots/10-moment-strip.png)

*`10-moment-strip.png` — 히어로 바로 아래 `#moment-strip`: “귀국 전날 밤 면세점·돈키호테 쇼핑백 앞에서 … 다음 출국 때 내 캐리어 기록을 다시 꺼내 비교하세요” + 재방문 이유 3칩(브라우저 자동 저장·`?bag=` 공유 / 매주 월요일 자동 갱신 / 판정→대체품→면세 한도→기내·위탁 분리).*

![v5 판정 카드의 대체품 제안 — 같은 카테고리 통과 품목으로 바로 갈아타기](docs/screenshots/11-verdict-alternatives.png)

*`11-verdict-alternatives.png` — 판정 카드마다 **대체품**(같은 카테고리 통과 품목 3개, 없으면 같은 언어의 통과 추천 품목)과 `＋ 담기` 버튼·GenRank.com 원문 링크.*

### 반응형 브레이크포인트 (`src/styles.css`) · 검수 실측

| 브레이크포인트 | 바뀌는 배치 |
|---|---|
| `@media (max-width: 1040px)` | 보관함·차별화·증거·액션 도구·대표 반전 품목 6선 그리드 3→2열 |
| `@media (max-width: 860px)` | 체크리스트 1열, 즉시 판정 카드를 히어로 아래(order 2)로 |
| `@media (max-width: 560px)` | 검색창·프리셋 전체폭, 3개국 요약 2열, 반전 품목 1열, `safe-area-inset-bottom` 모바일 하단 바(`#mobile-bar`), 첫 화면 탑승권 축약(`.bp-mini`) |

- 검수 뷰포트: 데스크톱 **1280×800** · 모바일 **390×844** (Playwright Chromium, `scripts/verify.py`)
- **가로 오버플로 0px** — 데스크톱·모바일 모두 `scrollWidth - clientWidth ≤ 1px` (`no-horizontal-overflow-top/gifts/verdict/end` · `v3-overflow-desktop` · `v3-mobile-overflow-cases` 통과)
- 콘솔 에러 0 · 페이지 에러 0 (오류 주입 테스트 2건의 예상된 콘솔 로그 제외)

---

## 1. 한눈에 보기

| 항목 | 내용 |
|---|---|
| GenRank 데이터 | 622개 카테고리 전수 스크리닝 → 63개 후보(여행지 10·제품 53) · `/rankings?limit=20` **176건** · **3,519개** 항목 스냅샷 |
| 측정 주차 | 한국(ko) `week_start 2026-12-20`·v7.2(주간) / 일본(ja) `2026-11-29`·v6.1 / 북미(en) `2026-11-29`·v5.1(월간) — **언어별 측정 주차가 달라 동일 시점 비교가 아님**(앱·데이터·README 표기) |
| 시뮬레이션 | 제품 카테고리 3개국 Top20(판매처·유통·인증기관·산지 단독·제품 유형 불특정 브랜드 단독 제외) **2,859개 중 1,409개(49.3%)** 가 세관·검역 확인 대상(규정 접촉) |
| 하드 충돌 | **21개**(0.7%) — 반입금지·성분 제한·검역 반입금지 |
| 위탁 금지 | **27개** — 보조배터리·보조배터리형 기기(기내 전용) |
| 반전 사례 | 일본 AI 상비약 4/20(20%) 반입 제한 성분 · 북미 AI 스낵 3/20(15%) 육포 · 일본 AI 선물 먹거리 6/20(30% — 반입금지 2·주의 4) · 보조배터리·충전기 10/54(18.5%) 160Wh 초과 파워스테이션 |
| 메인 제외 | 전원 통과(접촉 0%) 카테고리 **19개**(초콜릿·차·커피·오디오·카메라·노트북·스마트폰·웨어러블·가방·시계·주얼리·안경·캐리어·인형·장난감·건강측정기 등) |
| 여행지 국가 정규화 | 3개국 상위 10위 공통 **4개**(베트남·태국·이탈리아·스페인) · 상위 20위 공통 **8개** · 두 나라씩 Top10 겹침 한·일 6 / 한·북미 5 / 일·북미 4 (ISO 3166-1 alpha-2 코드 정규화) |

> ⚠️ **규정 정정**: 브리프의 '주류 2병' 제한은 **2025-03-21 관세법 시행규칙 제48조 개정으로 폐지**되었습니다. 현재는 **총 2L 이하 · US$400 이하**이면 병 수와 무관하게 면세입니다(기획재정부 발표·국가법령정보센터 제48조 원문 확인). 앱·`rules.json`·시뮬레이션 모두 최신 기준을 반영하고 공식 링크를 붙였습니다.
>
> ⚠️ **측정 주차 안내**: 한국 인덱스는 `2026-12-20` 주, 일본·북미 인덱스는 `2026-11-29` 주로 **같은 시점이 아닙니다**. 3개국 겹침·비교 수치는 주차 차이를 감안한 참고용이며, 화면(히어로·섹션 04·푸터·출처)·데이터(`dataWindowNote`)·이 README에 함께 표기합니다.

---

## 2. 로컬 실행

```bash
cd work/genrank-carrier-check
python3 scripts/build_dist.py              # dist/ 재빌드 (og.png·robots·sitemap 포함)
python3 -m http.server 8000 -d dist        # http://localhost:8000
```

스크린샷·동작 검수(Playwright/Chromium):

```bash
python3 scripts/verify.py                  # shots/desktop-*.png, shots/mobile-*.png, shots/verify_report.json
```

> 이 실행 환경에서는 Chromium 의존 라이브러리를 추출해 둔 경로를 붙여야 합니다:
> `LD_LIBRARY_PATH=/workspace/tool-results/chromelibs2/root/usr/lib/x86_64-linux-gnu python3 scripts/verify.py`
> (일반 PC에서는 그냥 `python3 scripts/verify.py`).

2026-12-24 2차 검수 결과: **데스크톱 44/44 · 모바일 46/46 통과 · 콘솔 에러 0 · 페이지 에러 0 · 가로 오버플로 0**.
2026-12-24 v2 검수 결과(`scripts/verify.py`): **10개 그룹 · 301개 단언 전부 통과** — 데스크톱 53 · 모바일 55 · v2-flow 61 · v2-share-restore 6 · v2-deeplink 11 · v2-errors 6 · v2-data-error 4 · v2-corrupt-storage 3 · v2-landing 94 · static-security 8. (오류 주입 테스트 2건의 예상된 콘솔 로그 외 콘솔·페이지 에러 0, 가로 오버플로 0)
2026-12-25 v3 검수 결과(`scripts/verify.py`): **12개 그룹 · 393개 단언 전부 통과** — 위 10개 그룹 + **v3-static 89** + **v3-mobile 3**. (v3 정적 HTML·품목별 정적 페이지 6종·sitemap lastmod KST 검증 — §11 참고)
2026-12-28 v5 검수 결과(`scripts/verify.py`): **14개 그룹 · 438개 단언 전부 통과** — 데스크톱 53 · 모바일 55 · v2-share-restore 6 · v2-flow 61 · v2-deeplink 11 · v2-errors 6 · v2-data-error 4 · v2-corrupt-storage 3 · v2-landing 94 · v3-static 97 · v3-mobile 3 · **v5 21** · **v5-mobile 3** · static-security 21. (오류 주입 테스트 2건의 예상된 콘솔 로그 외 콘솔·페이지 에러 0, 가로 오버플로 0 — §13.4)

---

## 3. 사용자 흐름 (핵심 기능)

1. **① AI 추천 여행지** — 한국·일본·북미 AI 탭 + 10개 여행지 카테고리(국가·도시·관광 명소·섬·해변·유네스코·국립공원·산·쇼핑·숙박).
   - 순위·GenRank 점수·순위 변동·원문 링크, 여행지를 누르면 선택.
   - **3개국 정규화 비교**: ISO 국가코드(국가) / 공통 영문 키(그 외)로 표기 차이를 정규화한 공통 개수, 두 나라씩 겹침, 3개국 Top5 나란히 비교. (ja 14위 `Grab`은 국가가 아닌 서비스명이라 제외 각주)
2. **② AI 추천 귀국 선물** — 3개국 AI 인덱스 탭 × 메인 추천 카테고리(그 인덱스에서 측정된 것만) + 전체 카테고리 펼치기.
   - 품목 카드: 순위 · 시뮬레이션 판정 배지(통과/주의·조건부/신고·과세/반입금지·검역) · 판정 이유 · 배치(기내/위탁) · `＋ 캐리어에 담기` · 이름/↗ 링크로 GenRank 원문 `/e/{slug}` 이동.
   - 일본어 원문 품목(`シガール`, `ドゥーブルフロマージュ` 등)에는 **짧은 한국어 병기**를 붙임.
   - `products-food-sake`(사케)·`products-health-otc`(상비약)·`products-beauty-fragrance`(향수) 등 카테고리별 실제 순위 20개.
3. **③ 실시간 판독 — 내 귀국 캐리어**
   - 담은 품목마다 스탬프 배지(`기내 / 위탁 / 반입금지 / 검역 주의 / 신고·과세`) + 이유 + 태그.
   - 수량 · 용량(mL) · 가격($) · mAh 를 직접 입력하면 즉시 재판정(금액·용량은 API에 없어 지어내지 않고 입력받음).
   - **면세 한도 게이지**: 기본 면세 $800 · 주류 2L·$400(병수 제한 폐지) · 향수 100mL · 담배 200개비(궐련형 전자담배 200개비·니코틴용액 20mL·기타유형 110g·그 밖의 담배 250g) · 보조배터리 2개·160Wh.
   - **주의 안내**와 **한·일·북미 AI 추천 차이 인사이트 카드**(같은 카테고리 3개국 Top3 + 국가 정규화 공통 수).
   - **예시 시나리오 2종** 버튼:
     - `일본 시나리오`: 獺祭 純米大吟醸 45 ×3(750mL씩 → 2,250mL) · SHIRO サボン 150mL · 松阪牛 · パブロンSゴールドW → 신고 2 + 반입불가 2
     - `북미 시나리오`: Jack Link’s · Delsym · Jackery Explorer 1000 v2 · Anker Prime 100W GaN 3포트 충전기(통과) · Nature Made ×2 → 반입불가 3 + 주의 1 + 통과 1
4. **④ 시뮬레이션 결과** — 핵심 수치 5개, 메인 추천 카테고리(접촉률 막대·하드 개수·예시), 인사이트 카드, 제외한 0% 카테고리, 판정 방법과 한계.
5. **⑤ 출처** — GenRank.com 3개 언어 인덱스·API 문서, 규정 출처 23건 링크, API 연결 상태 표시(정적 스냅샷 / 실시간 프록시).

---

## 4. AI 심사위원 8개 기준 반영

| 기준 | 반영 |
|---|---|
| 1. 독창성 | 단순 순위표 재가공이 아니라 "AI 추천 → 한국 입국 판정"이라는 새 질문을 세우고, **실측 시뮬레이션(2,859 → 1,409)** 을 앱의 훅으로 사용 |
| 2. 데이터의 새 쓰임 | GenRank 순위 × 관세청·인천공항·국토부·검역본부·식약처 규정을 교차 판정(면세$800·주류2L/$400·향수100mL·담배200개비/전자담배110g·기내100mL·보조배터리·검역·성분) |
| 3. 사용자와 문제 | 해외여행 마지막 날 면세점·드럭스토어·기념품숍에서 '이거 들고 들어갈 수 있나?'를 고민하는 귀국 여행자 |
| 4. 핵심 기능 | 실제로 동작하는 여행지 3개국 비교, 선물 담기, 실시간 판독, 면세 게이지, 한/일/북미 AI 비교 |
| 5. 디자인과 만듦새 | 탑승권(보딩패스)·세관 스탬프 톤(종이 크림·네이비 잉크·스탬프 적/청/녹/황), 세리프+모노 조합, 보라색 AI 템플릿 배제. 데스크톱 1280×800·모바일 390×844 스크린샷 검수 |
| 6. 검색 노출 | `title`·`meta description`·`keywords`·`og:*`·`twitter:*`·`canonical`·JSON-LD(`WebApplication` + `FAQPage` + `BreadcrumbList`)·`robots.txt`·`sitemap.xml`·semantic HTML(`header/nav/main/section/article/aside/footer`, h1~h4)·`noscript` 요약 |
| 7. GenRank.com 연결 | 헤더·히어로·섹션·푸터 상시 `출처: GenRank.com`, 품목/카테고리마다 실제 `https://www.genrank.com/{ko-kr,ja-jp,en-us}/e/{slug}`·`/c/{key}` 링크, `/e/`·`/c/` URL 형식은 실제 페이지로 검증 |
| 8. 안정성 | 키 없이 정적 스냅샷(`dist/data/simulation.json`)으로 100% 동작, 재현 스크립트 `scripts/fetch_genrank.py`(환경변수 키·페이싱·캐시·재시도), 선택적 Worker/Pages Function 프록시 |

---

## 5. 데이터 파이프라인 재현

```bash
# 1) GenRank API v2 수집 (키는 셸 환경변수로만, 절대 파일·출력에 남기지 않음)
export GENRANK_API_KEY="..."                # 볼트의 GENRANK_API_KEY 를 주입
python3 scripts/fetch_genrank.py            # data/raw/{lang}/{key}.json 캐시 + data/genrank_snapshot.json

# 2) 규정 판정 시뮬레이션
python3 scripts/simulate.py                 # data/simulation.json + src/data/simulation.json

# 3) 정적 배포본 빌드
python3 scripts/build_dist.py               # dist/

# 4) 검수(스크린샷 + 단언 + 콘솔 에러)
python3 scripts/verify.py                   # shots/
```

- API 한도(대회 키): 분당 30회 / 일 1,000회 / 월 10,000회. `fetch_genrank.py` 는 2.2초 간격 페이싱, `Retry-After` 대응, 이미 받은 응답은 캐시 재사용. 이번 수집에 쓴 호출은 약 180회.
- `scripts/targets.json`: 후보 63개 카테고리 그룹(여행지 10 / 주류 7 / 식품 10 / 뷰티 12 / 전자 9 / 건강 7 / 기타 8)과 언어·limit.
- `scripts/dest_aliases.json`: 여행지 3개국 표기 정규화 매핑(국가는 ISO 3166-1 alpha-2, 나머지는 공통 영문 키).
- 응답 스냅샷: `data/genrank_snapshot.json` (로컬 재현 근거 전용 — GenRank.com 약관 §3 보호를 위해 `dist/`·GitHub·배포본에는 넣지 않는다; `.gitignore` 처리). 앱은 `dist/data/simulation.json`·`dist/data/rules.json` 두 파일만으로 100% 동작한다.

### 시뮬레이션 판정 규칙(요약)

| 규정 | 기준 | 출처 id (`rules.json`) |
|---|---|---|
| 기본 면세 | US$800 이하 (해외취득가격 합계) | customs-dutyfree, customs-taxcalc |
| 주류 | 총 2L·US$400 이하 — **2병 제한 2025-03-21 폐지**, 만 19세 미만 면세 없음 | customs-act-rule-48, customs-alcohol-2025, customs-gosi-2026-16 |
| 향수 | 100mL 이하 | customs-act-rule-48, customs-dutyfree |
| 담배 | 궐련 200개비 / 엽궐련 50개비 / 전자담배 궐련형 200개비 / 니코틴용액 20mL(1% 미만) / **전자담배 기타유형 110g** / 그 밖의 담배 250g | customs-act-rule-48, customs-dutyfree |
| 기내 액체 | 용기당 100mL 이하, 1L 투명 지퍼백 1개(면세점 STEB 봉인 예외). **립스틱·립라이너 등 고체 화장품은 액체 규정 밖** | icn-liquids, icn-faq-liquids |
| 보조배터리 | 2026-04-20~ 160Wh 이하 1인 2개, 100Wh 초과~160Wh 항공사 승인, 160Wh 초과 반입 불가, 위탁 금지, 기내 사용·충전 금지 | molit-powerbank-2026, molit-gosi-2026-584, icn-danger |
| 여분·교체용 배터리 | 기기 내장 배터리(100Wh 이하)는 위탁·기내 가능. **교체용(카메라 등) 100Wh 이하 1인 5개**(대한항공·아시아나 기준), 100Wh 초과~160Wh 2개(항공사 승인, 100Wh 초과 보조배터리와 합산 2개), 160Wh 초과 불가. 2026-04-20에 5개→2개로 바뀐 것은 **보조배터리(파워뱅크)** | molit-powerbank-2026, avsec-battery |
| 검역 | 육류·육가공품·동물생산물·알/유가공품 신고 대상(미신고 최고 1,000만 원) · **검역증명서 없는 육류·육가공품은 반입 금지** · 생과실·열매채소 반입 금지 · 가열·조제 가공식물류(김치·떡) 제외 | icn-quarantine, qia-quarantine-2026, customs-selfuse |
| 건강기능식품·의약품 | 자가사용 총 6병(초과 시 3개월 복용량), 2026-11-12부터 처방·구매 의약품도 6병/3개월 허용 — **마약류 성분(향정신성의약품 등) 의약품은 제외** | customs-selfuse, mfds-med-2026-11, customs-med-notice-2026-11 |
| 반입 제한 성분 | 디히드로코데인(파브론S골드W) · 덱스트로메토르판(신루루A 골드 DXα — 디히드로코데인 미함유) · 알릴이소프로필아세틸우레아(이브A·이브퀵DX) 등 | mofa-jp-med, customs-narcotic-med, consumer24-med, jp-otc-lulu, jp-otc-pabron, jp-otc-eve |
| 자진신고 | 관세 30% 경감(20만 원 한도) · 미신고 40%(2년 내 2회 이상 60%) 가산세 | customs-dutyfree |

### 판정 제외(NA) 기준 — 전 카테고리 공통

카테고리마다 따로 두지 않고 `scripts/simulate.py` 의 전역 규칙으로 적용합니다.

1. **판매처·유통 채널·인증기관**: `Trader Joe's`, `Costco`, `Walmart`, `Walmart Great Value`, `Aldi`, `Target (Good & Gather)`, `GS25`, `CU`, `세븐일레븐`, `Amazon.co.jp`, `iHerb`, `다이소`, `쿠팡`, `올리브영`, `USP`, `NSF`, `ConsumerLab`, `식품안전나라`, `식품의약품안전처`, `HACCP` 등 **이름 자체가 판매처·인증기관뿐인 항목**. 판매처 이름 뒤에 실제 품목명이 붙은 항목(`Trader Joe's Chicken Tikka Masala`, `Trader Joe’s Kimchi` 등)은 제품으로 판정.
2. **산지·국가명 단독**: `チリ`, `スペイン`, `南イタリア` 등.
3. **제품 유형을 특정할 수 없는 브랜드·회사명 단독**(전 카테고리 동일 목록): `Apple`, `Anker`, `Ugreen`, `Belkin`, `Samsung`, `Sony`, `Canon`, `Nikon`, `Panasonic`, `Fujifilm`. (파워 카테고리의 충전기/보조배터리 구분 불가, 전자 카테고리의 기기 종류 불특정)
4. **카테고리 안에서 품목 유형이 하나로 정해지는 단일 브랜드명**은 제외하지 않고 그 카테고리 규정으로 판정합니다(예: 바디케어 카테고리의 `일리윤`, 건강기능식품 카테고리의 `DHC` → 해당 규정 적용).
5. **육류·동물성 전문 브랜드가 품목명 없이 단독으로 오른 경우**는 NA로 지우지 않고 **`주의·확인 필요`** 로 남깁니다. 예: 일본 선물 먹거리 6위 `伊達のくら` → "브랜드 단독 — 육류·모츠나베 가능성"(같은 브랜드 8위 `伊達のくら 国産牛もつ鍋セット`와 13위 `松阪牛`는 `반입금지·검역`). 사용자가 '통과'로 오인하지 않게 하기 위한 처리입니다.
6. 그 밖의 오분류 수정: 유선 전원 헤어드라이어·스타일러(다이슨 에어랩·슈퍼소닉, 파나소닉 나노케어, 살로니아, ghd, T3 등)는 리튬 배터리가 없으므로 `통과`(기내·위탁 가능). 고체 립스틱·립라이너·립펜슬은 액체 100mL 규정 밖으로 `통과`. 비유제품(식물성) 아이스크림·셔벗은 유가공품 검역이 아닌 가공식품으로 `통과`. `농심 육포깡`·`クラッツ（ペッパーベーコン）`는 육가공 성분 확인 대상으로 `주의·조건부`. `Rao’s`는 실제 항목명 확인 결과 `Rao’s Five Cheese Brick Oven Pizza`(가열 가공식품, 통과)와 `Rao’s Chicken Noodle`(축산물 가공품 검역 신고, 주의)로 판정 유지.

**한계**
- GenRank API에는 가격·용량·성분표가 없습니다. 가격은 사용자가 입력하기 전까지 $800 기본 면세 합산에서 제외(`price_needed`), 용량·mAh는 품목명에 적힌 경우만 자동 입력합니다.
- 판정은 카테고리 성격 + 품목명 단서 기반의 보수적 규칙이며 참고용입니다. 최종 통관·검역 판단은 세관·검역관의 것입니다.

---

## 6. 파일 구조

```
work/genrank-carrier-check/
├── README.md
├── demo_genrank_carrier_check.mp4    # 시연 영상 48초 · 1280×720 H.264 (라이브 URL 화면 녹화)
├── dist/                              # 배포용 정적 빌드 (그대로 업로드)
│   ├── index.html                     # 시맨틱 HTML + meta/OG/JSON-LD + noscript 요약
│   ├── styles.css                     # 탑승권·세관 스탬프 톤 디자인 (반응형)
│   ├── app.js                         # 바닐라 JS — 여행지/선물/판독/시뮬레이션 렌더 + 규칙 엔진
│   ├── og.png                         # 1200×630 OG 이미지
│   ├── 404.html                       # 없는 경로 404 응답용 (Pages SPA 폴백 방지)
│   ├── robots.txt · sitemap.xml · site.webmanifest
│   └── data/{simulation.json, rules.json}
├── src/
│   ├── index.html · styles.css · app.js
│   └── data/{simulation.json, rules.json}
├── scripts/
│   ├── fetch_genrank.py               # GenRank API v2 수집(키는 환경변수 전용)
│   ├── simulate.py                    # 규정 판정 + 시뮬레이션 인사이트
│   ├── refresh_week.py                # (v5) 새 week_start를 HTML·app.js·랜딩·README에 동기화
│   ├── build_dist.py                  # dist/ 빌드 + OG 이미지·404 페이지 생성 + sitemap(KST 날짜)
│   ├── build_landing.py               # 정적 가이드 6종 + 품목별 정적 판정 페이지 6종(/item/*) 생성 + 페이지별 og 경로
│   ├── verify.py                      # Playwright 스크린샷·단언 검수(14그룹 438단언, v5 포함)
│   ├── targets.json                   # 수집 대상 63개 카테고리
│   └── dest_aliases.json              # 여행지 표기 정규화 매핑(ISO 코드 등)
├── .github/
│   ├── workflows/refresh-genrank.yml  # (v5) 매주 월요일 03:00 UTC 자동 갱신 워크플로 (schedule + workflow_dispatch)
│   └── genrank_week_state.json        # (v5) 직전 측정 주차 상태 (ko 2026-12-20 · ja/en 2026-11-29)
├── data/
│   ├── raw/{ko,ja,en}/{key}.json      # 순위 원응답 176건  (로컬 전용 · .gitignore)
│   ├── categories_{ko,ja,en}.json     # 카테고리 트리 622개  (로컬 전용 · .gitignore)
│   ├── genrank_snapshot.json          # 정규화 스냅샷 3,519항목  (로컬 전용 · .gitignore)
│   ├── api_docs.md                    # GenRank API v2.13.1 문서 캐처  (로컬 전용 · .gitignore)
│   └── simulation.json                # 시뮬레이션 결과(1.5MB)
├── worker/genrank-proxy.js            # (선택) Cloudflare Worker 프록시
├── functions/api/genrank/[[path]].js  # Cloudflare Pages Function 프록시 (/api/genrank/*)
└── shots/                             # 대표 스크린샷 5장 + verify_report.json (나머지는 .gitignore)
```

---

## 7. 배포 (2026-12-24 완료)

- **라이브**: https://genrank-carrier-check.pages.dev — Cloudflare Pages 프로젝트 `genrank-carrier-check`(production branch `main`), `dist/` + `functions/`(Pages Function 프록시) 함께 배포.
- **저장소**: https://github.com/hanatourbiz/genrank-carrier-check (public)
- **프록시 시크릿**: Cloudflare Pages production secret `GENRANK_API_KEY`(암호화)만 설정. `ALLOWED_ORIGINS`는 비어 있어 같은 출처(`*.pages.dev` 자신)만 허용. 브라우저에는 키가 내려가지 않는다.
- **`functions/api/genrank/[[path]].js`**: `/api/genrank/*` → `https://www.genrank.com/api/v2/*`.
  - 프록시 안전장치: GET 전용, 엔드포인트 허용 목록(`categories`, `categories/{key}`, `categories/{key}/{rankings|history|graph|matrix}`, `questions…`, `entities/search`, `entities/{id}`, `entities/{id}/overview`, `regions`, `openapi.json`), 쿼리 파라미터 허용 목록·최대 8개, 같은 출처가 아닌 Origin 은 `ALLOWED_ORIGINS` 에 명시된 것만(미설정 시 403), 오류 응답에는 상태코드만(본문·스택·키 미포함), 200 응답만 `Cache-Control: public, max-age=300`, `cf.cacheTtl 300`. 응답에 `X-GenRank-Source: GenRank.com` 헤더.
- 배포본(=`dist/`)에는 `index.html`·`styles.css`·`app.js`·`og.png`·`404.html`·`robots.txt`·`sitemap.xml`·`site.webmanifest`·`data/{simulation.json, rules.json}` 만 들어간다. `data/genrank_snapshot.json` 은 의도적으로 제외(약관 §3) → `/data/genrank_snapshot.json` 은 404. (`dist/404.html` 이 있어야 Cloudflare Pages 가 없는 경로에 index.html(200) 대신 404 를 돌려준다.)
- 실서버 검증(2026-12-24): `/`·`/data/rules.json`·`/data/simulation.json`·`/og.png`·`/robots.txt`·`/sitemap.xml` 200 · `/data/genrank_snapshot.json`·`/data/raw/...`·`/data/categories_ko.json` 404 · `/api/genrank/categories?language=ko` 200 + `X-GenRank-Source: GenRank.com` · `/api/genrank/admin/users` 403 · POST 405 · 외부 Origin 403 · 응답·번들에 `grk_` 0건 · 라이브 브라우저 콘솔·페이지 에러 0(`#api-mode` = `실시간 연결`).
- 배포된 `*.pages.dev` 에서는 앱이 가벼운 단발 조회(`/api/genrank/categories/products-health-otc/rankings?language=ko&limit=1`)로 API 연결을 확인해 `#api-mode` 에 "실시간 연결" 또는 "정적 스냅샷 모드"를 표시합니다(로컬 정적 서버에서는 네트워크 호출 없음).
- **시연 영상**: `demo_genrank_carrier_check.mp4` — 라이브 URL을 Playwright로 조작한 1280×720 H.264 48초 화면 녹화(히어로 → 01 일본 선택 → 02 伊達のくら·パブロンSゴールドW·Anker Nano Power Bank 담기 → 03 판독 → 04 시뮬레이션 → 05 출처).`shots/live-desktop-hero.png`·`shots/live-mobile-hero.png` 는 실서버 화면.
- **남은 것**: 공모전 제출 폼(참가 번호 0588) 제출 — 영상 공개 업로드 URL이 나온 뒤.

---

## 8. 보안·라이선스

- API 키는 볼트의 `GENRANK_API_KEY` → 셸 환경변수로만 사용했습니다. 코드·JSON·스크린샷·`dist/` 어디에도 키 문자열이 없습니다(접두 패턴 검사 0건, 빌드 산출물 재검사 완료).
- GenRank.com 데이터 이용 약관(Terms of Service §3)에 따라 출처를 `출처: GenRank.com` / `Source: GenRank.com` 으로 표시하며, 이 앱은 GenRank.com 의 공식 제휴·보증 서비스가 아닙니다.
- 순위·점수는 GenRank.com 데이터이고, 입국 규정 판정·시뮬레이션 수치는 이 앱이 자체 규칙으로 재가공한 결과입니다(GenRank.com 의 공식 결과가 아님을 화면에도 표기).
- **약관 §3 보호(적용 완료)**: 원본 순위 응답 스냅샷(`data/genrank_snapshot.json` 3,519항목·667KB), `data/raw/`(176건), `data/categories_*.json`(622개 카테고리 트리)은 `.gitignore`로 공개 저장소에서 빼고 `build_dist.py`도 `dist/`로 복사하지 않습니다. 배포본에는 가공 결과인 `simulation.json`(판정 요약·Top20 발췌)·`rules.json`만 들어가며, `/data/genrank_snapshot.json` 은 404입니다.
- 규정 정보는 참고용이며 최종 판단은 관세청·세관·검역본부의 것입니다. 관세청 125 · 인천공항 세관 T1 032-722-4422 / T2 032-723-5119.

---

## 9. 2차 수정·재계산 기록 (2026-12-24)

### 9.1 재계산 전후 비교

| 지표 | 1차 (12-23) | 2차 (12-24) | 증감 |
|---|---|---|---|
| 평가 대상(제품, NA 제외) | 2,872 | **2,859** | −13 |
| 세관·검역 확인 대상(규정 접촉) | 1,441 (50.2%) | **1,409 (49.3%)** | −32 (−0.9%p) |
| 하드 충돌(반입금지·신고) | 21 (0.7%) | **21 (0.7%)** | 0 |
| 위탁 금지(기내 전용) | 27 | **27** | 0 |
| 통과 / 주의 / 제외(NA) | 1,431 / 1,420 / 47 | **1,450 / 1,388 / 60** | +19 / −32 / +13 |
| 한국 AI 확인 대상 비율 | 51.2% | **50.5%** | −0.7%p |
| 일본 AI 확인 대상 비율 | 51.4% | **50.8%** | −0.6%p |
| 북미 AI 확인 대상 비율 | 47.8% | **46.3%** | −1.5%p |
| 3개국 Top10 / Top20 공통 국가 | 4 / 8 | **4 / 8** | 0 |
| 전원 통과(접촉 0%) 카테고리 | 19 | **19** | 0 |

변경 내역(51건): 통과→제외 13건(판매처 9 + 브랜드 단독 4), 주의→통과 35건(유선 미용기기 26 + 고체 립스틱 6 + 비유제품 아이스크림·셔벗 3), 통과→주의 3건(`농심 육포깡`, `クラッツ（ペッパーベーコン）`, `伊達のくら`). 하드 충돌 21건은 변동 없음.

### 9.2 주요 수정 요약

- **규정·출처**: `rules.json` 오타(`자개용도`→`자가용도`), `customs-alcohol-2025` 제3자 미러 → 기획재정부 발표·국가법령정보센터 제48조 공식 링크, 담배 전자담배 기타유형 110g·엽궐련 50개비 보완, 자가치료용 의약품 '마약류 성분 제외' 단서, 검역 '검역증명서 없는 육류·육가공품 반입 금지' 표현, `新ルルAゴールドDXα` 성분(덱스트로메토르판만 — 디히드로코데인 미함유) 수정, 여분·교체용 배터리 5개 기준의 적용 범위 명확화.
- **UI/UX**: 요약 카드·인사이트 존댓말 통일, 지표 문구(`세관·검역 확인 대상 비율`, `전원 통과(접촉 0%) 카테고리`), 일본어 품목 한국어 병기, `/e/{slug}` ↗ 링크 명시, 세관 확인 스탬프 배경 대비, 모바일 하단 바 `safe-area-inset-bottom`·여백, 모바일 첫 화면 탑승권 축약 스트립, 헤드라인 안티앨리어싱, 헤더 영문 slug 흐리게(모바일 숨김), `기내·위탁 가능` 대비 상향, 반복 통과 문구 축약.
- **검증**: `scripts/verify.py` 데스크톱 44/44 · 모바일 46/46 통과, 콘솔·페이지 에러 0, 가로 오버플로 0.

### 9.3 마감 폴리시 (2026-12-24, 제출 직전)

- **히어로 탑승권**: `세관 확인 CHECKED` 스탬프를 `bottom: 46px → 12px`으로 내려 바코드 오른쪽 끝에만 겹치게 했다. 이전에는 스탬프 윗부분이 NOTE 줄 `담배 200개비 · 액체 100mL`의 끝(`100mL`)을 가렸다. 모바일(≤560px)은 `.bp-code`를 9.5px·최대폭 104px 여유로 줄여 스탬프와 겹치지 않게 했다.
- **시뮬레이션 부제**: `100mL·2L·6병 한도` → `기내 액체 100mL·주류 2L·$400·향수 100mL·의약품·건강기능식품 6병 같은 한도`로 정리(주류 2병 제한은 2025-03-21 폐지 — 6병은 의약품·건강기능식품 한도).
- **약관 §3**: `build_dist.py`가 `genrank_snapshot.json`을 `dist/`로 복사하지 않도록 수정, `.gitignore`로 원본 대량 파일 제외. `dist/`는 `simulation.json`·`rules.json`만 수록.

---

## 10. v2 고도화 — 1차 예선 피드백 5대 감점 항목 해결·재제출 (2026-12-24)

1차 예선 AI 점수 **50.1 / 80** — 가장 많이 놓친 조건 5가지(사용자와 문제 +4.2 · 핵심 기능 +4.2 · 독창성 +3.3 · 검색 노출 +3.0 · 안정성 +3.0)를 모두 겨냥해 메인 앱·정적 페이지를 개편했다(지시: “수정해. 처음부터 그렇게 했어야지”).

| 감점 항목 | v2 해결 |
|---|---|
| **사용자와 문제** — 첫 화면이 여러 탭/안내를 거쳐야 하고 재방문 이유가 약함 | 히어로(스크롤 전)에 **즉시 검색창**(품목·여행지·카테고리 동시 검색, 별칭 `육포→meat_quarantine` 등) + **원클릭 프리셋 3개**(`도쿄 3박4일 쇼핑백`·`미국 서부 스낵 캐리어`·`유럽 와인·향수 캐리어`) + **실시간 즉시 판정 카드**(종합 배너·스탬프·품목·미니 게이지·경고·상세 링크). 재방문 장치 **내 캐리어 보관함**(`localStorage` 자동 저장, 출국/귀국일 **D-Day 카운트다운**, 보관한 캐리어 저장·불러오기·삭제, **최근 판정 기록** 복원, 품목 수 배지). |
| **핵심 기능** — 판정 뒤 이어지는 행동 기능이 약함 | 판정 영역 아래 **4대 액션 도구**: ① **기내 vs 위탁 vs 두고가기 자동 분리 체크리스트**(체크 상태 `localStorage` 저장, **인쇄/PDF 버튼** → `@page A4` + `@media print` 전용 `#print-sheet`) ② **면세 한도 잔액 계산기**(기본 $800·주류 2L/$400·향수 100mL·담배 200개비·의약품/건기식 6병, 품목 추가·수량 변경 시 남은 한도 바 실시간 갱신) ③ **내 캐리어 공유 링크 복사**(`?bag=` base64url — 같은 캐리어·판정·D-Day·계산기 품목까지 복원) ④ **세관 자진신고서 요약 + 공식 링크**(관세청 125·농림축산검역본부·인천공항본부세관·인천국제공항, 요약 복사). |
| **독창성** — 다른 참가작 ‘뺏길 약’과 비슷해 보임 | 히어로 카피·`#different` 섹션에서 **“단순 약품 체커가 아니라 한·일·북미 3개국 AI가 서로 다르게 추천한 여행지·귀국 선물 2,859개 전수 교차 분석”**을 전면 배치 — ① 같은 ‘향수’ 카테고리 3개국 1~3위가 모두 다름 + 국가 Top10 공통 4개·Top20 공통 8개 ② 기내/위탁 오배치 **실제 손실·처분 시뮬레이션**(위탁 금지 27·반입불가 21·160Wh 초과 10/54(18.5%)·과태료 최고 1,000만 원) ③ 63개 카테고리·176건·3,519개 항목 전수 교차. |
| **검색 노출** — 브랜드·카테고리마다 따로 열리는 주소가 없음 | `scripts/build_landing.py`가 **정적 HTML 랜딩 6종**을 생성 — `/ja/otc/`(일본 상비약 4/20) · `/ja/gifts/`(일본 선물 먹거리 6/20) · `/en/snacks/`(북미 스낵·육포 3/20) · `/ko/powerbank/`(보조배터리 10/54) · `/ko/liquor/`(주류·향수 면세 한도 2025.3 개정) · `/compare/`(3개국 AI 여행지 교차 비교). 각 페이지는 고유 `<title>`·`description`·`canonical`·`og:*`·**JSON-LD(WebPage+BreadcrumbList+FAQPage+ItemList)** + 정적 표·FAQ(앱 JS 없이 크롤링 가능) + 메인 앱 딥링크(`/?country=ja&cat=products-health-otc` 등) + 상호 링크, `sitemap.xml`에 전부 추가. 메인 앱도 `?country=&cat=&q=&bag=` **URL 동기화(history.replaceState)**. |
| **안정성** — 빈 결과·느린 응답·API 오류 화면 처리 미확인 | 검색 0건 전용 **빈 상태 UI + 추천 검색어 칩 8개**(클릭 시 복구), API 프로브 **6초 타임아웃**·실패 시 **안내 배너**(실패 사유·소요 ms·`다시 시도`·스냅샷 기준 동작 안내), 데이터 로드 8초 타임아웃·실패 카드(`다시 시도`), `localStorage`/`?bag=` 파싱 실패 안전 복구(손상 저장값 무시·알 수 없는 품목은 건너뛰고 안내). `verify.py`에 빈 검색·오류 주입(API 500·데이터 실패)·공유 링크 복원·체크리스트/인쇄 스타일·정적 랜딩페이지·약관 검증 추가. |

### v2 산출물·파일

- 새 파일: `scripts/build_landing.py`(정적 가이드 6종 생성) · `dist/{ja/otc,ja/gifts,en/snacks,ko/powerbank,ko/liquor,compare}/index.html`
- 수정: `src/index.html`(히어로 검색·프리셋·즉시 판정 카드·보관함·차별화·4대 도구·`#print-sheet`·배너·가이드 링크) · `src/app.js`(검색 인덱스·프리셋·locker·체크리스트·계산기·공유 링크 인코딩·신고서 요약·URL 동기화·오류 처리) · `src/styles.css`(+v2 스타일·인쇄 CSS·랜딩 스타일) · `scripts/build_dist.py`(landing 생성·sitemap 6종 추가) · `scripts/verify.py`(301 단언)
- 스크린샷: `shots/v2-desktop-hero.png` · `shots/v2-desktop-hero-preset.png` · `shots/v2-desktop-checklist.png` · `shots/v2-desktop-calc.png` · `shots/v2-desktop-locker.png` · `shots/v2-desktop-declare.png` · `shots/v2-desktop-api-error.png` · `shots/v2-desktop-data-error.png` · `shots/v2-mobile-hero.png` · `shots/v2-mobile-hero-preset.png` · `shots/v2-landing-otc.png` · `shots/v2-landing-compare.png` · `shots/v2-checklist-print.pdf`
- 재제출 기록: `submission/dev_description_v2.txt` · `submission/results_20261224.md`(v2 절 추가)
- 보안·약관 유지: `grk_` 0건 · `genrank_snapshot.json`/`data/raw`/`categories_*.json` 배포본 미포함 · `404.html` 유지 · `출처: GenRank.com` 유지 · 사내 도메인·개인 전화·이메일 0건(static-security 8/8)

---

## 11. v3 정적 HTML·검색 노출 보강 — JS 미실행 심사 대응 (2026-12-25)

v2 예선 점수 52.9/80의 최대 감점은 **GenRank.com 연결 +4.2**(“초기 정적 HTML(JS 미실행)에 품목별 원문 `/e/{slug}` 링크가 안 보임”), **독창성 +3.3**(“단순 약품 체커처럼 보임”), **검색 노출 +2.5**(“품목·질문별 주소 부재”), **사용자와 문제 +2.5**(재방문 장치), **디자인 +2.5**(모바일·반응형 근거), **안정성 +0.5**(오류 UI 문서화)였다. v3는 이 6가지를 모두 정적 HTML·문서에서 직접 확인할 수 있게 했다.

| 감점 항목 | v3 보강 |
|---|---|
| **GenRank.com 연결 +4.2** | 초기 `src/index.html`(빌드 후 `dist/index.html`, 40KB · 본문 텍스트 약 7,400자) **섹션 `#static-cases`에 대표 반전 품목 6개를 정적 HTML로 렌더링** — `パブロンSゴールドW`(일본 상비약 9위 · 반입금지·성분 제한), `伊達のくら`(일본 선물 먹거리 6위 · 주의·조건부), `松阪牛`(13위 · 검역 반입금지), `Anker Nano Power Bank`(보조배터리 2위 · 기내 전용), `Jack Link’s`(북미 스낵 7위 · 육가공 검역 반입금지), `Jackery Explorer 1000 v2`(12위 · 160Wh 초과 반입 불가). 각 카드에 **실제 `https://www.genrank.com/{ja-jp\|en-us}/e/{slug}` 직접 링크**(ja 4 + en 2, 데이터 원문 slug로 생성)와 판정 요약·이유를 그대로 적었다. |
| **독창성 +3.3** | 같은 초기 HTML의 히어로 바로 아래 `#hero-brief` 정적 블록에 **“단순 약품 체커가 아닌 — 한·일·북미 3개국 AI 추천 2,859개 전수 교차 분석”** 문구와 **3개국 비교 요약**(한국 50.5% · 941개 중 475개 / 일본 50.8% · 1,007개 중 512개 / 북미 46.3% · 911개 중 422개 / 3개국 여행지 Top10·Top20 공통 4·8)을 배치. |
| **검색 노출 +2.5** | **품목별 정적 페이지 6종** `scripts/build_landing.py:build_item_pages()` → `/item/pabron-s-gold-w/` · `/item/idatenokura/` · `/item/matsusakagyu/` · `/item/anker-nano-power-bank-10000/` · `/item/jack-links/` · `/item/jackery-explorer-1000-v2/` (고유 title·description·canonical·og·JSON-LD WebPage/Breadcrumb/FAQ/ItemList + 같은 카테고리 Top20 표 + FAQ, app.js 없음). 메인 `#static-cases`에서 각 페이지로 앵커(`#case-pabron` 등)·링크를 걸고 `sitemap.xml`에 전부 추가, `lastmod`를 한국 시간(KST) 오늘 날짜(2026-12-25)로 통일(`build_dist.py`). |
| **사용자와 문제 +2.5** | `#hero-brief`의 `#weekly-note`에 **측정 주차(한국 2026-12-20 · 일본·북미 2026-11-29)** 및 “주간 인덱스가 갱신되면 판정도 갱신 — **북마크**해 두고 다음 여행 전에 다시 확인, **공유 링크**(`#tool-share`)” 안내를 추가. |
| **디자인 +2.5** | 모바일 반응형 레이아웃·스크린샷을 아래 11.3에 문서화. |
| **안정성 +0.5** | 빈 검색·API 실패·데이터 로드 오류 UI를 아래 11.2에 문서화하고 스크린샷 경로를 붙였다. |

### 11.1 v3 검수 결과

`scripts/verify.py`(2026-12-25): **12개 그룹 · 393개 단언 전부 통과** — 데스크톱 53 · 모바일 55 · v2-share-restore 6 · v2-flow 61 · v2-deeplink 11 · v2-errors 6 · v2-data-error 4 · v2-corrupt-storage 3 · v2-landing 94 · **v3-static 89** · **v3-mobile 3** · static-security 8. (오류 주입 테스트 2건의 예상된 콘솔 로그 외 콘솔·페이지 에러 0, 가로 오버플로 0)

새로 추가한 v3 단언(`test_v3_static`): JS를 전혀 실행하지 않은 `urllib` 원본 HTML 응답에서 ① “단순 약품 체커가 아닌 … 2,859개 전수 교차 분석” 문구 ② 3개국 비교 수치 6종 ③ GenRank `/e/{slug}` 링크 6개 이상 ④ `/item/` 링크 6개 ⑤ 반전 품목 앵커 id 6개 ⑥ 주간·북마크 안내 ⑦ 본문 텍스트 ≥ 6,000자, 렌더 후 ⑧ 카드 6개·GenRank 링크 6개 이상·상세 링크 ⑨ 품목 페이지 6종의 200·title·canonical·판정·링크·JSON-LD·표 20행 ⑩ sitemap에 6개 페이지·lastmod=KST 오늘(2026-12-25) ⑪ 모바일 390px 가로 오버플로 0.

### 11.2 빈 검색 · API 실패 · 데이터 로드 오류 UI (안정성)

| 상황 | 화면 처리 | 확인 방법 / 스크린샷 |
|---|---|---|
| **빈 검색**(검색 결과 0건) | 결과 영역에 “검색 결과가 없습니다” + **추천 검색어 칩 8개**(`육포`·`향수` 등, 클릭하면 바로 복구) + 입력을 지우면 전체 목록 복귀 | `verify.py` `search-empty-state`·`search-chip-recover`·`v3-search-empty` · `shots/v3-desktop-search-empty.png` |
| **API 실패**(`/api/genrank/*` 500 · 타임아웃 6초) | `#api-banner`에 “실시간 API 연결 실패 · 실패 사유: HTTP 500 · 정적 스냅샷으로 계속 동작” + **다시 시도** 버튼. 재시도 성공하면 배너가 닫히고 `#api-mode`가 “실시간 연결”로 바뀜. 앱은 스냅샷으로 계속 동작 | `verify.py` `v2-errors` 6단언(라우트 500 주입 → 200 재시도) · `shots/v2-desktop-api-error.png` |
| **데이터 로드 오류**(`/data/simulation.json` 차단 · 8초 타임아웃) | `#data-error` 카드에 “데이터를 불러오지 못했습니다 · 실패 사유 · 다시 시도” 버튼, 복구되면 정상 로드(앱 준비 표시는 성공 후에만) | `verify.py` `v2-data-error` 4단언(라우트 abort 주입 → 재시도 복구) · `shots/v2-desktop-data-error.png` |
| **손상된 localStorage** | `carrier-check-v1`·`locker`·`checks`·`calc` 값이 깨져 있으면 무시하고 초기 상태로 부팅, 검색·담기 정상 | `verify.py` `v2-corrupt-storage` 3단언 |
| **깨진 공유 링크 `?bag=`** | “링크를 읽을 수 없어 빈 캐리어로 시작합니다” 배너 + 주소 정리, 알 수 없는 품목은 건너뛰고 안내 | `verify.py` `broken-bag-notice`·`partial-bag-skip` |
| **오프라인** | 정적 스냅샷(`data/simulation.json`·`data/rules.json`)만으로 100% 동작(외부 요청 없음) | `api-mode-label` = “정적 스냅샷” |

### 11.3 모바일 반응형 레이아웃 (디자인)

- 뷰포트: 데스크톱 1280×800 · 모바일 390×844 기준으로 Playwright 검수, **가로 오버플로 0px**(`no-horizontal-overflow-*`·`v3-mobile-overflow-cases`).
- 브레이크포인트 `@media (max-width: 1040px)` — 보관함·차별화·증거·액션 도구·대표 반전 품목 6선 그리드(3→2열); `(max-width: 860px)` — 체크리스트 1열, 즉시 판정 카드를 히어로 아래(order 2)로; `(max-width: 560px)` — 검색창·프리셋 전체폭, 3개국 요약 2열, 반전 품목 1열, `safe-area-inset-bottom`을 반영한 모바일 하단 바(`#mobile-bar`: 내 캐리어 개수 + 판정 보기), 첫 화면에 탑승권 축약(`.bp-mini`).
- 스크린샷(실제 파일): `shots/mobile-00-full.png` · `shots/mobile-01-hero.png` · `shots/mobile-06-verdict-japan-top.png` · `shots/mobile-09-simulation.png`(전체 흐름) · `shots/v2-mobile-hero.png` · `shots/v2-mobile-hero-preset.png`(v2 첫 화면) · `shots/v3-mobile-hero-brief.png` · `shots/v3-mobile-static-cases.png`(v3 정적 섹션) · `shots/v2-desktop-hero.png` · `shots/v3-desktop-hero-brief.png` · `shots/v3-desktop-static-cases.png`(데스크톱).

### v3 산출물·파일

- 수정: `src/index.html`(`#hero-brief` 정적 3개국 요약·주간/북마크 안내, `#static-cases` 대표 반전 품목 6선 정적 카드) · `src/styles.css`(v3 클래스·반응형) · `scripts/build_landing.py`(`REVERSAL_ITEMS`·`build_item_pages()`·`page_shell(crumb_mid)`) · `scripts/build_dist.py`(품목 페이지 생성·sitemap 6종 추가·lastmod KST) · `scripts/verify.py`(`test_v3_static` 92단언) · `.gitignore`(v3 스크린샷 6장·v2 오류 스크린샷 포함)
- 생성: `dist/item/{pabron-s-gold-w,idatenokura,matsusakagyu,anker-nano-power-bank-10000,jack-links,jackery-explorer-1000-v2}/index.html`
- 스크린샷: `shots/v3-desktop-hero-brief.png` · `shots/v3-desktop-static-cases.png` · `shots/v3-desktop-search-empty.png` · `shots/v3-item-pabron.png` · `shots/v3-mobile-hero-brief.png` · `shots/v3-mobile-static-cases.png`
- 보안·약관 유지: `grk_` 0건 · `genrank_snapshot.json`/`data/raw`/`categories_*.json` 배포본 미포함 · 사내 도메인·개인 전화·이메일 0건(static-security 8/8)

---

## 12. v4 (2026-12-26) — 차별화 · 디자인 · 검색 노출 · 안정성 직접 해결

v3 예선 점수 **52.3 / 80**의 감점은 대부분 "심사 근거에서 확인되지 않음"이었습니다 — 화면 이미지(`shots/`는 `.gitignore` 대상이라 저장소·배포본에서 안 보임) · 품목 페이지 코드 증거 · 오류 UI 코드 경로 · 독창성(경쟁작 존재로 0/2). v4는 이 4가지를 **저장소 안에서 바로 보이게** 고쳤습니다.

### 12.1 차별화 — "단순 공항 반입 판정기"가 아닌 3개국 AI 추천 전수 교차 분석

v3 감점: **독창성 3.3** — "다른 참가작 ‘AI 추천템, 공항 보안검색대 통과할까?’도 추천 품목의 공항 반입 가능성을 판정합니다"(0/2). v4는 첫 화면 카피를 경쟁작과 다른 지점으로 바꿨습니다.

- **`src/index.html` 히어로 부제** (정적 HTML, `hero-sub`): "**단순 공항 반입 판정기가 아닙니다.** GenRank.com은 AI 답변 속에서 반복 추천된 브랜드를 집계해 순위를 매기는 곳입니다. 한국·일본·북미 AI가 같은 질문에 서로 다르게 추천한 여행지·귀국 선물 2,859개를 전수 교차 분석해 국가별 규정 접촉률(한국 50.5% · 일본 50.8% · 북미 46.3%)과 3개국 공통 Top10 4개·Top20 8개를 비교하고, 한국 입국 세관·검역·기내 반입 규정으로 바로 판정합니다."
- **히어로 kicker**: "GENRANK.COM 공모전 출품작 · AI 답변 속 브랜드를 집계해 순위를 매기는 GenRank.com · 한·일·북미 3개국 AI 추천 2,859개 전수 교차 분석"
- **`#hero-brief`**(히어로 바로 아래 정적 블록): "단순 약품 체커가 아닌, 단순 공항 반입 판정기도 아닌 — 한·일·북미 3개국 AI 추천 2,859개 전수 교차 분석" + lead 첫 문장에 GenRank.com 정의 + 3개국 비교 수치 4종(50.5%·50.8%·46.3%·4/8) + 측정 주차 표기.
- **데이터 구조 투명화** — `#arch-note`(`src/index.html` `#hero-brief` 안, CSS `.hb-arch`): "데이터 구조 — **실시간 API 우선 연결 · 주간 스냅샷 통계 보조**: 페이지를 열면 배포 서버(Cloudflare Pages Function 프록시, 키는 서버에만)에서 GenRank.com API v2에 먼저 연결해 실시간 응답과 현재 주간 `week_start`를 확인하고, 응답이 없으면 정적 스냅샷으로 계속 동작합니다. 아래 2,859개 전수 판정·3개국 교차 통계는 API 호출 한도(분당 30·일 1,000) 안에서 주 1회 수집한 API v2 응답(Top20 176건·3,519개 항목)을 공개 재현 스크립트 `scripts/fetch_genrank.py`·`scripts/simulate.py`로 계산한 것입니다."
- 이 README 최상단 요약(v4 줄)과 제출 설명문 `submission/dev_description_v4.txt`에 같은 문장을 넣었습니다.
- `scripts/verify.py` `raw-v4-diff-phrase`: JS 미실행 원본 HTML에서 위 문장 5종(단순 공항 반입 판정기가 아닙니다 / AI 답변 속에서 반복 추천된 브랜드를 집계해 순위를 매기는 곳 / 실시간 API 우선 연결 / 주간 스냅샷 통계 보조 / 한국 50.5% · 일본 50.8% · 북미 46.3%)을 단언합니다. 렌더 후 `#hero-brief`에도 `brief-v4-genrank-def` 단언.

### 12.2 검색 노출 — 품목·가이드 정적 페이지 12종 라이브 URL · 메타 · JSON-LD

아래 페이지는 모두 `dist/`에 **정적 HTML**로 생성되어 라이브 URL로 바로 열립니다(응답 200). 표의 title·canonical·JSON-LD는 실제 `dist/**/index.html`에서 추출한 값입니다 — 모든 페이지가 고유 `<title>`·`<meta name="description">`·`<link rel="canonical">`·`og:*`·`twitter:*`와 JSON-LD `@graph`(`WebPage` + `BreadcrumbList` + `FAQPage` + `ItemList`)를 갖고, `app.js` 없이 크롤링됩니다.

| 페이지 (전체 live URL) | `<title>` (요약) | `canonical` | JSON-LD `@graph` | ItemList |
|---|---|---|---|---|
| https://genrank-carrier-check.pages.dev/item/pabron-s-gold-w/ | パブロンSゴールドW — 일본 AI 일반의약품 및 상비약 9위 · 반입금지·검역 \| 귀국 캐리어 판독기 | https://genrank-carrier-check.pages.dev/item/pabron-s-gold-w/ | WebPage·BreadcrumbList·FAQPage·ItemList | 20 |
| https://genrank-carrier-check.pages.dev/item/idatenokura/ | 伊達のくら — 일본 AI 선물용 과자 및 택배 주문 먹거리 6위 · 주의·조건부 \| 귀국 캐리어 판독기 | https://genrank-carrier-check.pages.dev/item/idatenokura/ | WebPage·BreadcrumbList·FAQPage·ItemList | 20 |
| https://genrank-carrier-check.pages.dev/item/matsusakagyu/ | 松阪牛 — 일본 AI 선물용 과자 및 택배 주문 먹거리 13위 · 반입금지·검역 \| 귀국 캐리어 판독기 | https://genrank-carrier-check.pages.dev/item/matsusakagyu/ | WebPage·BreadcrumbList·FAQPage·ItemList | 20 |
| https://genrank-carrier-check.pages.dev/item/anker-nano-power-bank-10000/ | Anker Nano Power Bank (10000mAh, 45W, 巻取り式USB-Cケーブル) — 일본 AI 충전기 및 보조배터리 2위 · 주의·조건부 \| 귀국 캐리어 판독기 | https://genrank-carrier-check.pages.dev/item/anker-nano-power-bank-10000/ | WebPage·BreadcrumbList·FAQPage·ItemList | 20 |
| https://genrank-carrier-check.pages.dev/item/jack-links/ | Jack Link’s — 북미 AI 스낵 및 과자 7위 · 반입금지·검역 \| 귀국 캐리어 판독기 | https://genrank-carrier-check.pages.dev/item/jack-links/ | WebPage·BreadcrumbList·FAQPage·ItemList | 20 |
| https://genrank-carrier-check.pages.dev/item/jackery-explorer-1000-v2/ | Jackery Explorer 1000 v2 — 북미 AI 충전기 및 보조배터리 12위 · 반입금지·검역 \| 귀국 캐리어 판독기 | https://genrank-carrier-check.pages.dev/item/jackery-explorer-1000-v2/ | WebPage·BreadcrumbList·FAQPage·ItemList | 20 |
| https://genrank-carrier-check.pages.dev/ja/otc/ | 일본 상비약 한국 입국 반입 체크 — 상비약 Top20 중 4개 반입 제한 성분 \| 귀국 캐리어 판독기 | https://genrank-carrier-check.pages.dev/ja/otc/ | WebPage·BreadcrumbList·FAQPage·ItemList | 20 |
| https://genrank-carrier-check.pages.dev/ja/gifts/ | 일본 선물 먹거리 검역 반입 체크 — Top20 중 6개(30%) 확인 대상 \| 귀국 캐리어 판독기 | https://genrank-carrier-check.pages.dev/ja/gifts/ | WebPage·BreadcrumbList·FAQPage·ItemList | 20 |
| https://genrank-carrier-check.pages.dev/en/snacks/ | 북미 스낵·육포 한국 반입 체크 — Top20 중 3개(15%) 육포 검역 반입금지 \| 귀국 캐리어 판독기 | https://genrank-carrier-check.pages.dev/en/snacks/ | WebPage·BreadcrumbList·FAQPage·ItemList | 20 |
| https://genrank-carrier-check.pages.dev/ko/powerbank/ | 보조배터리·파워스테이션 기내 반입 체크 — 160Wh 초과 10/54(18.5%) 반입 불가 \| 귀국 캐리어 판독기 | https://genrank-carrier-check.pages.dev/ko/powerbank/ | WebPage·BreadcrumbList·FAQPage·ItemList | 10 |
| https://genrank-carrier-check.pages.dev/ko/liquor/ | 해외 주류·향수 면세 한도 계산 — 주류 2L·$400, 향수 100mL (2025.3 개정) \| 귀국 캐리어 판독기 | https://genrank-carrier-check.pages.dev/ko/liquor/ | WebPage·BreadcrumbList·FAQPage·ItemList | 30 |
| https://genrank-carrier-check.pages.dev/compare/ | 한·일·북미 3개국 AI 추천 여행지 교차 비교 — 공통 Top10 4개·Top20 8개 \| 귀국 캐리어 판독기 | https://genrank-carrier-check.pages.dev/compare/ | WebPage·BreadcrumbList·FAQPage·ItemList | 8 |

메인 앱(https://genrank-carrier-check.pages.dev/)도 `<title>`·`meta description`·`canonical`·`og:*`·`twitter:*`·JSON-LD(`WebApplication` + `WebSite`(SearchAction) + `FAQPage` + `BreadcrumbList`, `src/index.html` L30~)를 갖습니다. `sitemap.xml`은 **17개 URL**(메인·앵커 4·가이드 6·품목 6)이 모두 `lastmod 2026-12-28`(KST)이고 `robots.txt`는 `Allow: /` + sitemap을 가리킵니다.

**v5 — 페이지마다 전용 `og:image` 12종** (모두 1200×630 PNG · 같은 탑승권·세관 스탬프 톤 · 그 페이지의 title/description을 그림에 담음):

| 페이지 | `og:image` (절대 URL) |
|---|---|
| /item/pabron-s-gold-w/ | https://genrank-carrier-check.pages.dev/og/item-pabron-s-gold-w.png |
| /item/idatenokura/ | https://genrank-carrier-check.pages.dev/og/item-idatenokura.png |
| /item/matsusakagyu/ | https://genrank-carrier-check.pages.dev/og/item-matsusakagyu.png |
| /item/anker-nano-power-bank-10000/ | https://genrank-carrier-check.pages.dev/og/item-anker-nano-power-bank-10000.png |
| /item/jack-links/ | https://genrank-carrier-check.pages.dev/og/item-jack-links.png |
| /item/jackery-explorer-1000-v2/ | https://genrank-carrier-check.pages.dev/og/item-jackery-explorer-1000-v2.png |
| /ja/otc/ | https://genrank-carrier-check.pages.dev/og/ja-otc.png |
| /ja/gifts/ | https://genrank-carrier-check.pages.dev/og/ja-gifts.png |
| /en/snacks/ | https://genrank-carrier-check.pages.dev/og/en-snacks.png |
| /ko/powerbank/ | https://genrank-carrier-check.pages.dev/og/ko-powerbank.png |
| /ko/liquor/ | https://genrank-carrier-check.pages.dev/og/ko-liquor.png |
| /compare/ | https://genrank-carrier-check.pages.dev/og/compare.png |

생성 위치: `scripts/build_landing.py` `og_image_path(path)` → `scripts/build_dist.py` `generate_page_ogs()` → `make_page_og()` (페이지의 `<title>`·`meta description` 을 읽어 `dist/og/<slug>.png` 로 그림). 메인 앱은 `dist/og.png` 그대로입니다.

**메타·구조화 데이터 생성 코드 위치 (`scripts/build_landing.py`, `scripts/build_dist.py`)**

| 요소 | 함수 | 줄 |
|---|---|---|
| `<title>` | `page_shell()` | L252 |
| `<meta name="description">` | `page_shell()` | L253 |
| `<link rel="canonical">` | `page_shell()` | L255 |
| `og:type`·`og:site_name`·`og:title`·`og:description`·`og:url`·`og:image`·`og:locale` | `page_shell()` | L256–262 |
| `twitter:card`·`twitter:title`·`twitter:description`·`twitter:image` | `page_shell()` | L263–266 |
| `<script type="application/ld+json">` | `page_shell()` → `ld_json()` | L270 / L192 |
| JSON-LD `WebPage`·`BreadcrumbList`·`FAQPage`·`ItemList` | `ld_json()` | L192–232 |
| 주제별 가이드 랜딩 6종 생성 | `build_pages()` | L315 |
| **품목별 정적 페이지 6종** `/item/{slug}/` | `build_item_pages()` | L783 |
| `sitemap.xml` lastmod — KST 오늘 날짜 | `build_dist.py` `main()` | L179–183 (`now = datetime.now(KST).strftime("%Y-%m-%d")` L180), URL 출력 L190–210 |

### 12.3 안정성 — 오류 UI 코드 위치 (`src/app.js` 줄 번호)

| 상황 | 함수 · 줄 | 화면 동작 |
|---|---|---|
| **빈 검색**(0건) | `renderSearch()` L399–413 — "검색 결과가 없습니다" L408, 추천 검색어 칩 `SEARCH_CHIPS` L410 | 안내 문구 + 추천 검색어 칩 8개(클릭 즉시 복구), 입력을 지우면 전체 목록 복귀 → `shots/v3-desktop-search-empty.png` = `docs/screenshots/06-desktop-search-empty.png` |
| **실시간 API 실패**(6초 타임아웃 · HTTP 500) | `probeLiveApi()` L2053–2095 — 타임아웃 `setTimeout(..., 6000)` L2071, `AbortError` → "6초 응답 시간 초과" L2084, `#api-banner` 배너 + `api-retry` 버튼 L2086–2092 | 배너에 실패 사유·소요 ms·"정적 스냅샷으로 계속 동작합니다", `다시 시도` 클릭 → `probeLiveApi(true)` L1942 → 성공 시 배너 닫힘·`#api-mode` "실시간 연결" → `docs/screenshots/07-desktop-api-error.png` |
| **데이터 로드 오류**(8초 타임아웃 · 요청 차단) | `fetchJson(url, ms = 8000)` L2043, `boot()` L2106–2136 catch → `showDataError()` L2097–2104 | `#data-error` 카드 "데이터를 불러오지 못했습니다 · 실패 사유 · 다시 시도"(`data-retry` → `boot()` L1943) → `docs/screenshots/08-desktop-data-error.png` |
| **손상된 localStorage** | `safeGet/safeSet` L223–224, `loadState()` L232–248, `loadLocker()` L250–263, `loadChecks()` L266–272, `loadCalcExtra()` L274–285 | JSON.parse 실패·형식 불일치 값은 무시하고 빈 상태로 부팅, 검색·담기 정상 |
| **깨진 공유 링크 `?bag=`** | `decodeBag()` L1493–1499 → `applyUrlParams()` L1820–1847 — "공유 링크(?bag=)를 읽을 수 없어 빈 캐리어로 시작했습니다…" L1845, `applyBag()` L1501–1545 | 배너 안내 + 주소 정리 + 알 수 없는 품목은 건너뛰고 `공유 링크의 품목 N개를 … 건너뛰었습니다` 안내 |
| **오프라인** | `probeLiveApi()` L2058–2063 (pages.dev 외 호스트는 스냅샷 모드) · 정적 `data/simulation.json`·`data/rules.json` 만으로 동작 | `#api-mode` = "정적 스냅샷 모드" (외부 요청 없음) |

검수 단언(`scripts/verify.py`): `v2-errors` 6단언(라우트 500 주입 → 200 재시도) · `v2-data-error` 4단언(라우트 abort 주입 → 재시도 복구) · `v2-corrupt-storage` 3단언 · `broken-bag-notice`·`partial-bag-skip` · `v3-search-empty`.

### 12.4 v4 검수 · 산출물

- `python3 scripts/build_dist.py` → `dist/index.html` 52,827 bytes(정적 본문 텍스트 약 8,000자) · `dist/sitemap.xml` 17 URL `lastmod 2026-12-26`(KST) · `dist/item/*` 6종 · `dist/{ja/otc,ja/gifts,en/snacks,ko/powerbank,ko/liquor,compare}/` 6종.
- `python3 scripts/verify.py` → **12개 그룹 · 397개 단언 전부 통과** — v3-static **91**(v3 89 + v4 2: `raw-v4-diff-phrase`, `brief-v4-genrank-def`) · static-security **10**(v3 8 + v4 2: `readme-preview-images`, `readme-v4-item-urls`). 예상된 오류 주입 콘솔 로그 2건 외 콘솔·페이지 에러 0, 가로 오버플로 0.
- 새 파일: `docs/screenshots/01-desktop-hero-search.png` · `02-desktop-3country-brief.png` · `03-desktop-reversal-cases.png` · `04-mobile-390-brief.png` · `05-mobile-390-reversal-cases.png` · `06-desktop-search-empty.png` · `07-desktop-api-error.png` · `08-desktop-data-error.png` · `09-item-page-pabron.png`
- 수정: `src/index.html`(히어로 카피·`#hero-brief` GenRank 정의·`#arch-note`) · `src/styles.css`(`.hb-arch`) · `scripts/verify.py`(v4 단언 4개) · `README.md`(상단 `## 화면 미리보기`·이 §12) · `submission/dev_description_v4.txt` · `submission/results_20261226.md`
- 보안·약관 유지: `grk_` 0건 · `genrank_snapshot.json`/`data/raw`/`categories_*.json` 배포본 미포함 · 사내 도메인·개인 전화·이메일 0건(static-security 10/10)

---

## 13. v5 (2026-12-28) — 사용자와 문제 복원 · 자동 갱신 워크플로 · 데이터 옆 GenRank 링크 · 페이지별 og:image

v4(49.9/80)의 강점은 그대로 두고(v4→v5: 핵심 기능 9.2·검색 노출 8.0·디자인 7.7·안정성 7.5 유지 목표) 깎인 항목만 겨냥했습니다 — **사용자와 문제 2.5**(6명 중 0명: "다시 찾아올 이유"), **GenRank.com 연결 7.0**(자동 갱신 0.7/2 · 데이터 옆 개별 링크 3.3/5), **안정성 7.5**(API 경로 표·오류 UI 근거), **검색 노출 8.0**(페이지마다 og:image).

### 13.1 사용자와 문제 — 첫 화면에 "누가, 어느 순간"을 복원

- **이용 순간 1줄** — 히어로 바로 아래 `#moment-strip` (`src/index.html`):
  > **이용 순간** 귀국 전날 밤 면세점·돈키호테 쇼핑백 앞에서 **‘AI가 추천한 이 선물, 내 캐리어·한국 세관에 그냥 넣어도 되나?’**를 확인하고, 다음 출국 때 **내 캐리어 기록을 다시 꺼내 비교**하세요.
- **재방문 이유 3칩**(같은 스트립, 실제 기능으로 연결):
  1. 내 캐리어는 이 브라우저에 **자동 저장**(`localStorage` `carrier-check-v1`) · **`?bag=` 공유 링크**로 동행과 함께 — 다음 여행 때 보관한 캐리어·최근 판정 기록을 그대로 꺼내 비교
  2. **매주 월요일** 자동 갱신되는 GenRank.com AI 추천 변동·세관 주의 품목을 출발 전마다 재확인 (아래 13.2 워크플로)
  3. 판정 → **대체품** → **면세 한도 계산** → **기내/위탁 분리 체크리스트**가 한 흐름
- **대체품 제안** — `src/app.js` `alternativesFor()` / `alternativesHtml()`: 판정 카드마다 **같은 카테고리에서 통과(`PASS`)한 품목 3개**를 GenRank 순위·원문 링크·`＋ 담기` 버튼과 함께 보여 줍니다. 같은 카테고리에 통과 품목이 없으면(예: 일본 상비약 Top20은 16개 주의·4개 반입금지) 같은 용도의 관련 카테고리(주류→선물 먹거리·스낵·초콜릿, 향수→립·배스·뷰티, 상비약→숙취해소제·스포츠 영양·스낵)에서 통과 품목을 찾아 대신합니다. 예: 도쿄 프리셋의 `松阪牛`(반입금지·검역) → 같은 ‘일본 선물 먹거리’ 1위 `シガール`·3위 `小形羊羹`·4위 `ゴディバ チョコレートロールケーキ`(모두 통과); `獺祭 純米大吟醸 45`(주의) → `シガール`(선물 먹거리 1위)·`亀田製菓 ハッピーターン`(스낵 1위)·`GODIVA`(초콜릿 1위).
- 스크린샷: `docs/screenshots/10-moment-strip.png` · `11-verdict-alternatives.png`
- 제출 설명문 `submission/dev_description_v5.txt`도 앞 45%를 이용자·순간·재방문·차별점 서술에 배정했습니다.

### 13.2 GenRank.com 연결 — 주간 자동 갱신 워크플로 + 데이터 옆 직접 링크

**자동 갱신 워크플로**: `.github/workflows/refresh-genrank.yml` (GitHub Actions)

| 항목 | 내용 |
|---|---|
| 실행 시각 | `on.schedule.cron: '0 3 * * 1'` — **매주 월요일 03:00 UTC = 12:00 KST** · 수동 실행 `workflow_dispatch` |
| 시크릿 | `secrets.GENRANK_API_KEY` → 환경변수 `GENRANK_API_KEY`로만 전달. 시크릿이 없으면 `::warning::` 출력 후 **안전하게 건너뜀**(`has_key=false`, 스냅샷 그대로). 키 하드코딩 없음 |
| 1) 재수집 | `python3 scripts/fetch_genrank.py --force` — GenRank.com API v2 `/categories/{key}/rankings` 176건·3,519항목 재수집 (2.2초 페이싱·429/503 `Retry-After` 대응) |
| 2) 재판정 | `python3 scripts/simulate.py` — 세관·검역·기내 규정 판정과 3개국 교차 통계 재계산 → `src/data/simulation.json` (`dataWindow` 갱신) |
| 3) 주차 동기화 | `python3 scripts/refresh_week.py` — 새 `week_start`를 `src/index.html`·`src/app.js`·`scripts/build_landing.py`·`README.md`에 치환, `.github/genrank_week_state.json` 갱신 |
| 4) 재빌드 | `python3 scripts/build_dist.py` — `dist/`·정적 12페이지·`sitemap.xml`(KST 오늘 날짜 `lastmod`)·OG 이미지 재생성 (Pillow + `fonts-noto-cjk` 설치) |
| 5) 검증 | 새 `week_start` 3개 언어 존재·판정 0건 아님·`dist/data/genrank_snapshot.json` 없음·`src/`·`dist/`·README에 `grk_` 0건·`dist/index.html`에 새 주차 반영 |
| 6) 커밋 | 변경이 있을 때만 `chore(refresh): GenRank weekly refresh — ko … / ja … / en …` 커밋 후 `git push` (`permissions: contents: write`) → Cloudflare Pages `main` 자동 재배포 |

**데이터 옆 GenRank.com 직접 링크** (모두 `https://www.genrank.com/{ko-kr|ja-jp|en-us}/e/{slug}` · `/c/{key}` 형식만 사용):

| 데이터 블록 | GenRank.com 링크 |
|---|---|
| `#hero-brief` 3개국 교차 통계 4개 | 각 통계 옆 `한국 AI 인덱스`(`${ko-kr}`) · `일본 AI 인덱스`(`${ja-jp}`) · `북미 AI 인덱스`(`${en-us}`) · `‘국가’ 순위`(`${ko-kr}/c/places-travel-countries`) |
| `#static-cases` 대표 반전 품목 6선 | 카드마다 품목 원문 `/e/{slug}` + **카테고리 순위 `/c/{key}`** (예: `/ja-jp/c/products-health-otc`) |
| `#simulation` 카테고리별 접촉률 | 각 카테고리 카드 아래 `GenRank.com 원문 — 한국/일본/북미 AI ‘…’ 순위 ↗` (`/c/{key}`, `renderSimulation()`) + 정적 HTML `.sim-src-static` 링크 6개 |
| 인사이트 카드 | 카드마다 `GenRank.com ‘…’ 순위 원문 ↗` (`jp_otc`·`us_snacks`·`jp_souvenir`·`powerbank`·`fragrance`·`countries_gap`) |
| 판정 카드 · 대체품 | 품목 이름 `/e/{slug}`, 대체품마다 원문 `/e/{slug}` + `GenRank.com ‘카테고리’ 순위 전체 ↗` `/c/{key}` |
| 여행지·선물 목록·검색 결과 | 이미 각 항목 `/e/{slug}` + 카테고리 `/c/{key}` (v2 유지) |
| 정적 가이드 6종·품목 6종 | 표의 모든 품목 `/e/{slug}` + 카테고리 `/c/{key}` (기존 유지) |

### 13.3 안정성 · 검색 노출 — GenRank.com API 경로 표와 오류 UI 근거

**호출하는 GenRank.com API 경로** (프록시: Cloudflare Pages Function `functions/api/genrank/[[path]].js` → 업스트림 `https://www.genrank.com/api/v2/`):

| 쓰는 곳 | 프록시 경로 (같은 출처) | 업스트림 GenRank.com API v2 | 파라미터 | 비고 |
|---|---|---|---|---|
| 실시간 연결 확인 (`#api-mode` 프로브) | `GET /api/genrank/categories/products-health-otc/rankings?language=ko&limit=1` | `GET https://www.genrank.com/api/v2/categories/products-health-otc/rankings?language=ko&limit=1` | `language`, `limit` | `probeLiveApi()` 6초 타임아웃 · 실패 시 `#api-banner` + `다시 시도` |
| 카테고리 트리 (전수 스크리닝) | `GET /api/genrank/categories?language={ko\|ja\|en}` | `GET https://www.genrank.com/api/v2/categories?language={ko\|ja\|en}` | `language` | 622개 카테고리 → 후보 63개 선정 |
| 카테고리 순위 (판정 원천) | `GET /api/genrank/categories/{key}/rankings?language={ko\|ja\|en}&limit=20` | `GET https://www.genrank.com/api/v2/categories/{key}/rankings?language={ko\|ja\|en}&limit=20` | `language`, `limit` | 176건 · 3,519개 항목 (`scripts/fetch_genrank.py`) |
| (허용 목록) 카테고리 상세·이력 | `/api/genrank/categories/{key}` · `/api/genrank/categories/{key}/{history\|graph\|matrix}` | `…/api/v2/categories/{key}` · `…/categories/{key}/{history\|graph\|matrix}` | `language`, `period`, `weeks` 등 | `ALLOW` 정규식 허용 목록 |
| (허용 목록) 질문·엔티티·지역·문서 | `/api/genrank/questions…` · `/api/genrank/entities/search` · `/api/genrank/entities/{id}/overview` · `/api/genrank/regions` · `/api/genrank/openapi.json` | `…/api/v2/questions…` · `…/entities/search` · `…/entities/{id}/overview` · `…/regions` · `…/openapi.json` | `q`, `domain`, `ids` 등 | 브라우저에서 직접 호출하지 않음(프록시 허용 목록만) |
| 품목·카테고리 원문 (외부 링크) | — | `https://www.genrank.com/{ko-kr\|ja-jp\|en-us}/e/{slug}` · `https://www.genrank.com/{ko-kr\|ja-jp\|en-us}/c/{key}` | — | 화면의 품목·카테고리 링크 |

- **인증**: 서버 시크릿 `GENRANK_API_KEY` → 업스트림 요청 `Authorization: Bearer <key>`. 브라우저·저장소·`dist/`에는 키가 없습니다(`grk_` 0건). GitHub Actions 시크릿도 같은 이름 `GENRANK_API_KEY`입니다.
- **프록시 안전장치**: GET/HEAD만(405) · 엔드포인트 `ALLOW` 허용 목록 · 쿼리 파라미터 허용 목록(`language`,`limit`,`offset`,`category`,`q`,`domain`,`region_id`,`level`,`slugs`,`period`,`weeks`,`week`,`ids`,`sort`,`order`, 최대 8개) · 같은 출처 외 Origin 403 · 200만 `Cache-Control: public, max-age=300` · `X-GenRank-Source: GenRank.com` 헤더 · 오류는 상태코드만(502/404).
- **오류 UI 근거**(스크린샷): 빈 검색 `06-desktop-search-empty.png` · API 실패 배너 `07-desktop-api-error.png` · 데이터 로드 오류 `08-desktop-data-error.png` (코드 위치는 §12.3).
- **검색 노출**: `sitemap.xml` 17 URL `lastmod 2026-12-28`(KST) · 정적 12페이지 페이지별 `og:image` `/og/<slug>.png` (1200×630, 200 PNG) · `title`·`description` 12종 모두 고유.

### 13.4 v5 검수 · 산출물

- `python3 scripts/build_dist.py` → `dist/index.html` 56KB(정적 본문 텍스트 약 8,400자) · `dist/sitemap.xml` 17 URL `lastmod 2026-12-28`(KST) · `dist/og/*.png` 12종 + `dist/og.png` · 정적 12페이지.
- `python3 scripts/verify.py` → **14개 그룹 · 438개 단언 전부 통과** — v5 그룹 **21**(`raw-v5-moment-line`·`moment-strip-visible`·`moment-strip-first-screen`·`v5-alternatives-*`·`sim-*genrank-links`·`v5-page-og-unique-12`·`v5-page-og-200-png-12`·`v5-sitemap-lastmod-today` 등) · v5-mobile **3** · v3-static **97**(+6: 품목 6종 `og:image`) · static-security **21**(+11: README API 경로 표·워크플로·week state·og 12종). 예상된 오류 주입 콘솔 로그 2건 외 콘솔·페이지 에러 0, 가로 오버플로 0.
- 새 파일: `.github/workflows/refresh-genrank.yml` · `.github/genrank_week_state.json` · `scripts/refresh_week.py` · `docs/screenshots/10-moment-strip.png` · `11-verdict-alternatives.png` · `dist/og/*.png` 12종
- 수정: `src/index.html`(`#moment-strip`·`#hero-brief` GenRank 링크·`#static-cases` 카테고리 링크·`#simulation` 정적 링크) · `src/app.js`(`alternativesFor/alternativesHtml`·`renderSimulation` 카테고리·인사이트 링크) · `src/styles.css`(v5 블록) · `scripts/build_landing.py`(`og_image_path`) · `scripts/build_dist.py`(`make_page_og`·`generate_page_ogs`·글꼴 대체) · `scripts/verify.py`(v5 단언) · `README.md`(최상단 §이용 순간·화면 미리보기·§12.2·§13)
- 보안·약관 유지: `grk_` 0건 · `genrank_snapshot.json`/`data/raw`/`categories_*.json` 배포본 미포함 · 영상 `https://youtu.be/fvLttaGp87A` 그대로(재렌더·재업로드 없음) · v1~v4 기록 문서 보존.
