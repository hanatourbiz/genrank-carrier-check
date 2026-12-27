#!/usr/bin/env python3
"""주제별 정적 가이드 랜딩 페이지 6종을 생성한다(검색 노출·공유용).

- build_dist.py 가 호출해 dist/ 아래에 아래 경로로 쓴다.
  /ja/otc/index.html        일본 상비약 한국 입국 반입 체크 — 4/20 제한
  /ja/gifts/index.html      일본 선물 먹거리 검역 반입 체크 — 6/20 접촉
  /en/snacks/index.html     북미 스낵·육포 반입 체크 — 3/20 접촉
  /ko/powerbank/index.html  보조배터리·파워스테이션 기내 반입 체크 — 10/54 제한
  /ko/liquor/index.html     해외 주류·향수 면세 한도 계산 — 2025.3 개정 반영
  /compare/index.html       한·일·북미 3개국 AI 추천 여행지 교차 비교
- 각 페이지는 app.js 없이도 본문(핵심 표·요약·FAQ)을 크롤러가 읽는다.
  고유 <title>·description·canonical·og:*·JSON-LD(WebPage/Breadcrumb/FAQ/ItemList)를 갖추고
  메인 앱 딥링크(/?country=...&cat=...)와 서로 연결된다.
"""
from __future__ import annotations

import html
import json
import os
from urllib.parse import quote

SITE = "https://genrank-carrier-check.pages.dev"
GENRANK = "https://www.genrank.com"


def og_image_path(path: str) -> str:
    """페이지별 전용 공유 그림 경로 — /item/pabron-s-gold-w/ → /og/item-pabron-s-gold-w.png (build_dist.py 가 생성)."""
    slug = path.strip("/").replace("/", "-")
    return f"/og/{slug}.png"
LANG_PREFIX = {"ko": "ko-kr", "ja": "ja-jp", "en": "en-us"}
LANG_LABEL = {"ko": "한국 AI", "ja": "일본 AI", "en": "북미 AI"}

GUIDES = [
    ("/ja/otc/", "일본 상비약 한국 입국 반입 체크"),
    ("/ja/gifts/", "일본 선물 먹거리 검역 반입 체크"),
    ("/en/snacks/", "북미 스낵·육포 반입 체크"),
    ("/ko/powerbank/", "보조배터리·파워스테이션 기내 반입 체크"),
    ("/ko/liquor/", "해외 주류·향수 면세 한도 계산"),
    ("/compare/", "한·일·북미 3개국 AI 추천 여행지 교차 비교"),
]

# ── v3: 대표 반전 품목 정적 페이지(/item/{slug}/) — 품목별 고유 주소·검색 노출 보강 ──
# (path, lang, category key, rank in category, short label, ko gloss, anchor id on main page)
REVERSAL_ITEMS = [
    {"path": "/item/pabron-s-gold-w/", "lang": "ja", "key": "products-health-otc", "rank": 9,
     "short": "パブロンSゴールドW", "gloss": "파브론 S 골드 W — 일본 감기약", "anchor": "case-pabron"},
    {"path": "/item/idatenokura/", "lang": "ja", "key": "products-food-souvenirs", "rank": 6,
     "short": "伊達のくら", "gloss": "다테노쿠라 — 육류·모츠나베 선물 브랜드(브랜드 단독)", "anchor": "case-idatenokura"},
    {"path": "/item/matsusakagyu/", "lang": "ja", "key": "products-food-souvenirs", "rank": 13,
     "short": "松阪牛", "gloss": "마쓰사카 소고기", "anchor": "case-matsusakagyu"},
    {"path": "/item/anker-nano-power-bank-10000/", "lang": "ja", "key": "products-electronics-power", "rank": 2,
     "short": "Anker Nano Power Bank", "gloss": "앙커 나노 보조배터리 10,000mAh 45W", "anchor": "case-anker"},
    {"path": "/item/jack-links/", "lang": "en", "key": "products-food-snacks", "rank": 7,
     "short": "Jack Link’s", "gloss": "잭링크스 육포·육가공 스틱", "anchor": "case-jack-links"},
    {"path": "/item/jackery-explorer-1000-v2/", "lang": "en", "key": "products-electronics-power", "rank": 12,
     "short": "Jackery Explorer 1000 v2", "gloss": "재커리 익스플로러 1000 v2 — 휴대용 파워스테이션", "anchor": "case-jackery"},
]

CATEGORY_LANDING = {
    "products-health-otc": ("/ja/otc/", "일본 상비약 한국 입국 반입 체크"),
    "products-food-souvenirs": ("/ja/gifts/", "일본 선물 먹거리 검역 반입 체크"),
    "products-food-snacks": ("/en/snacks/", "북미 스낵·육포 반입 체크"),
    "products-electronics-power": ("/ko/powerbank/", "보조배터리·파워스테이션 기내 반입 체크"),
    "products-food-wine": ("/ko/liquor/", "해외 주류·향수 면세 한도 계산"),
    "products-food-spirits": ("/ko/liquor/", "해외 주류·향수 면세 한도 계산"),
    "products-beauty-fragrance": ("/ko/liquor/", "해외 주류·향수 면세 한도 계산"),
}

PLACEMENT_KO = {
    "기내(위탁불가)": "기내 전용 · 위탁 불가",
    "기내": "기내 권장",
    "위탁": "위탁(캐리어)",
    "반입불가": "반입 불가",
    "": "기내·위탁 가능",
    "-": "기내·위탁 가능",
}

JA_GLOSS = {
    "シガール": "얇게 구운 버터 쿠키",
    "ドゥーブルフロマージュ": "두 겹 치즈 케이크",
    "小形羊羹": "작은 양갱",
    "ゴディバ チョコレートロールケーキ": "고디바 초콜릿 롤케이크",
    "プティ サンク デリス（ヨックモック）": "쁘띠 생크 데리스(쿠키)",
    "伊達のくら": "다테노쿠라 — 육류·모츠나베 전문 브랜드(브랜드 단독)",
    "栗りん「栗きんとん〈琥珀〉」": "구리린 — 밤 경단 과자 〈호박〉",
    "伊達のくら 国産牛もつ鍋セット ホルモン鍋 選べるスープ ちゃんぽん麺付き": "다테노쿠라 국산 소 모츠나베(곱창전골) 세트",
    "足立音衛門 和栗のモンブラン": "아다치 오네몬 — 일본 밤 몽블랑",
    "CACIORI 熟成バスクチーズケーキ": "CACIORI 숙성 바스크 치즈케이크",
    "レマン": "르망(선물 과자 브랜드)",
    "宇治抹茶パフェアイスバー": "우지 말차 파르페 아이스바",
    "松阪牛": "마쓰사카 소고기",
    "ビエ オゥ ショコラオレ": "비에 오 쇼콜라 오레(초콜릿 과자)",
    "パリトロ・スイート4個入": "파리트로 스위트 4개입",
    "花椿ビスケット": "하나츠바키 비스킷",
    "銀座フルーツクーヘン": "긴자 프루츠 쿠헨(과일 바움쿠헨)",
    "うなぎ工房": "우나기 공방(장어 가공품)",
    "タルト・フリュイ・アソートL（秋冬）": "타르트 프뤼 아소르 L(가을·겨울)",
}


def e(s) -> str:
    return html.escape(str(s), quote=True)


def pct(x) -> str:
    if x is None:
        return "—"
    return (f"{x * 100:.1f}".rstrip("0").rstrip(".")) + "%"


def entity_url(lang: str, slug: str) -> str:
    return f"{GENRANK}/{LANG_PREFIX[lang]}/e/{quote(str(slug or ''), safe='')}"


def cat_url(lang: str, key: str) -> str:
    return f"{GENRANK}/{LANG_PREFIX[lang]}/c/{quote(key)}"


def badge(verdict: str, label: str) -> str:
    return f'<span class="verdict-badge v-{e(verdict)}">{e(label)}</span>'


def table(caption: str, rows: list[dict], show_lang: bool = False, show_reason: bool = True) -> str:
    head = "<tr>"
    head += '<th scope="col">순위</th>'
    if show_lang:
        head += '<th scope="col">AI 인덱스</th>'
    head += '<th scope="col">품목</th><th scope="col">판정</th>'
    if show_reason:
        head += '<th scope="col">이유·기준</th>'
    head += "</tr>"
    body = []
    for r in rows:
        cls = ""
        if r.get("verdict") == "PROHIBITED":
            cls = "row-bad"
        elif r.get("verdict") == "CAUTION":
            cls = "row-warn"
        name = f'<a href="{e(r["url"])}" target="_blank" rel="noopener">{e(r["name"])}</a>'
        if r.get("gloss"):
            name += f'<div class="lt-reason">{e(r["gloss"])}</div>'
        tds = f'<td class="lt-rank">{e(r.get("rank", ""))}</td>'
        if show_lang:
            tds += f'<td class="lt-lang">{e(LANG_LABEL.get(r.get("lang"), r.get("lang", "")))}</td>'
        tds += f'<td class="lt-name">{name}</td>'
        tds += f'<td>{badge(r.get("verdict", ""), r.get("vlabel", ""))}</td>'
        if show_reason:
            tds += f'<td class="lt-reason">{e(r.get("label", ""))} — {e(r.get("reason", ""))}</td>'
        body.append(f'<tr class="{cls}">{tds}</tr>')
    return (
        '<div class="landing-table-wrap"><table class="landing-table">'
        f'<caption>{e(caption)}</caption>'
        f'<thead>{head}</thead><tbody>{"".join(body)}</tbody></table></div>'
    )


def rows_from_cat(sim: dict, cat: dict, lang: str, limit: int = 20) -> list[dict]:
    b = cat["byLang"].get(lang) or {}
    vlabels = sim.get("verdictLabels", {})
    out = []
    for it in (b.get("items") or [])[:limit]:
        out.append({
            "rank": it["rank"], "name": it["name"], "slug": it.get("slug", ""), "lang": lang,
            "verdict": it.get("verdict", ""), "vlabel": vlabels.get(it.get("verdict", ""), it.get("verdict", "")),
            "label": it.get("label", ""), "reason": it.get("reason", ""),
            "url": entity_url(lang, it.get("slug", "")),
            "gloss": JA_GLOSS.get(it["name"], "") if lang == "ja" else "",
        })
    return out


def stats_html(stats: list[tuple[str, str, bool]]) -> str:
    cells = "".join(
        f'<div class="{"hot" if hot else ""}"><b>{e(v)}</b><span>{e(t)}</span></div>'
        for v, t, hot in stats
    )
    return f'<div class="landing-stats">{cells}</div>'


def faq_html(faqs: list[tuple[str, str]]) -> str:
    return '<div class="landing-faq">' + "".join(
        f'<details><summary>{e(q)}</summary><p>{e(a)}</p></details>' for q, a in faqs
    ) + "</div>"


def related_html(current: str, extra_deeplink: tuple[str, str] | None = None) -> str:
    links = []
    if extra_deeplink:
        href, lbl = extra_deeplink
        links.append(f'<a href="{e(href)}">{e(lbl)}</a>')
    for href, lbl in GUIDES:
        if href != current:
            links.append(f'<a href="{href}">{e(lbl)}</a>')
    links.append('<a href="/">귀국 캐리어 판독기 메인 앱</a>')
    return '<div class="landing-related">' + "".join(links) + "</div>"


def ld_json(path: str, name: str, desc: str, crumbs: list[tuple[str, str]],
            faqs: list[tuple[str, str]], item_list: tuple[str, list[tuple[str, str]]] | None = None) -> str:
    graph = [
        {
            "@type": "WebPage",
            "@id": SITE + path,
            "url": SITE + path,
            "name": name,
            "description": desc,
            "inLanguage": "ko",
            "isPartOf": {"@type": "WebSite", "url": SITE + "/", "name": "귀국 캐리어 판독기"},
            "about": {"@type": "Dataset", "name": "GenRank.com AI 추천 순위", "url": GENRANK},
            "citation": "GenRank.com (https://www.genrank.com)",
        },
        {
            "@type": "BreadcrumbList",
            "itemListElement": [
                {"@type": "ListItem", "position": i + 1, "name": nm, "item": u}
                for i, (nm, u) in enumerate(crumbs)
            ],
        },
        {
            "@type": "FAQPage",
            "mainEntity": [
                {"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}}
                for q, a in faqs
            ],
        },
    ]
    if item_list:
        lname, items = item_list
        graph.append({
            "@type": "ItemList",
            "name": lname,
            "numberOfItems": len(items),
            "itemListElement": [
                {"@type": "ListItem", "position": i + 1, "name": nm, "url": u}
                for i, (nm, u) in enumerate(items)
            ],
        })
    return json.dumps({"@context": "https://schema.org", "@graph": graph}, ensure_ascii=False)


def page_shell(*, path: str, title: str, desc: str, crumb_current: str, h1: str, kicker: str,
               lead: str, body: str, faqs: list[tuple[str, str]], ld_items: tuple[str, list[tuple[str, str]]] | None,
               deeplink: str, deeplink_label: str, current: str,
               crumb_mid: tuple[str, str] | None = None) -> str:
    mid = crumb_mid or ("주제별 가이드", SITE + "/#guides")
    crumbs = [("귀국 캐리어 판독기", SITE + "/"), mid, (crumb_current, SITE + path)]
    ld = ld_json(path, title, desc, crumbs, faqs, ld_items)
    faq_section = f"""
    <section class="landing-section" id="faq">
      <h2>자주 묻는 질문</h2>
      {faq_html(faqs)}
    </section>"""
    return f"""<!doctype html>
<html lang="ko">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>{e(title)}</title>
  <meta name="description" content="{e(desc)}">
  <meta name="robots" content="index,follow,max-image-preview:large">
  <link rel="canonical" href="{SITE}{path}">
  <meta property="og:type" content="article">
  <meta property="og:site_name" content="귀국 캐리어 판독기">
  <meta property="og:title" content="{e(title)}">
  <meta property="og:description" content="{e(desc)}">
  <meta property="og:url" content="{SITE}{path}">
  <meta property="og:image" content="{SITE}{og_image_path(path)}">
  <meta property="og:image:width" content="1200">
  <meta property="og:image:height" content="630">
  <meta property="og:image:alt" content="{e(title)}">
  <meta property="og:locale" content="ko_KR">
  <meta name="twitter:card" content="summary_large_image">
  <meta name="twitter:title" content="{e(title)}">
  <meta name="twitter:description" content="{e(desc)}">
  <meta name="twitter:image" content="{SITE}{og_image_path(path)}">
  <meta name="theme-color" content="#f3ede1">
  <link rel="icon" href="data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 64 64'%3E%3Crect width='64' height='64' rx='12' fill='%2316233a'/%3E%3Ctext x='32' y='42' text-anchor='middle' font-size='28' font-family='Georgia,serif' font-weight='700' fill='%23fbf7ee'%3E%E2%9C%88%3C/text%3E%3C/svg%3E">
  <link rel="stylesheet" href="/styles.css">
  <script type="application/ld+json">
  {ld}
  </script>
</head>
<body class="landing">
  <header class="landing-head">
    <div class="wrap header-inner">
      <a class="brand" href="/" aria-label="귀국 캐리어 판독기 홈">
        <span class="brand-stamp" aria-hidden="true">ICN</span>
        <span class="brand-text"><strong>귀국 캐리어 판독기</strong><small>GENRANK.COM 3개국 AI 추천 × 한국 입국 규정</small></span>
      </a>
      <a class="source-chip" href="{GENRANK}/ko-kr" target="_blank" rel="noopener" style="margin-left:auto">출처: GenRank.com</a>
    </div>
  </header>
  <main class="wrap">
    <nav class="landing-crumbs" aria-label="breadcrumb"><a href="/">홈</a> › <a href="{e(mid[1].replace(SITE, ''))}">{e(mid[0])}</a> › <span>{e(crumb_current)}</span></nav>
    <section class="landing-hero">
      <p class="kicker"><span class="kicker-line"></span> {e(kicker)}</p>
      <h1>{h1}</h1>
      <p class="lead">{lead}</p>
    </section>
    {body}
    <div class="landing-cta">
      <a class="btn btn-ink" href="{e(deeplink)}">{e(deeplink_label)} →</a>
      <span class="cta-note">메인 앱에서 내 캐리어에 담아 바로 판정·체크리스트·면세 잔액을 확인하세요.</span>
    </div>
    {faq_section}
    <section class="landing-section">
      <h2>함께 보기</h2>
      {related_html(current, (deeplink, "메인 앱에서 바로 판독하기"))}
    </section>
  </main>
  <footer class="landing-foot">
    <div class="wrap">
      <p><strong>귀국 캐리어 판독기</strong> — GenRank.com 3개국(한국·일본·북미) AI 추천 여행지·귀국 선물 전수 교차 분석 × 한국 입국 세관·검역·기내 반입 규정.</p>
      <p>데이터: GenRank.com API v2 (한국 week_start 2026-12-20 · 일본·북미 week_start 2026-11-29 — 측정 주차가 달라 동일 시점 비교가 아닙니다) · 규정 확인 2026-12-24 (관세청·농림축산검역본부·국토교통부·인천국제공항·식품의약품안전처·법제처 공개 자료).</p>
      <p>GenRank.com 데이터 이용 약관(Terms of Service §3)에 따라 출처를 “Source: GenRank.com”으로 표시합니다. 순위·점수는 GenRank.com 데이터이며, 입국 규정 판정과 시뮬레이션 수치는 이 앱이 자체 규칙으로 재가공한 결과로 GenRank.com의 공식 결과가 아닙니다. 이 앱은 GenRank.com의 공식 제휴·보증을 받는 서비스가 아닙니다.</p>
      <p>참고용 판정이며 최종 통관·검역 판단은 세관·검역관의 것입니다. 관세청 콜센터 125 · 인천공항 세관 T1 032-722-4422 / T2 032-723-5119.</p>
    </div>
  </footer>
</body>
</html>
"""


def build_pages(sim: dict, rules: dict, out_dir: str) -> list[str]:
    """dist/ 아래에 6개 랜딩 페이지를 쓰고 경로 목록을 돌려준다."""
    cats = {c["key"]: c for c in sim["categories"]}
    dest = {d["key"]: d for d in sim["destinationGap"]}
    p = sim["summary"]["products"]
    placements = sim["summary"].get("placements", {})
    cabin = placements.get("기내(위탁불가)", 0)

    written = []

    def write(path: str, html_text: str) -> None:
        d = os.path.join(out_dir, path.strip("/"))
        os.makedirs(d, exist_ok=True)
        with open(os.path.join(d, "index.html"), "w", encoding="utf-8") as f:
            f.write(html_text)
        written.append(path)

    # ── 1. /ja/otc/ — 일본 상비약 한국 입국 반입 체크 ────────────────────────
    otc = cats["products-health-otc"]
    ja_otc = rows_from_cat(sim, otc, "ja")
    blocked = [r for r in ja_otc if r["verdict"] == "PROHIBITED"]
    caution = [r for r in ja_otc if r["verdict"] == "CAUTION"]
    blocked_names = ", ".join(r["name"] for r in blocked)
    faqs = [
        ("일본 상비약 중 한국에 못 가져가는 것은 무엇인가요?",
         f"제품명이 아니라 성분 기준입니다. 일본 AI가 추천한 상비약 Top20 중 {len(blocked)}개(20%)가 반입 제한 성분을 함유합니다: {blocked_names}. "
         "파브론S골드W는 디히드로코데인, 신루루A골드DXα는 덱스트로메토르판, 이브A·이브퀵DX는 알릴이소프로필아세틸우레아 성분입니다."),
        ("상비약은 몇 개까지 들여올 수 있나요?",
         "자가사용 의약품은 총 6병(6병 초과 시 의약품 용법상 3개월 복용량)까지입니다. 2026-11-12부터 해외에서 정상 의료체계로 처방·구매한 의약품도 허용되지만, "
         "마약류 성분(향정신성의약품 등) 의약품은 제외입니다. 면세 $800 한도에 합산됩니다."),
        ("왜 제품명이 아니라 성분표를 확인해야 하나요?",
         "같은 제품명이라도 제조·개정 시점에 따라 성분이 달라질 수 있고, 시리즈 일부만 제한 성분을 함유하는 경우가 있습니다(예: 루루아타크 시리즈는 디히드로코데인 함유). "
         "구매 전 첨부문서의 성분표를 직접 확인하세요."),
        ("성분 제한 의약품을 신고 없이 가져가면 어떻게 되나요?",
         "통관 보류·반송 등 불이익이 있을 수 있고, 마약류 성분은 별도 요건(식약처 승인 등) 대상으로 소량·자가용도도 허용되지 않습니다. "
         "최종 판단은 세관·검역관의 것이며 관세청 125에 확인할 수 있습니다."),
    ]
    body = f"""
    {stats_html([
        ("20", "일본 AI 추천 상비약 Top20", False),
        (f"{len(blocked)} (20%)", "반입 제한 성분 함유 (반입금지)", True),
        (f"{len(caution)}", "의약품 6병·3개월 주의", False),
        ("6병 / 3개월", "자가사용 의약품 기준", False),
    ])}
    <section class="landing-section" id="table">
      <h2>일본 AI 추천 상비약 Top20 — 한국 입국 판정</h2>
      {table("일본(ja) 인덱스 · week_start 2026-11-29 · GenRank.com · 상위 20개 품목 판정 (빨간 행 = 반입금지·성분 제한, 노란 행 = 주의·조건부)", ja_otc)}
      <p class="micro-note">출처: GenRank.com — 각 품목 이름을 누르면 GenRank.com 원문 페이지로 이동합니다. 판정은 카테고리 성격·성분·품목명 단서 기반 규칙 엔진의 참고 결과입니다.</p>
    </section>
    <section class="landing-section" id="rules">
      <h2>규정 요약 — 의약품 반입 기준</h2>
      <div class="card">
        <ul class="diff-facts">
          <li><b>자가사용 의약품</b>: 총 6병(6병 초과 시 용법상 3개월 복용량) · 면세 $800 합산</li>
          <li><b>마약류 성분 제외</b>: 향정신성의약품 등 마약류 성분 의약품은 소량·자가용도 불허(별도 요건)</li>
          <li><b>반입 제한 성분</b>: 디히드로코데인(파브론S골드W) · 덱스트로메토르판(신루루A골드DXα) · 알릴이소프로필아세틸우레아(이브A·이브퀵DX) 등</li>
          <li><b>2026-11-12 시행</b>: 정상 처방·구매 의약품도 6병·3개월 범위에서 개인 휴대 반입 허용</li>
          <li><b>성분 확인</b>: 제조사 첨부문서·PMDA 성분표 기준(대정제약·에스에스제약·다이이치산쿄)</li>
        </ul>
      </div>
    </section>"""
    write("/ja/otc/", page_shell(
        path="/ja/otc/",
        title="일본 상비약 한국 입국 반입 체크 — 상비약 Top20 중 4개 반입 제한 성분 | 귀국 캐리어 판독기",
        desc="일본 AI가 추천한 상비약 Top20 중 4개(20%)는 한국 반입이 제한되는 성분(디히드로코데인·덱스트로메토르판·알릴이소프로필아세틸우레아)을 함유합니다. 파브론S골드W·신루루A골드DXα·이브A·이브퀵DX 등 20개 품목 전체 판정과 의약품 6병·3개월 기준.",
        crumb_current="일본 상비약 한국 입국 반입 체크",
        h1='일본 상비약 한국 입국 반입 체크 — <em>Top20 중 4개</em>가 반입 제한 성분',
        kicker="GENRANK.COM 일본 AI 추천 × 식약처·관세청 의약품 반입 기준",
        lead='일본 드럭스토어에서 사 온 상비약, 그대로 귀국 캐리어에 넣어도 될까요? GenRank.com 일본 AI 추천 상비약 Top20을 식약처·관세청 규정으로 판정한 결과 '
             f'<strong>{len(blocked)}개(20%)가 반입 제한 성분</strong>을 함유한 반입금지 품목이고, 나머지 {len(caution)}개는 의약품 6병·3개월 주의 품목입니다.',
        body=body, faqs=faqs,
        ld_items=("일본 AI 추천 상비약 Top20 한국 입국 판정", [(r["name"], r["url"]) for r in ja_otc]),
        deeplink="/?country=ja&cat=products-health-otc", deeplink_label="일본 상비약 카테고리를 앱에서 바로 판독하기",
        current="/ja/otc/",
    ))

    # ── 2. /ja/gifts/ — 일본 선물 먹거리 검역 반입 체크 ─────────────────────
    souv = cats["products-food-souvenirs"]
    ja_sv = rows_from_cat(sim, souv, "ja")
    sv_block = [r for r in ja_sv if r["verdict"] == "PROHIBITED"]
    sv_caution = [r for r in ja_sv if r["verdict"] == "CAUTION"]
    sv_pass = [r for r in ja_sv if r["verdict"] == "PASS"]
    sv_touch = len(sv_block) + len(sv_caution)
    faqs = [
        ("일본 선물 먹거리 중 반입이 금지되는 것은?",
         f"육류·육가공품은 수출국 정부 검역증명서 없이는 반입이 금지됩니다. Top20 중 {', '.join(r['name'] for r in sv_block)}가 반입금지(검역)입니다. "
         "신고하지 않고 적발되면 최고 1,000만 원 과태료가 부과됩니다."),
        ("치즈케이크·버터 쿠키 같은 유가공품도 검역 신고 대상인가요?",
         "우유·치즈·버터·아이스크림 등 유가공품은 검역 신고 대상입니다. 상업적으로 제조·살균·발효해 미개봉 5kg 이하인 경우 검역 후 반입 가능합니다. "
         f"Top20 중 {len([r for r in sv_caution if '유가공' in r['label'] or '유제품' in r['label']])}개가 이 계열(예: ドゥーブルフロマージュ·CACIORI 바스크 치즈케이크)입니다."),
        ("‘伊達のくら’는 왜 ‘주의·확인’인가요?",
         "伊達のくら는 브랜드명 단독으로 올라 육류·모츠나베 제품일 가능성이 있어 통과로 처리하지 않고 주의·확인으로 남겼습니다. "
         "같은 브랜드의 伊達のくら 国産牛もつ鍋セット와 松阪牛는 반입금지(검역)입니다."),
        ("가공 선물식품은 모두 통과인가요?",
         f"가열·조제 가공식품(쿠키·양갱·초콜릿 롤케이크 등)은 이번 Top20에서 {len(sv_pass)}개가 통과로 판정됐습니다. 다만 육류 성분이 들어간 가공품은 검역 대상이므로 성분표를 확인하세요."),
    ]
    body = f"""
    {stats_html([
        ("20", "일본 AI 추천 선물 먹거리 Top20", False),
        (f"{sv_touch} (30%)", "검역·확인 대상 (규정 접촉)", True),
        (f"{len(sv_block)}", "육류·육가공품 검역 반입금지", True),
        (f"{len(sv_caution)}", "유가공품·성분 확인 주의", False),
    ])}
    <section class="landing-section" id="table">
      <h2>일본 AI 추천 선물 먹거리 Top20 — 한국 입국 검역 판정</h2>
      {table("일본(ja) 인덱스 · week_start 2026-11-29 · GenRank.com · 상위 20개 품목 판정 (빨간 행 = 반입금지·검역, 노란 행 = 주의·조건부)", ja_sv)}
      <p class="micro-note">출처: GenRank.com — 각 품목 이름을 누르면 GenRank.com 원문 페이지로 이동합니다.</p>
    </section>
    <section class="landing-section" id="rules">
      <h2>규정 요약 — 동물·식물 검역 기준</h2>
      <div class="card">
        <ul class="diff-facts">
          <li><b>육류·육가공품</b>: 수출국 정부 검역증명서 없으면 반입 금지 · 미신고 적발 시 최고 1,000만 원 과태료</li>
          <li><b>유가공품</b>: 검역 신고 대상 — 상업적 제조·살균·발효·미개봉 5kg 이하이면 검역 후 반입 가능</li>
          <li><b>생과실·열매채소</b>: 원칙적으로 반입 금지(가열·조제 가공식물류는 검사 대상 아님)</li>
          <li><b>자진신고</b>: 반입 금지 축산물을 자진신고하면 과태료 없이 폐기·반송</li>
          <li><b>공식</b>: 농림축산검역본부 qia.go.kr · 인천공항 세관 T1 032-722-4422 / T2 032-723-5119</li>
        </ul>
      </div>
    </section>"""
    write("/ja/gifts/", page_shell(
        path="/ja/gifts/",
        title="일본 선물 먹거리 검역 반입 체크 — Top20 중 6개(30%) 확인 대상 | 귀국 캐리어 판독기",
        desc="일본 AI가 추천한 선물 먹거리 Top20 중 6개(30%)가 검역·유가공품 주의 대상이고, 松阪牛·伊達のくら 国産牛もつ鍋セット 2개는 육류·육가공품으로 검역 반입금지입니다. シガール·小形羊羹 등 20개 품목 전체 판정.",
        crumb_current="일본 선물 먹거리 검역 반입 체크",
        h1='일본 선물 먹거리 검역 반입 체크 — <em>Top20 중 6개(30%)</em>가 확인 대상',
        kicker="GENRANK.COM 일본 AI 추천 × 농림축산검역본부 검역 기준",
        lead='일본 기념품숍에서 산 선물 먹거리, 검역대에서 멈출 수 있습니다. GenRank.com 일본 AI 추천 선물 먹거리 Top20 중 '
             f'<strong>{sv_touch}개(30%)가 검역·확인 대상</strong>이고, 그중 <strong>{len(sv_block)}개는 육류·육가공품으로 반입금지</strong>입니다.',
        body=body, faqs=faqs,
        ld_items=("일본 AI 추천 선물 먹거리 Top20 한국 입국 판정", [(r["name"], r["url"]) for r in ja_sv]),
        deeplink="/?country=ja&cat=products-food-souvenirs", deeplink_label="일본 선물 먹거리 카테고리를 앱에서 바로 판독하기",
        current="/ja/gifts/",
    ))

    # ── 3. /en/snacks/ — 북미 스낵·육포 반입 체크 ───────────────────────────
    snacks = cats["products-food-snacks"]
    en_sn = rows_from_cat(sim, snacks, "en")
    sn_block = [r for r in en_sn if r["verdict"] == "PROHIBITED"]
    sn_na = [r for r in en_sn if r["verdict"] == "NA"]
    sn_pass = [r for r in en_sn if r["verdict"] == "PASS"]
    faqs = [
        ("미국에서 산 육포(Jerky)는 한국에 가져올 수 있나요?",
         f"수출국 정부 검역증명서가 없으면 반입이 금지됩니다. 북미 AI 추천 스낵 Top20 중 {', '.join(r['name'] for r in sn_block)} "
         "3개가 육포·육가공 스틱으로 검역 반입금지 판정입니다. 신고하지 않고 적발되면 최고 1,000만 원 과태료입니다."),
        ("과자·팝콘·칩은 반입되나요?",
         f"가공 스낵(포테이토칩·팝콘·프로틴바 등)은 이번 Top20에서 {len(sn_pass)}개가 통과로 판정됐습니다. 다만 베이컨 등 육류 성분이 들어간 스낵은 육가공 성분 확인 대상입니다."),
        ("왜 ‘Walmart’ ‘Costco’ 같은 항목이 있나요?",
         f"GenRank.com 순위에는 판매처·인증기관·유통 채널도 올라옵니다. 판매처 이름뿐인 항목 {len(sn_na)}개는 제품 유형을 특정할 수 없어 ‘제품 아님’으로 판정에서 제외했습니다."),
        ("스낵 말고 다른 북미 건강기능식품은?",
         "건강기능식품은 자가사용 총 6병(초과 시 3개월 복용량)까지이며 면세 $800 한도에 합산됩니다. 미국 OTC 감기약(덱스트로메토르판 성분)은 반입 제한 성분으로 분류됩니다."),
    ]
    body = f"""
    {stats_html([
        ("20", "북미 AI 추천 스낵 Top20", False),
        (f"{len(sn_block)} (15%)", "육포·육가공품 검역 반입금지", True),
        (f"{len(sn_pass)}", "가공 스낵 통과", False),
        (f"{len(sn_na)}", "판매처·인증기관 (제품 아님)", False),
    ])}
    <section class="landing-section" id="table">
      <h2>북미 AI 추천 스낵 Top20 — 한국 입국 검역 판정</h2>
      {table("북미(en) 인덱스 · week_start 2026-11-29 · GenRank.com · 상위 20개 품목 판정 (빨간 행 = 반입금지·검역, 회색 = 제품 아님)", en_sn)}
      <p class="micro-note">출처: GenRank.com — 각 품목 이름을 누르면 GenRank.com 원문 페이지로 이동합니다.</p>
    </section>
    <section class="landing-section" id="rules">
      <h2>규정 요약 — 육가공품 검역 기준</h2>
      <div class="card">
        <ul class="diff-facts">
          <li><b>육류·육가공품</b>: 햄·소시지·육포·장조림·통조림 등 — 수출국 정부 검역증명서 없으면 반입 금지</li>
          <li><b>과태료</b>: 미신고 적발 시 최고 1,000만 원(일반 축산물 1회 100만 원, 아프리카돼지열병 발생국 돼지고기 제품 1회 500만 원~)</li>
          <li><b>자진신고</b>: 반입 금지 축산물을 자진신고하면 과태료 없이 폐기·반송</li>
          <li><b>가열·조제 복합조미식품</b>: 실온 유통 가능하게 가열·가공 처리된 조미료·소스류는 반입 가능</li>
          <li><b>공식</b>: 농림축산검역본부 qia.go.kr · 인천공항 세관 T1 032-722-4422 / T2 032-723-5119</li>
        </ul>
      </div>
    </section>"""
    write("/en/snacks/", page_shell(
        path="/en/snacks/",
        title="북미 스낵·육포 한국 반입 체크 — Top20 중 3개(15%) 육포 검역 반입금지 | 귀국 캐리어 판독기",
        desc="북미 AI가 추천한 스낵 Top20 중 3개(15%)는 Jack Link’s·Country Archer·Chomps 등 육포·육가공 스틱으로 검역 반입금지입니다. 판매처·인증기관 5개를 뺀 20개 품목 전체 판정과 최고 1,000만 원 과태료 기준.",
        crumb_current="북미 스낵·육포 반입 체크",
        h1='북미 스낵·육포 한국 반입 체크 — <em>Top20 중 3개(15%)</em>가 육포 검역 반입금지',
        kicker="GENRANK.COM 북미 AI 추천 × 농림축산검역본부 검역 기준",
        lead='미국·캐나다 마트에서 산 육포와 육가공 스틱은 검역대에서 걸릴 수 있습니다. GenRank.com 북미 AI 추천 스낵 Top20 중 '
             f'<strong>{len(sn_block)}개(15%)가 육포·육가공품으로 검역 반입금지</strong>이고, 판매처·인증기관 {len(sn_na)}개를 뺀 나머지는 대부분 가공 스낵으로 통과입니다.',
        body=body, faqs=faqs,
        ld_items=("북미 AI 추천 스낵 Top20 한국 입국 판정", [(r["name"], r["url"]) for r in en_sn]),
        deeplink="/?country=en&cat=products-food-snacks", deeplink_label="북미 스낵 카테고리를 앱에서 바로 판독하기",
        current="/en/snacks/",
    ))

    # ── 4. /ko/powerbank/ — 보조배터리·파워스테이션 기내 반입 체크 ──────────
    power = cats["products-electronics-power"]
    pc = power["combined"]
    pb_rows = []
    for L in ("ko", "ja", "en"):
        for r in rows_from_cat(sim, power, L):
            if r["verdict"] == "PROHIBITED":
                pb_rows.append(r)
    pb_rows.sort(key=lambda r: (r["lang"], r["rank"]))
    power_tables = "".join(
        f'<h3>{LANG_LABEL[L]} Top20</h3>' + table(
            f"{LANG_LABEL[L]}({L}) 인덱스 · week_start {'2026-12-20' if L == 'ko' else '2026-11-29'} · GenRank.com · 충전기 및 보조배터리 Top20 판정",
            rows_from_cat(sim, power, L), show_lang=False, show_reason=True)
        for L in ("ko", "ja", "en")
    )
    faqs = [
        ("보조배터리는 기내와 위탁 중 어디에 넣어야 하나요?",
         "보조배터리는 기내 휴대만 가능하고 위탁수하물은 금지입니다. 2026-04-20부터 160Wh 이하 1인 최대 2개(100Wh 초과~160Wh는 항공사 승인), "
         "160Wh 초과는 반입 불가이며 기내 사용·충전도 금지입니다."),
        ("160Wh는 mAh로 얼마인가요?",
         "Wh = mAh × V ÷ 1000(3.7V 기준)입니다. 국토교통부 환산으로 100Wh ≈ 27,000mAh, 160Wh ≈ 43,000mAh입니다. "
         "mAh 표기만 있으면 3.7V로 환산해 판정합니다."),
        ("파워스테이션(Jackery·Anker SOLIX 등)은 왜 반입 불가인가요?",
         f"대용량 파워스테이션은 160Wh를 넘어 기내·위탁 모두 반입 불가입니다. 3개국 Top20 평가 대상 {pc['rated']}개 중 "
         f"{pc['hard']}개({pct(pc['hardRate'])})가 160Wh 초과로 반입 불가 판정입니다."),
        ("충전기 어댑터도 규제 대상인가요?",
         "배터리가 없는 유선 충전기(어댑터)는 보조배터리가 아니므로 기내·위탁 모두 가능합니다. 보조배터리(배터리 내장)만 위탁 금지·개수 제한이 적용됩니다."),
    ]
    body = f"""
    {stats_html([
        (f"{pc['rated']}", "3개국 Top20 평가 대상 (보조배터리·충전기)", False),
        (f"{pc['hard']} ({pct(pc['hardRate'])})", "160Wh 초과 반입 불가", True),
        (f"{pc['collision']} ({pct(pc['collisionRate'])})", "규정 접촉 (배터리·기내 전용)", True),
        (f"{cabin}", "전체 제품 중 위탁 금지(기내 전용)", False),
    ])}
    <section class="landing-section" id="prohibited">
      <h2>160Wh 초과 — 기내·위탁 모두 반입 불가 목록</h2>
      {table("3개국(한국·일본·북미) AI 추천 Top20에서 160Wh를 넘어 반입 불가로 판정된 파워스테이션·보조배터리", pb_rows, show_lang=True)}
    </section>
    <section class="landing-section" id="rules">
      <h2>규정 요약 — 보조배터리·리튬 배터리 기내 반입 기준</h2>
      <div class="card">
        <ul class="diff-facts">
          <li><b>기내 휴대만</b>: 위탁수하물 금지 · 기내 사용·충전 금지 · 선반 보관 금지(몸/좌석 앞주머니) · 단자 절연</li>
          <li><b>용량·개수</b>: 160Wh 이하 1인 최대 2개 · 100Wh 초과~160Wh는 항공사 승인 · 160Wh 초과 반입 불가</li>
          <li><b>2026-04-20 시행</b>: 국토교통부고시 제2026-584호·국제기준에 따른 보조배터리 2개 제한</li>
          <li><b>여분·교체용 배터리</b>: 카메라 등 교체용은 100Wh 이하 1인 5개(대한항공·아시아나 기준), 160Wh 초과 불가</li>
          <li><b>공식</b>: 국토교통부 molit.go.kr · 인천국제공항 airport.kr · 항공보안365 avsec365.or.kr</li>
        </ul>
      </div>
    </section>
    <section class="landing-section" id="tables">
      <h2>3개국 AI 추천 보조배터리·충전기 Top20 전체 판정</h2>
      <p class="micro-note">측정 주차: 한국 2026-12-20 / 일본·북미 2026-11-29 — 동일 시점 비교가 아닙니다. 출처: GenRank.com</p>
      {power_tables}
    </section>"""
    write("/ko/powerbank/", page_shell(
        path="/ko/powerbank/",
        title="보조배터리·파워스테이션 기내 반입 체크 — 160Wh 초과 10/54(18.5%) 반입 불가 | 귀국 캐리어 판독기",
        desc="GenRank 3개국 AI가 추천한 보조배터리·충전기 54개 중 10개(18.5%)가 160Wh를 넘는 파워스테이션으로 기내·위탁 모두 반입 불가입니다. 2026-04-20 시행 보조배터리 2개 제한·기내 사용 금지·100Wh/160Wh 기준과 3개국 Top20 판정.",
        crumb_current="보조배터리·파워스테이션 기내 반입 체크",
        h1='보조배터리·파워스테이션 기내 반입 체크 — <em>160Wh 초과 10/54(18.5%)</em> 반입 불가',
        kicker="GENRANK.COM 3개국 AI 추천 × 국토교통부·인천국제공항 리튬 배터리 기준",
        lead='여행 가방에 넣은 보조배터리, 위탁하면 공항에서 꺼내야 하고 160Wh를 넘으면 아예 반입 불가입니다. GenRank.com 3개국 AI가 추천한 충전기·보조배터리 '
             f'<strong>{pc["rated"]}개 중 {pc["hard"]}개({pct(pc["hardRate"])})가 160Wh 초과 파워스테이션</strong>으로 반입 불가, {pc["collision"]}개({pct(pc["collisionRate"])})가 규정에 닿습니다.',
        body=body, faqs=faqs,
        ld_items=("160Wh 초과 반입 불가 파워스테이션·보조배터리", [(f"{LANG_LABEL[r['lang']]} #{r['rank']} {r['name']}", r["url"]) for r in pb_rows]),
        deeplink="/?country=ko&cat=products-electronics-power", deeplink_label="보조배터리·충전기 카테고리를 앱에서 바로 판독하기",
        current="/ko/powerbank/",
    ))

    # ── 5. /ko/liquor/ — 해외 주류·향수 면세 한도 계산 ──────────────────────
    wine, spirits, sake, frag = cats["products-food-wine"], cats["products-food-spirits"], cats["products-food-sake"], cats["products-beauty-fragrance"]
    liq_cats = [("와인", wine, "alcohol 2L·$400"), ("위스키·증류주", spirits, "alcohol 2L·$400"), ("사케", sake, "alcohol 2L·$400"), ("향수", frag, "향수 100mL")]
    liq_summary_rows = "".join(
        f"<tr><td class='lt-name'>{e(nm)}</td><td>{e(c['combined']['rated'])}개</td><td>{e(c['combined']['collision'])}개</td>"
        f"<td>{e(pct(c['combined']['collisionRate']))}</td><td>{e(rule)}</td></tr>"
        for nm, c, rule in liq_cats
    )
    liq_summary = (
        '<div class="landing-table-wrap"><table class="landing-table">'
        '<caption>3개국(한국·일본·북미) Top20 합산 · GenRank.com 카테고리 판정 · 2026-12-23 조회</caption>'
        '<thead><tr><th>카테고리</th><th>평가 품목</th><th>규정 접촉</th><th>비율</th><th>적용 한도</th></tr></thead>'
        f'<tbody>{liq_summary_rows}</tbody></table></div>'
    )
    ko_top = (
        rows_from_cat(sim, wine, "ko", 10) + rows_from_cat(sim, spirits, "ko", 10) + rows_from_cat(sim, frag, "ko", 10)
    )
    for i, r in enumerate(ko_top):
        pass  # 순위는 카테고리별 원래 순위 유지
    wine10 = rows_from_cat(sim, wine, "ko", 10)
    spirits10 = rows_from_cat(sim, spirits, "ko", 10)
    frag10 = rows_from_cat(sim, frag, "ko", 10)
    liq_tables = (
        "<h3>와인 Top10 — 한국 AI</h3>" + table("한국(ko) 인덱스 · week_start 2026-12-20 · GenRank.com · 와인 Top10 — 전부 주류 2L·$400 한도(위탁)", wine10) +
        "<h3>위스키·증류주 Top10 — 한국 AI</h3>" + table("한국(ko) 인덱스 · week_start 2026-12-20 · GenRank.com · 위스키·증류주 Top10 — 전부 주류 2L·$400 한도(위탁)", spirits10) +
        "<h3>향수 Top10 — 한국 AI</h3>" + table("한국(ko) 인덱스 · week_start 2026-12-20 · GenRank.com · 향수 Top10 — 전부 향수 100mL·기내 100mL 한도(위탁)", frag10)
    )
    faqs = [
        ("주류는 몇 병까지 면세로 들여올 수 있나요?",
         "2025-03-21 관세법 시행규칙 개정으로 ‘2병’ 병수 제한이 폐지되어, 총 용량 2L 이하이고 총 가격 US$400 이하이면 병 수와 무관하게 면세입니다. "
         "초과분은 신고·과세 대상이며 자진신고 시 관세 30%를 경감(20만 원 한도)받습니다."),
        ("향수 면세 한도는 얼마인가요?",
         "향수는 100mL(또는 100g·3.4oz) 이하가 별도 면세입니다. 초과 시 전체 가격에 과세되고, 기내 반입도 용기 100mL 이하만 가능합니다."),
        ("면세 한도($800)에 주류·향수도 포함되나요?",
         "아니요. 기본 면세 US$800은 해외(국내외 면세점 포함)에서 취득한 물품 합계 기준이고, 주류(2L·$400)·향수(100mL)·담배(200개비)는 이와 별도 면세입니다."),
        ("신고를 안 하고 적발되면 어떻게 되나요?",
         "미신고 적발 시 납부세액의 40% 가산세(2년 내 2회 이상 60%)가 부과됩니다. 자진신고 시 관세의 30%를 경감(20만 원 한도)받습니다. "
         "만 19세 미만은 주류·담배 면세가 없습니다."),
    ]
    body = f"""
    {stats_html([
        ("2L · $400", "주류 별도 면세 (2025-03-21 병수 제한 폐지)", False),
        ("100mL", "향수 별도 면세", False),
        ("$800", "기본 면세 (해외취득가격 합계)", False),
        ("30% 경감", "자진신고 시 관세 경감 (20만 원 한도)", True),
    ])}
    <section class="landing-section" id="calc">
      <h2>면세 한도 한눈에 계산하기</h2>
      <div class="landing-table-wrap"><table class="landing-table">
        <caption>한국 입국 여행자 휴대품 면세 범위 (관세법 시행규칙 제48조 · 관세청고시 제2026-16호 · 2026-12-24 확인)</caption>
        <thead><tr><th>구분</th><th>한도</th><th>비고</th></tr></thead>
        <tbody>
          <tr><td class="lt-name">기본 면세</td><td>US$800 이하</td><td>해외(국내외 면세점 포함) 취득 물품 합계 · 농림축수산물은 10만 원 이내 포함</td></tr>
          <tr><td class="lt-name">주류</td><td>총 2L · US$400 이하</td><td>2025-03-21 ‘2병 제한’ 폐지 — 병 수 무관, 용량·금액 기준 · 만 19세 미만 면세 없음</td></tr>
          <tr><td class="lt-name">향수</td><td>100mL 이하</td><td>초과 시 전체 가격 과세 · 기내 반입도 용기 100mL 이하</td></tr>
          <tr><td class="lt-name">담배</td><td>궐련 200개비</td><td>엽궐련 50개비 · 전자담배 궐련형 200개비 · 니코틴용액 20mL · 기타유형 110g · 그 밖의 담배 250g</td></tr>
          <tr><td class="lt-name">의약품·건강기능식품</td><td>총 6병</td><td>초과 시 3개월 복용량 확인 · 면세 $800에 합산</td></tr>
          <tr><td class="lt-name">보조배터리</td><td>160Wh 이하 2개</td><td>기내 휴대만 · 100Wh 초과~160Wh 항공사 승인 · 위탁 금지</td></tr>
        </tbody>
      </table></div>
      <div class="card" style="margin-top:12px">
        <h3>계산 예시</h3>
        <ul class="diff-facts">
          <li>와인 750mL × 3병 = <b>2,250mL</b> → 2L 초과 250mL는 <b>신고·과세</b> (금액도 $400 초과 여부 확인)</li>
          <li>향수 100mL 1병 = 한도 정확히 충족 · 150mL 1병 → <b>100mL 초과로 전체 가격 과세</b></li>
          <li>위스키 $60 × 3병(2,250mL) → 용량 초과·금액($180)은 이내 → 용량 초과분 과세</li>
          <li>면세점 구매분도 <b>$800 합산 대상</b> · 주류·향수·담배는 별도 한도</li>
        </ul>
      </div>
    </section>
    <section class="landing-section" id="summary">
      <h2>3개국 AI 추천 주류·향수 카테고리 판정 요약</h2>
      {liq_summary}
      <p class="micro-note">주류 4개 카테고리(와인·위스키·사케 등)와 향수는 3개국 Top20 평가 대상의 100%가 규정에 닿습니다(별도 한도 품목이기 때문). 출처: GenRank.com</p>
    </section>
    <section class="landing-section" id="tables">
      <h2>한국 AI 추천 주류·향수 Top10</h2>
      {liq_tables}
      <p class="micro-note">측정 주차: 한국(ko) week_start 2026-12-20 · 일본·북미 2026-11-29 — 동일 시점 비교가 아님. 출처: GenRank.com</p>
    </section>"""
    write("/ko/liquor/", page_shell(
        path="/ko/liquor/",
        title="해외 주류·향수 면세 한도 계산 — 주류 2L·$400, 향수 100mL (2025.3 개정) | 귀국 캐리어 판독기",
        desc="해외에서 산 주류는 총 2L·US$400 이하(2025-03-21 ‘2병 제한’ 폐지), 향수는 100mL 이하가 별도 면세입니다. GenRank 3개국 AI 추천 주류·향수 Top20 판정과 면세 $800 기본 한도, 초과 시 신고·과세·자진신고 30% 경감 기준.",
        crumb_current="해외 주류·향수 면세 한도 계산",
        h1='해외 주류·향수 면세 한도 계산 — <em>주류 2L·$400 · 향수 100mL</em> (2025.3 개정)',
        kicker="GENRANK.COM 3개국 AI 추천 × 관세법 시행규칙 제48조(2025-03-21 개정) 면세 기준",
        lead='면세점과 해외 마트에서 산 술과 향수는 기본 면세 $800과 <strong>별도 한도</strong>가 적용됩니다. 주류는 총 2L·$400 이하(2025-03-21 ‘2병 제한’ 폐지), '
             '향수는 100mL 이하가 별도 면세이고, 초과분은 자진신고 시 관세 30%를 경감받습니다.',
        body=body, faqs=faqs,
        ld_items=("한국 AI 추천 와인·위스키·향수 Top10", [(r["name"], r["url"]) for r in (wine10 + spirits10 + frag10)]),
        deeplink="/?country=ko&cat=products-food-wine#tool-calc", deeplink_label="앱 면세 한도 잔액 계산기에서 바로 계산하기",
        current="/ko/liquor/",
    ))

    # ── 6. /compare/ — 3개국 AI 추천 여행지 교차 비교 ────────────────────────
    dg = dest["places-travel-countries"]
    n = dg["normalized"]
    rc = cats["places-travel-countries"]
    top10c, top20c = n["top10Common"], n["top20Common"]
    extra20 = [x for x in top20c if x["code"] not in {y["code"] for y in top10c}]
    common_chips = "".join(
        f'<span>{e(x["label"])}<small>{e(x["names"].get("ko",""))} · {e(x["names"].get("ja",""))} · {e(x["names"].get("en",""))}</small></span>'
        for x in top10c
    )
    extra_chips = "".join(
        f'<span>{e(x["label"])}<small>{e(x["names"].get("ko",""))} · {e(x["names"].get("ja",""))} · {e(x["names"].get("en",""))}</small></span>'
        for x in extra20
    )
    cols = []
    for L in ("ko", "ja", "en"):
        b = rc["byLang"].get(L) or {}
        items = b.get("items", [])[:20]
        lis = "".join(f'<li>{e(i["name"])}</li>' for i in items[:10])
        cols.append(f'<div class="llc"><h3>{LANG_LABEL[L]} Top10 (week_start {e(b.get("week_start",""))})</h3><ol>{lis}</ol></div>')
    lang_compare = '<div class="landing-lang-compare">' + "".join(cols) + "</div>"
    pw = n.get("pairwise", {})
    pair_items = "".join(
        f'<li>{lbl}: Top10 겹침 <b>{pw.get(k + "_top10", {}).get("count", 0)}개</b> · Top20 겹침 <b>{pw.get(k + "_top20", {}).get("count", 0)}개</b></li>'
        for k, lbl in [("ko_ja", "한국·일본"), ("ko_en", "한국·북미"), ("ja_en", "일본·북미")]
    )
    # 같은 카테고리 3개국 Top3 비교
    cmp_cats = [("products-beauty-fragrance", "향수"), ("products-health-otc", "상비약"), ("products-electronics-power", "보조배터리·충전기")]
    cmp_blocks = []
    for key, label in cmp_cats:
        c = cats[key]
        rws = "".join(
            f'<tr><td class="lt-lang">{LANG_LABEL[L]}</td><td class="lt-name">'
            + "".join(f'{e(i["name"])}' + ("<br>" if j < 2 else "") for j, i in enumerate((c["byLang"].get(L) or {}).get("items", [])[:3]))
            + "</td></tr>"
            for L in ("ko", "ja", "en")
        )
        cmp_blocks.append(
            f'<h3>{e(label)} — 3개국 AI 추천 Top3</h3>'
            '<div class="landing-table-wrap"><table class="landing-table">'
            f'<caption>GenRank.com · {e(label)} 카테고리 3개국 Top3 (한국 2026-12-20 · 일본·북미 2026-11-29)</caption>'
            f'<thead><tr><th>AI 인덱스</th><th>Top3</th></tr></thead><tbody>{rws}</tbody></table></div>'
        )
    faqs = [
        ("3개국 AI가 공통으로 추천한 여행지 국가는 어디인가요?",
         f"ISO 3166-1 alpha-2 코드로 표기를 정규화해 비교한 결과, 상위 10위 공통 국가는 {', '.join(x['label'] for x in top10c)} {len(top10c)}개, "
         f"상위 20위 공통 국가는 {', '.join(x['label'] for x in top20c)} {len(top20c)}개입니다."),
        ("어떻게 비교했나요?",
         "GenRank.com API v2에서 한국(ko-kr)·일본(ja-jp)·북미(en-us) 세 인덱스의 여행지 국가 Top20을 수집해 ISO 국가코드로 정규화하고, "
         "3개국 공통 항목 수와 두 나라씩 겹침(Top10·Top20)을 계산했습니다. 일본 인덱스 14위 ‘Grab’은 국가가 아닌 서비스명이라 제외했습니다."),
        ("같은 질문인데 나라별 AI 추천이 왜 다른가요?",
         "각 언어권 AI 인덱스가 그 나라 이용자의 질문·관심을 반영하다 보니 최상위가 갈립니다. 예를 들어 ‘향수’ 카테고리 1위는 한국 Byredo Blanche, "
         "일본 SHIRO サボン オードパルファン, 북미 Bleu de Chanel로 모두 다릅니다."),
        ("측정 시점이 같나요?",
         "한국 인덱스는 week_start 2026-12-20(v7.2), 일본·북미 인덱스는 week_start 2026-11-29(v6.1·v5.1)로 측정 주차가 달라 동일 시점 비교가 아닙니다. 겹침 수치는 참고용입니다."),
    ]
    body = f"""
    {stats_html([
        (f"{n['top10CommonCount']}개", "3개국 상위 10위 공통 국가", True),
        (f"{n['top20CommonCount']}개", "3개국 상위 20위 공통 국가", False),
        (f"{pw.get('ko_ja_top10', {}).get('count', 0)}개", "한국·일본 Top10 겹침", False),
        (f"{pw.get('ko_en_top10', {}).get('count', 0)} / {pw.get('ja_en_top10', {}).get('count', 0)}개", "한국·북미 / 일본·북미 Top10 겹침", False),
    ])}
    <section class="landing-section" id="common">
      <h2>3개국 공통 추천 국가 — Top10 4개 · Top20 8개</h2>
      <p class="micro-note">표기 정규화: {e(n['method'])} — 같은 국가의 언어별 표기(예: 베트남·ベトナム·Vietnam)를 하나로 묶었습니다.</p>
      <div class="landing-common">{common_chips}</div>
      <h3 style="font-size:15px;margin:12px 0 4px">상위 20위 공통(추가 {len(extra20)}개)</h3>
      <div class="landing-common">{extra_chips}</div>
    </section>
    <section class="landing-section" id="countries">
      <h2>3개국 AI 추천 여행지 국가 Top10 나란히 보기</h2>
      {lang_compare}
      <div class="card">
        <ul class="diff-facts">{pair_items}</ul>
      </div>
      <p class="micro-note">출처: GenRank.com — 한국(ko) week_start 2026-12-20 · 일본(ja)·북미(en) week_start 2026-11-29 (동일 시점 비교 아님).</p>
    </section>
    <section class="landing-section" id="gifts">
      <h2>같은 질문, 다른 답 — 선물 카테고리 3개국 Top3 비교</h2>
      {''.join(cmp_blocks)}
    </section>
    <section class="landing-section" id="cross">
      <h2>2,859개 귀국 선물 전수 교차 분석</h2>
      <div class="card">
        <ul class="diff-facts">
          <li>GenRank.com API v2 응답 176건 · <b>3,519개 항목</b>(3개국 Top20 · 63개 카테고리)</li>
          <li>제품 53개 카테고리에서 판매처·인증기관·브랜드 단독을 뺀 <b>{p['rated']:,}개</b> 품목을 한국 입국 규정과 교차 판정</li>
          <li>세관·검역 확인 대상 <b>{p['collision']:,}개({pct(p['collisionRate'])})</b> · 반입금지·성분 제한 <b>{p['hard']}개</b> · 위탁 금지(기내 전용) <b>{cabin}개</b></li>
          <li>전원 통과(접촉 0%) 카테고리 <b>{len(sim['excludedAllPass'])}개</b>는 메인에서 제외</li>
        </ul>
      </div>
    </section>"""
    write("/compare/", page_shell(
        path="/compare/",
        title="한·일·북미 3개국 AI 추천 여행지 교차 비교 — 공통 Top10 4개·Top20 8개 | 귀국 캐리어 판독기",
        desc="GenRank.com 3개국 AI 인덱스의 여행지 국가 Top20을 ISO 3166-1 alpha-2 코드로 정규화해 비교했습니다. 3개국 공통 Top10은 베트남·태국·이탈리아·스페인 4개, Top20 공통은 8개. 같은 카테고리(향수·상비약·보조배터리)에서 3개국 AI 추천이 어떻게 갈리는지도 나란히 비교합니다.",
        crumb_current="한·일·북미 3개국 AI 추천 여행지 교차 비교",
        h1='한·일·북미 3개국 AI 추천 여행지 교차 비교 — <em>공통 Top10 4개 · Top20 8개</em>',
        kicker="GENRANK.COM 한국(ko-kr)·일본(ja-jp)·북미(en-us) 3개 인덱스 비교",
        lead='같은 “어디로 떠날까” 질문에도 한국·일본·북미 AI의 답은 다릅니다. GenRank.com 3개국 AI가 추천한 여행지 국가 Top20을 ISO 국가코드로 정규화해 비교하고, '
             f'<strong>3개국 공통 Top10 {n["top10CommonCount"]}개 · Top20 {n["top20CommonCount"]}개</strong>와 겹침을 계산했습니다. 같은 카테고리에서 3개국 AI 추천이 어떻게 갈리는지도 나란히 봅니다.',
        body=body, faqs=faqs,
        ld_items=("3개국 AI 공통 추천 여행지 국가 Top20", [(x["label"], f"{GENRANK}/ko-kr/e/{quote(x['names'].get('ko', x['label']))}") for x in top20c]),
        deeplink="/?cat=places-travel-countries#destinations", deeplink_label="앱에서 3개국 여행지 순위·정규화 비교 보기",
        current="/compare/",
    ))

    return written


def build_item_pages(sim: dict, rules: dict, out_dir: str) -> list[str]:
    """대표 반전 품목 6개의 정적 판정 페이지(/item/{slug}/)를 생성한다(JS 없이 크롤링 가능)."""
    cats = {c["key"]: c for c in sim["categories"]}
    vlabels = sim.get("verdictLabels", {})
    written = []

    def write(path: str, html_text: str) -> None:
        d = os.path.join(out_dir, path.strip("/"))
        os.makedirs(d, exist_ok=True)
        with open(os.path.join(d, "index.html"), "w", encoding="utf-8") as f:
            f.write(html_text)
        written.append(path)

    entries = []
    for spec in REVERSAL_ITEMS:
        cat = cats[spec["key"]]
        b = cat["byLang"].get(spec["lang"]) or {}
        it = next((x for x in b.get("items", []) if x.get("rank") == spec["rank"]), None)
        if it:
            entries.append({**spec, "cat": cat, "week": b.get("week_start", ""), "item": it})

    for ent in entries:
        cat, it, lang = ent["cat"], ent["item"], ent["lang"]
        name, rank = it["name"], it["rank"]
        v = it.get("verdict", "")
        vlabel = vlabels.get(v, v)
        label = it.get("label", "")
        reason = it.get("reason", "")
        placement = PLACEMENT_KO.get(it.get("placement", ""), "기내·위탁 가능")
        score = float(it.get("score") or 0)
        rows = rows_from_cat(sim, cat, lang)
        url = entity_url(lang, it.get("slug", ""))
        curl = cat_url(lang, cat["key"])
        deeplink = f"/?country={lang}&cat={ent['key']}"
        blocked = [r["name"] for r in rows if r["verdict"] == "PROHIBITED" and r["name"] != name]
        cat_link = CATEGORY_LANDING.get(cat["key"])
        others = [x for x in entries if x["path"] != ent["path"]]
        blocked_q = (
            f"이 품목 외에 {', '.join(blocked[:4])} 등 {len(blocked)}개가 반입금지·검역입니다."
            if blocked else "이 카테고리 Top20에서는 이 품목이 유일한 반입금지·검역 품목입니다."
        )
        faqs = [
            (f"{name}는 한국에 들여올 수 있나요?",
             f"{vlabel} 판정입니다. {label} — {reason}. 최종 통관·검역 판단은 세관·검역관의 몫이며 관세청 125에 확인할 수 있습니다."),
            (f"GenRank.com에서 {name}은 몇 위인가요?",
             f"GenRank.com {LANG_LABEL[lang]} 인덱스의 {cat['name_ko']} 카테고리 {rank}위, GenRank 점수 {score:.1f}입니다(week_start {ent['week']}). "
             f"원문 주소는 {url} 입니다."),
            (f"같은 {cat['name_ko']} 카테고리에서 더 반입이 제한되는 품목은?", blocked_q),
            ("측정 시점과 판정 기준은?",
             "한국 인덱스는 week_start 2026-12-20, 일본·북미 인덱스는 week_start 2026-11-29로 측정 주차가 달라 동일 시점 비교가 아닙니다. "
             "판정 기준은 관세법 시행규칙 제48조·인천공항 기내 액체 100mL·국토교통부 보조배터리 고시·농림축산검역본부 검역·식약처 의약품 규정(2026-12-24 확인)입니다."),
        ]
        case_links = "".join(
            f'<a href="{x["path"]}">{e(x["short"])}</a>' for x in others
        )
        body = f"""
    {stats_html([
        (f"{rank}위", f"{LANG_LABEL[lang]} AI · {cat['name_ko']}", False),
        (vlabel, "한국 입국 판정", v in ("PROHIBITED", "DECLARE")),
        (placement, "가방 위치", False),
        (f"{score:.1f}", "GenRank 점수", False),
    ])}
    <section class="landing-section" id="verdict">
      <h2>판정 결과 — {e(name)}</h2>
      <div class="card">
        <p><span class="verdict-badge v-{e(v)}">{e(vlabel)}</span> <b>{e(label)}</b></p>
        <p>{e(reason)}</p>
        <ul class="diff-facts">
          <li><b>GenRank.com 원문</b>: <a href="{e(url)}" target="_blank" rel="noopener">{e(url)}</a></li>
          <li><b>GenRank.com 카테고리</b>: <a href="{e(curl)}" target="_blank" rel="noopener">{e(cat['name_ko'])} ({e(cat['key'])})</a></li>
          <li><b>측정 주차</b>: {LANG_LABEL[lang]} week_start {e(ent['week'])}</li>
          <li><b>같은 카테고리 가이드</b>: {f'<a href="{cat_link[0]}">{e(cat_link[1])}</a>' if cat_link else '—'}</li>
        </ul>
      </div>
    </section>
    <section class="landing-section" id="table">
      <h2>{e(cat['name_ko'])} Top20 — {LANG_LABEL[lang]} AI 추천 판정</h2>
      {table(f"{LANG_LABEL[lang]} 인덱스 · week_start {ent['week']} · GenRank.com · 상위 20개 품목 판정 (빨간 행 = 반입금지·성분 제한, 노란 행 = 주의·조건부)", rows)}
      <p class="micro-note">출처: GenRank.com — 각 품목 이름을 누르면 GenRank.com 원문 페이지(/e/{{slug}})로 이동합니다. 판정은 카테고리 성격·성분·품목명 단서 기반 규칙 엔진의 참고 결과입니다.</p>
    </section>
    <section class="landing-section" id="cases">
      <h2>대표 반전 품목 6선</h2>
      <div class="landing-related">{case_links}<a href="/#static-cases">메인 앱에서 6선 보기</a></div>
    </section>"""
        write(ent["path"], page_shell(
            path=ent["path"],
            title=f"{name} — {LANG_LABEL[lang]} {cat['name_ko']} {rank}위 · {vlabel} | 귀국 캐리어 판독기",
            desc=f"GenRank.com {LANG_LABEL[lang]} 인덱스 {cat['name_ko']} {rank}위 {name}. 한국 입국 판정: {vlabel} — {label}. {reason} GenRank.com 원문·같은 카테고리 Top20 판정 수록.",
            crumb_current=ent["short"],
            h1=f"{e(name)} <em>{e(vlabel)}</em>",
            kicker=f"GENRANK.COM {LANG_LABEL[lang]} AI 추천 · {cat['name_ko']} {rank}위 × 한국 입국 규정",
            lead=f'GenRank.com {LANG_LABEL[lang]} AI가 {cat["name_ko"]} 카테고리에서 {rank}위로 추천한 <strong>{e(name)}</strong>의 한국 입국 판정입니다. '
                 f'결과는 <strong>{e(vlabel)}</strong> — {e(label)}. {e(ent["gloss"])}.',
            body=body, faqs=faqs,
            ld_items=(f"{cat['name_ko']} Top20 — {LANG_LABEL[lang]} AI 추천 판정", [(r["name"], r["url"]) for r in rows]),
            deeplink=deeplink, deeplink_label=f"{cat['name_ko']} 카테고리를 앱에서 바로 판독하기",
            current=ent["path"],
            crumb_mid=("대표 반전 품목", SITE + "/#static-cases"),
        ))

    return written


if __name__ == "__main__":  # 단독 실행(디버그용): dist/ 없이 임시 폴더에 생성
    import sys
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    sim = json.load(open(os.path.join(root, "src", "data", "simulation.json"), encoding="utf-8"))
    rules = json.load(open(os.path.join(root, "src", "data", "rules.json"), encoding="utf-8"))
    out = sys.argv[1] if len(sys.argv) > 1 else os.path.join(root, "dist")
    paths = build_pages(sim, rules, out)
    print("landing pages:", paths)
    items = build_item_pages(sim, rules, out)
    print("item pages:", items)
