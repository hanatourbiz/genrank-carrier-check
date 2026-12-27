#!/usr/bin/env python3
"""로컬 dist/ 를 띄우고 Playwright(Chromium)로 데스크톱·모바일 검수 + v2 기능 검증 + 스크린샷.

사용법: python3 scripts/verify.py [--headed]
산출물: shots/desktop-*.png, shots/mobile-*.png, shots/v2-*.png, shots/verify_report.json
"""
from __future__ import annotations

import datetime
import functools
import http.server
import json
import os
import re
import socketserver
import threading
import time
from urllib.parse import urlparse, parse_qs, unquote

from playwright.sync_api import sync_playwright

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DIST = os.path.join(ROOT, "dist")
SHOTS = os.path.join(ROOT, "shots")
SITE = "https://genrank-carrier-check.pages.dev"

LANDINGS = {
    "/ja/otc/": {
        "title": "일본 상비약 한국 입국 반입 체크",
        "must": ["パブロンSゴールドW", "新ルルAゴールドDXα", "イブA錠", "イブクイック頭痛薬DX", "반입금지", "6병", "디히드로코데인"],
        "deeplink": "/?country=ja&cat=products-health-otc",
        "min_rows": 20,
    },
    "/ja/gifts/": {
        "title": "일본 선물 먹거리 검역 반입 체크",
        "must": ["松阪牛", "伊達のくら", "シガール", "검역", "1,000만 원"],
        "deeplink": "/?country=ja&cat=products-food-souvenirs",
        "min_rows": 20,
    },
    "/en/snacks/": {
        "title": "북미 스낵·육포 한국 반입 체크",
        "must": ["Jack Link’s", "Country Archer", "Chomps", "육포", "1,000만 원"],
        "deeplink": "/?country=en&cat=products-food-snacks",
        "min_rows": 20,
    },
    "/ko/powerbank/": {
        "title": "보조배터리·파워스테이션 기내 반입 체크",
        "must": ["160Wh", "Anker SOLIX C1000 Gen 2", "Jackery Explorer 1000 v2", "2026-04-20", "위탁"],
        "deeplink": "/?country=ko&cat=products-electronics-power",
        "min_rows": 60,
    },
    "/ko/liquor/": {
        "title": "해외 주류·향수 면세 한도 계산",
        "must": ["2L", "$400", "100mL", "2025-03-21", "2병", "향수"],
        "deeplink": "/?country=ko&cat=products-food-wine",
        "min_rows": 30,
    },
    "/compare/": {
        "title": "한·일·북미 3개국 AI 추천 여행지 교차 비교",
        "must": ["베트남", "태국", "이탈리아", "스페인", "ISO 3166-1 alpha-2", "공통"],
        "deeplink": "/?cat=places-travel-countries",
        "min_rows": 0,
    },
}


class QuietHandler(http.server.SimpleHTTPRequestHandler):
    def log_message(self, fmt, *args):  # noqa: A003
        pass


def serve():
    handler = functools.partial(QuietHandler, directory=DIST)
    httpd = socketserver.ThreadingTCPServer(("127.0.0.1", 0), handler)
    httpd.daemon_threads = True
    port = httpd.server_address[1]
    t = threading.Thread(target=httpd.serve_forever, daemon=True)
    t.start()
    return httpd, port


class Rec:
    def __init__(self, tag):
        self.tag = tag
        self.assertions = {}
        self.consoleErrors = []
        self.pageErrors = []

    def check(self, name, cond, detail=""):
        self.assertions[name] = {"ok": bool(cond), "detail": str(detail)[:300].replace("\n", " ")}

    def watch(self, page):
        page.on("console", lambda m: self.consoleErrors.append(m.text) if m.type == "error" else None)
        page.on("pageerror", lambda e: self.pageErrors.append(str(e)))


def scroll_to(page, selector):
    page.evaluate("(sel) => { const el = document.querySelector(sel); if (el) el.scrollIntoView({block:'start', behavior:'instant'}); }", selector)
    page.wait_for_timeout(350)


def overflow(page, width):
    return page.evaluate("(w) => Math.max(document.documentElement.scrollWidth, window.innerWidth) - w", width)


def wait_ready(page, timeout=20000):
    page.wait_for_selector('html[data-app-ready="1"]', timeout=timeout)
    page.wait_for_timeout(400)


# ──────────────────────────────────────────────────────────────
# A. 데스크톱 / 모바일 기본 흐름
# ──────────────────────────────────────────────────────────────
def run(viewport, tag, results, browser, base_url):
    is_mobile = viewport["width"] < 600
    context = browser.new_context(
        viewport={"width": viewport["width"], "height": viewport["height"]},
        device_scale_factor=2 if is_mobile else 1,
        is_mobile=is_mobile,
        has_touch=is_mobile,
        locale="ko-KR",
        timezone_id="Asia/Seoul",
    )
    page = context.new_page()
    rec = Rec(tag)
    rec.watch(page)
    out = {"tag": tag, "viewport": viewport, "assertions": rec.assertions, "consoleErrors": rec.consoleErrors, "pageErrors": rec.pageErrors}
    page.goto(base_url + "/", wait_until="networkidle")
    wait_ready(page)

    check = rec.check

    # 0) 기본 · 히어로
    title = page.title()
    check("title", "귀국 캐리어 판독기" in title, title)
    hero_txt = page.inner_text("#hero-title")
    check("hero-h1", "공항에서 뺏길까" in hero_txt, hero_txt)
    # 히어로 첫 화면: 검색창·프리셋·즉시 판정 카드가 뷰포트(스크롤 전) 안에 있는지
    hs_box = page.locator("#hero-search").bounding_box()
    ic_box = page.locator("#instant-card").bounding_box()
    pr_box = page.locator("#hero-presets").bounding_box()
    vh = viewport["height"]
    check("hero-search-visible", bool(hs_box) and hs_box["y"] < vh, hs_box)
    check("hero-presets-visible", bool(pr_box) and pr_box["y"] < vh, pr_box)
    check("hero-instant-card-visible", bool(ic_box) and ic_box["y"] < vh, ic_box)
    preset_txt = page.inner_text("#hero-presets")
    check("hero-preset-labels", all(x in preset_txt for x in ["도쿄 3박4일 쇼핑백", "미국 서부 스낵 캐리어", "유럽 와인·향수 캐리어"]), preset_txt.replace("\n", " "))
    ic_txt = page.inner_text("#instant-card")
    check("instant-card-empty", "실시간 즉시 판정 카드" in ic_txt and "EMPTY BAG" in ic_txt, ic_txt.replace("\n", " ")[:150])

    hook_txt = page.inner_text(".hook-card")
    check("hook-numbers", ("2,859" in hook_txt) and ("1,409" in hook_txt) and ("49.3%" in hook_txt) and ("21" in hook_txt), hook_txt.replace("\n", " ")[:180])
    check("hook-polite-metric", ("세관·검역 확인 대상 비율" in hook_txt) and ("닿는다" not in hook_txt) and ("전용)다" not in hook_txt), hook_txt.replace("\n", " ")[:200])
    week_txt = page.inner_text("#week-note")
    check("week-note", ("2026-12-20" in week_txt) and ("2026-11-29" in week_txt) and ("동일 시점" in week_txt), week_txt[:120])
    check("hero-stats-wording", "전원 통과(접촉 0%) 카테고리" in page.inner_text("#hero-stats"), page.inner_text("#hero-stats").replace("\n", " ")[:120])
    if is_mobile:
        check("bp-mini-visible", page.locator(".bp-mini").is_visible(), "compact boarding pass on first screen")
    else:
        check("bp-mini-hidden-desktop", not page.locator(".bp-mini").is_visible(), "bp-mini hidden on desktop")

    diff_txt = page.inner_text("#different")
    check("diff-section", ("3개국 AI 추천" in diff_txt) and ("교차 분석" in diff_txt) and ("같은 질문" in diff_txt) and ("손실" in diff_txt) and ("3,519" in diff_txt), diff_txt.replace("\n", " ")[:200])
    locker_txt = page.inner_text("#locker")
    check("locker-section", ("내 캐리어 보관함" in locker_txt) and ("D-Day" in locker_txt) and ("최근 판정 기록" in locker_txt), locker_txt.replace("\n", " ")[:150])
    guides_txt = page.inner_text("#guides")
    check("guides-links", all(x in guides_txt for x in ["일본 상비약", "일본 선물 먹거리", "북미 스낵", "보조배터리", "주류", "3개국 AI 추천 여행지"]), guides_txt.replace("\n", " ")[:200])

    ov0 = overflow(page, viewport["width"])
    check("no-horizontal-overflow-top", ov0 <= 1, f"overflow={ov0}px")

    page.evaluate("window.scrollTo(0, 0)")
    page.wait_for_timeout(200)
    page.screenshot(path=os.path.join(SHOTS, f"{tag}-01-hero.png"))
    page.screenshot(path=os.path.join(SHOTS, f"{tag}-00-full.png"), full_page=True)

    # 1) 여행지
    scroll_to(page, "#destinations")
    check("dest-items-10", page.locator("#dest-list .dest-item").count() == 10, str(page.locator("#dest-list .dest-item").count()))
    compare_txt = page.inner_text("#dest-compare")
    check("dest-normalized-common", "3개국 상위 10위 공통 4개" in compare_txt and "상위 20위 공통 8개" in compare_txt, compare_txt.replace("\n", " ")[:220])
    check("dest-iso-note", "ISO" in compare_txt and "Grab" in compare_txt, "ISO/Grab note")
    page.screenshot(path=os.path.join(SHOTS, f"{tag}-02-destinations.png"))

    page.click('[data-dest-lang="ja"]')
    page.wait_for_timeout(250)
    first_ja = page.inner_text("#dest-list .dest-item:first-child .dest-name")
    check("dest-ja-first", "台湾" in first_ja, first_ja.replace("\n", " "))
    page.click('[data-dest-lang="ko"]')
    page.wait_for_timeout(250)
    page.click("#dest-list .dest-item:first-child .dest-pick")
    page.wait_for_timeout(250)
    sel_txt = page.inner_text("#dest-selected")
    check("dest-select", "일본" in sel_txt and "선택한 여행지" in sel_txt, sel_txt.replace("\n", " ")[:160])
    page.screenshot(path=os.path.join(SHOTS, f"{tag}-03-dest-selected.png"))

    # 2) 선물
    scroll_to(page, "#gifts")
    head_txt = page.inner_text("#gift-head")
    check("gift-default-otc", "일반의약품" in head_txt, head_txt.replace("\n", " ")[:160])
    page.screenshot(path=os.path.join(SHOTS, f"{tag}-04-gifts-ko.png"))

    page.click('[data-gift-lang="ja"]')
    page.wait_for_timeout(300)
    grid_txt = page.inner_text("#gift-grid")
    check("gift-ja-otc", "パブロンSゴールドW" in grid_txt and "반입금지·검역" in grid_txt, "パブロン present")
    page.click("#gift-cat-toggle")
    page.wait_for_timeout(200)
    if page.locator('[data-gift-cat="products-food-souvenirs"]').count():
        page.click('[data-gift-cat="products-food-souvenirs"]')
        page.wait_for_timeout(250)
        so_txt = page.inner_text("#gift-grid")
        check("gift-souvenir-ja", "松阪牛" in so_txt, "松阪牛 present")
        check("gift-ja-gloss", "얇게 구운 버터 쿠키" in so_txt and "두 겹 치즈 케이크" in so_txt, "JA gloss present")
        check("gift-ja-idatenokura-caution", "브랜드 단독" in so_txt and "확인" in so_txt, "伊達のくら caution")
        check("gift-e-slug-link", page.locator("#gift-grid .gc-ext").count() >= 20, f"ext links={page.locator('#gift-grid .gc-ext').count()}")
    else:
        check("gift-souvenir-ja", False, "chip missing")
    page.wait_for_timeout(1200)
    page.screenshot(path=os.path.join(SHOTS, f"{tag}-05-gifts-ja.png"))
    ov_gift = overflow(page, viewport["width"])
    check("no-horizontal-overflow-gifts", ov_gift <= 1, f"overflow={ov_gift}px")
    page.evaluate("() => { const el = document.querySelector('#gift-head'); if (el) el.scrollIntoView({block:'start', behavior:'instant'}); window.scrollBy(0, -80); }")
    page.wait_for_timeout(300)
    page.screenshot(path=os.path.join(SHOTS, f"{tag}-05b-gifts-ja-grid.png"))

    # 3) 예시 시나리오 A — 일본
    scroll_to(page, "#verdict")
    page.click('[data-demo="japan"]')
    page.wait_for_timeout(700)
    scroll_to(page, "#verdict")
    page.wait_for_timeout(2300)
    sum_txt = page.inner_text("#verdict-summary")
    warn_txt = page.inner_text("#warnings")
    items_txt = page.inner_text("#verdict-items")
    check("demo-jp-prohibited-banner", "반입 불가 품목이 있습니다" in sum_txt, sum_txt.replace("\n", " ")[:160])
    check("demo-jp-alcohol-warning", "2,250mL" in warn_txt and "면세 2L 초과" in warn_txt, "alcohol 2250mL")
    check("demo-jp-perfume-warning", "향수 150mL" in warn_txt and "100mL 초과" in warn_txt, "perfume 150mL")
    check("demo-jp-meat-warning", "육류·육가공품" in warn_txt and "검역 반입금지" in warn_txt, "meat quarantine")
    check("demo-jp-med-warning", "반입 제한 성분 의약품" in warn_txt, "restricted medicine")
    check("demo-jp-items", all(x in items_txt for x in ["獺祭", "SHIRO サボン", "松阪牛", "パブロンSゴールドW"]), "4 items")
    check("demo-jp-declare-stamps", ("신고" in sum_txt) and ("반입불가" in sum_txt), sum_txt.replace("\n", " "))
    gauges_txt = page.inner_text("#gauges")
    check("gauges-values", ("2,250mL" in gauges_txt) and ("150mL" in gauges_txt), gauges_txt.replace("\n", " ")[:200])
    inst_txt = page.inner_text("#instant-card")
    check("instant-card-live", ("반입 불가 품목이 있습니다" in inst_txt) and ("松阪牛" in inst_txt), inst_txt.replace("\n", " ")[:180])
    page.screenshot(path=os.path.join(SHOTS, f"{tag}-06-verdict-japan-top.png"))
    ov_verd = overflow(page, viewport["width"])
    check("no-horizontal-overflow-verdict", ov_verd <= 1, f"overflow={ov_verd}px")
    page.evaluate("() => { const el = document.querySelector('#gauges'); if (el) el.scrollIntoView({block:'center', behavior:'instant'}); }")
    page.wait_for_timeout(300)
    page.screenshot(path=os.path.join(SHOTS, f"{tag}-07-verdict-japan-side.png"))

    inputs = page.locator('#verdict-items input[data-field="usd"]')
    if inputs.count() >= 4:
        inputs.nth(3).fill("30")
        page.wait_for_timeout(250)
        g2 = page.inner_text("#gauges")
        check("input-interaction", "$30" in g2 or "30" in g2, "usd input reflected")

    # 4) 시나리오 B — 북미
    page.click('[data-demo="north-america"]')
    page.wait_for_timeout(700)
    scroll_to(page, "#verdict")
    page.wait_for_timeout(2300)
    sum_b = page.inner_text("#verdict-summary")
    warn_b = page.inner_text("#warnings")
    items_b = page.inner_text("#verdict-items")
    check("demo-na-items", all(x in items_b for x in ["Jack Link", "Delsym", "Jackery Explorer 1000", "Anker Prime 100W GaN", "Nature Made"]), "5 items")
    check("demo-na-prohibited", "반입 불가 품목이 있습니다" in sum_b, sum_b.replace("\n", " ")[:160])
    check("demo-na-wh-warning", "160Wh 초과" in warn_b, "160Wh warning")
    check("demo-na-charger-pass", "충전기(보조배터리 아님)" in items_b or "통과" in items_b, "charger pass label")
    check("demo-na-meat", "육류·육가공품" in warn_b, "meat warning")
    page.screenshot(path=os.path.join(SHOTS, f"{tag}-08-verdict-na.png"))

    # 5) 시뮬레이션
    scroll_to(page, "#simulation")
    sim_txt = page.inner_text("#simulation")
    check("sim-stats", ("2,859" in sim_txt) and ("49.3%" in sim_txt) and ("19" in sim_txt), "sim stats")
    check("sim-metric-wording", ("세관·검역 확인 대상 비율" in sim_txt) and ("전원 통과(접촉 0%)" in sim_txt), "sim metric wording")
    check("sim-insights", "일본 AI 추천 상비약 반전" in sim_txt and "3개국 상위 10위 공통 국가는 4개" in sim_txt, "insights")
    page.screenshot(path=os.path.join(SHOTS, f"{tag}-09-simulation.png"))
    page.evaluate("() => { const el = document.querySelector('#method'); if (el) el.scrollIntoView({block:'start', behavior:'instant'}); window.scrollBy(0, -80); }")
    page.wait_for_timeout(300)
    page.screenshot(path=os.path.join(SHOTS, f"{tag}-09b-method.png"))

    # 6) 출처
    scroll_to(page, "#sources")
    src_txt = page.inner_text("#sources")
    check("sources", "GenRank.com" in src_txt and "관세청" in src_txt and "인천국제공항" in src_txt, "sources")
    check("sources-disclaimer", "공식 제휴·보증을 받는 서비스가 아닙니다" in src_txt and "공식 결과가 아닙니다" in src_txt, "disclaimer")
    check("api-mode-label", "정적 스냅샷" in page.inner_text("#api-mode"), page.inner_text("#api-mode"))
    page.screenshot(path=os.path.join(SHOTS, f"{tag}-10-sources.png"))

    # 7) 오버플로 최종 + 모바일 바
    ov1 = overflow(page, viewport["width"])
    check("no-horizontal-overflow-end", ov1 <= 1, f"overflow={ov1}px")
    if is_mobile:
        check("mobile-bar-visible", page.locator("#mobile-bar").is_visible(), "mobile bar")
        check("mobile-count", page.inner_text("#mobile-count") != "0", page.inner_text("#mobile-count"))
        page.evaluate("window.scrollTo(0, document.body.scrollHeight)")
        page.wait_for_timeout(300)
        page.screenshot(path=os.path.join(SHOTS, f"{tag}-11-bottom.png"))

    check("console-errors-0", len(rec.consoleErrors) == 0, "; ".join(rec.consoleErrors)[:300])
    check("page-errors-0", len(rec.pageErrors) == 0, "; ".join(rec.pageErrors)[:300])

    results.append(out)
    context.close()


# ──────────────────────────────────────────────────────────────
# B. v2 기능 테스트 (검색·프리셋·보관함·도구 4종·URL·오류)
# ──────────────────────────────────────────────────────────────
def test_v2_flow(results, browser, base_url):
    context = browser.new_context(
        viewport={"width": 1280, "height": 800}, locale="ko-KR", timezone_id="Asia/Seoul",
        permissions=["clipboard-read", "clipboard-write"],
    )
    page = context.new_page()
    rec = Rec("v2-flow")
    rec.watch(page)
    out = {"tag": "v2-flow", "assertions": rec.assertions, "consoleErrors": rec.consoleErrors, "pageErrors": rec.pageErrors}
    check = rec.check
    page.goto(base_url + "/", wait_until="networkidle")
    wait_ready(page)

    # 스크린샷: 깨끗한 히어로(검색·프리셋·즉시 판정 카드)
    page.screenshot(path=os.path.join(SHOTS, "v2-desktop-hero.png"))

    # 1) 히어로 즉시 검색 — 결과 / 빈 결과 + 추천 검색어 / 검색에서 담기
    page.fill("#hero-search", "육포")
    page.wait_for_timeout(350)
    res_txt = page.inner_text("#hero-search-results")
    check("search-results-meat", ("Jack Link’s" in res_txt) and ("Country Archer" in res_txt) and ("반입금지" in res_txt), res_txt.replace("\n", " ")[:200])
    check("search-url-q", parse_qs(urlparse(page.url).query).get("q", [""])[0] == "육포", page.url)
    page.fill("#hero-search", "zzzz없는검색어")
    page.wait_for_timeout(350)
    empty_txt = page.inner_text("#hero-search-results")
    check("search-empty-state", ("검색 결과가 없습니다" in empty_txt) and ("추천 검색어" in empty_txt) and (page.locator("#hero-search-results .hsr-chip").count() >= 6), empty_txt.replace("\n", " ")[:200])
    page.click('#hero-search-results .hsr-chip:has-text("육포")')
    page.wait_for_timeout(350)
    check("search-chip-recover", "Jack Link’s" in page.inner_text("#hero-search-results"), "chip restored results")
    # 검색 결과에서 바로 담기
    btn = page.locator('#hero-search-results [data-add="1"]').first
    btn.click()
    page.wait_for_timeout(300)
    check("search-add-to-cart", page.locator("#verdict-items .cart-item").count() == 1, str(page.locator("#verdict-items .cart-item").count()))
    inst_after_add = page.inner_text("#instant-card")
    check("search-add-instant", ("품목 1개" in inst_after_add) and page.locator("#instant-card.ic-has").count() == 1, inst_after_add.replace("\n", " ")[:160])
    check("search-add-result-marked", "✓ 담김" in page.inner_text("#hero-search-results"), "in-cart state in results")
    page.click("#clear-cart")
    page.wait_for_timeout(300)

    # 2) 원클릭 프리셋 3개
    page.click('[data-preset="tokyo"]')
    page.wait_for_timeout(500)
    ic = page.inner_text("#instant-card")
    check("preset-tokyo-card", ("도쿄 3박4일 쇼핑백" in ic) and ("반입 불가 품목이 있습니다" in ic) and ("松阪牛" in ic) and ("パブロンSゴールドW" in ic), ic.replace("\n", " ")[:220])
    check("preset-tokyo-items", page.locator("#verdict-items .cart-item").count() == 4, str(page.locator("#verdict-items .cart-item").count()))
    check("preset-tokyo-locker-bag", "도쿄 3박4일 쇼핑백" in page.inner_text("#locker-bags"), page.inner_text("#locker-bags").replace("\n", " ")[:120])
    check("preset-tokyo-history", page.locator("#locker-history .hist-item").count() >= 1, str(page.locator("#locker-history .hist-item").count()))
    check("locker-badge-count", page.inner_text("#locker-badge") == "4개", page.inner_text("#locker-badge"))
    check("preset-url-country", parse_qs(urlparse(page.url).query).get("country", [""])[0] == "ja", page.url)
    page.screenshot(path=os.path.join(SHOTS, "v2-desktop-hero-preset.png"))

    page.click('[data-preset="us-west"]')
    page.wait_for_timeout(500)
    ic = page.inner_text("#instant-card")
    check("preset-uswest-card", ("미국 서부 스낵 캐리어" in ic) and ("Jack Link’s" in ic) and ("Delsym" in ic) and ("Jackery" in ic), ic.replace("\n", " ")[:220])
    check("preset-uswest-items", page.locator("#verdict-items .cart-item").count() == 5, str(page.locator("#verdict-items .cart-item").count()))

    page.click('[data-preset="europe"]')
    page.wait_for_timeout(500)
    ic = page.inner_text("#instant-card")
    check("preset-europe-card", ("유럽 와인·향수 캐리어" in ic) and ("신고·과세 대상이 있습니다" in ic) and ("Veuve Clicquot" in ic), ic.replace("\n", " ")[:220])
    check("preset-europe-warn", ("2,250mL" in page.inner_text("#warnings")) and ("향수 160mL" in page.inner_text("#warnings")), page.inner_text("#warnings").replace("\n", " ")[:220])
    check("preset-europe-lang", page.get_attribute('[data-gift-lang="en"]', "aria-selected") == "true", "en tab selected")

    # URL 동기화: 카테고리·검색어
    page.click('[data-gift-lang="en"]')
    page.wait_for_timeout(200)
    page.click('[data-gift-cat="products-food-snacks"]')
    page.wait_for_timeout(250)
    q = parse_qs(urlparse(page.url).query)
    check("url-sync-cat", q.get("cat", [""])[0] == "products-food-snacks", page.url)
    page.fill("#hero-search", "향수")
    page.wait_for_timeout(400)
    q = parse_qs(urlparse(page.url).query)
    check("url-sync-q", unquote(q.get("q", [""])[0]) == "향수", page.url)
    page.fill("#hero-search", "")
    page.wait_for_timeout(350)

    # 3) 보관함: D-Day · 저장/불러오기 · 최근 판정 기록 복원
    today = datetime.date.today()
    out_d = (today + datetime.timedelta(days=5)).isoformat()
    in_d = (today + datetime.timedelta(days=12)).isoformat()
    page.fill("#locker-outbound", out_d)
    page.fill("#locker-inbound", in_d)
    page.wait_for_timeout(250)
    dd_txt = page.inner_text("#locker-dday")
    check("locker-dday", ("출국까지 D-5" in dd_txt) and ("귀국까지 D-12" in dd_txt), dd_txt.replace("\n", " "))
    check("instant-dday", "출국 D-5" in page.inner_text("#instant-card"), page.inner_text("#instant-card").replace("\n", " ")[:120])

    # 현재 캐리어 저장 (이름 지정)
    page.fill("#locker-name", "유럽 출장 쇼핑")
    page.click("#locker-save")
    page.wait_for_timeout(300)
    lb_txt = page.inner_text("#locker-bags")
    check("locker-save", "유럽 출장 쇼핑" in lb_txt, lb_txt.replace("\n", " ")[:200])
    check("locker-bags-count", page.locator("#locker-bags .locker-bag").count() >= 2, str(page.locator("#locker-bags .locker-bag").count()))
    scroll_to(page, "#locker")
    page.wait_for_timeout(200)
    page.screenshot(path=os.path.join(SHOTS, "v2-desktop-locker.png"))

    # 비우고 → 불러오기로 복원
    page.click("#clear-cart")
    page.wait_for_timeout(300)
    check("cart-cleared", page.locator("#verdict-items .cart-item").count() == 0, "empty")
    page.click('#locker-bags [data-locker-load]')
    page.wait_for_timeout(400)
    check("locker-load-restore", page.locator("#verdict-items .cart-item").count() == 4, str(page.locator("#verdict-items .cart-item").count()))

    # 최근 판정 기록 복원 (가장 최근 = 도쿄 프리셋 4품목)
    hist_n = page.locator("#locker-history .hist-item").count()
    check("history-entries", hist_n >= 2, str(hist_n))
    page.locator("#locker-history .hist-item").first.click()
    page.wait_for_timeout(400)
    check("history-restore", page.locator("#verdict-items .cart-item").count() == 4, str(page.locator("#verdict-items .cart-item").count()))

    # 4) 4대 액션 도구 — ① 체크리스트
    page.click('[data-preset="tokyo"]')
    page.wait_for_timeout(500)
    scroll_to(page, "#tool-checklist")
    chk = page.inner_text("#checklist")
    check("checklist-3cols", page.locator("#checklist .chk-col").count() == 3, str(page.locator("#checklist .chk-col").count()))
    check("checklist-groups", ("기내 가방" in chk) and ("위탁 캐리어" in chk) and ("두고가기·확인" in chk), chk.replace("\n", " ")[:200])
    check("checklist-leave-prohibited", "松阪牛" in page.inner_text("#checklist .chk-leave") and "パブロンSゴールドW" in page.inner_text("#checklist .chk-leave"), page.inner_text("#checklist .chk-leave").replace("\n", " ")[:200])
    check("checklist-check-alcohol", "獺祭" in page.inner_text("#checklist .chk-check"), page.inner_text("#checklist .chk-check").replace("\n", " ")[:120])
    before_prog = page.inner_text("#chk-progress")
    first_cb = page.locator("#checklist input[data-chk]").first
    first_cb.check()
    page.wait_for_timeout(250)
    after_prog = page.inner_text("#chk-progress")
    check("checklist-progress", before_prog != after_prog and after_prog.startswith("1/"), f"{before_prog} -> {after_prog}")
    checks_ls = page.evaluate("JSON.parse(localStorage.getItem('carrier-check-checks-v1')||'{}')")
    check("checklist-ls-saved", isinstance(checks_ls, dict) and len(checks_ls) == 1, str(checks_ls)[:120])

    # 인쇄 스타일 검증: print 미디어에서 #print-sheet 만 보이고 나머지는 숨김
    print_rule = page.evaluate("""() => {
      const sheets = Array.from(document.styleSheets);
      let found = false;
      for (const sh of sheets) {
        let rules = [];
        try { rules = Array.from(sh.cssRules); } catch (e) { continue; }
        for (const r of rules) {
          if (r.cssText && r.cssText.includes('@page') && /A4/i.test(r.cssText)) found = true;
        }
      }
      return found;
    }""")
    check("print-css-a4", print_rule, "@page rule with size A4")
    check("print-sheet-body-child", page.evaluate("document.querySelector('#print-sheet').parentElement.tagName") == "BODY", "direct body child")
    page.emulate_media(media="print")
    page.wait_for_timeout(200)
    check("print-sheet-visible", page.locator("#print-sheet").is_visible(), "print sheet visible under print media")
    check("print-header-hidden", not page.locator(".site-header").is_visible(), "site header hidden under print media")
    ps_txt = page.inner_text("#print-sheet") if page.locator("#print-sheet").is_visible() else ""
    check("print-sheet-content", ("귀국 캐리어 체크리스트" in ps_txt) and ("도쿄 3박4일 쇼핑백" in ps_txt) and ("松阪牛" in ps_txt) and ("출처: GenRank.com" in ps_txt), ps_txt.replace("\n", " ")[:200])
    # print 미디어 스크린샷(PDF 대용) 저장
    page.pdf(path=os.path.join(SHOTS, "v2-checklist-print.pdf"), format="A4", print_background=True)
    page.emulate_media(media="screen")
    page.wait_for_timeout(200)
    scroll_to(page, "#tool-checklist")
    page.evaluate("window.scrollBy(0, -70)")
    page.wait_for_timeout(250)
    page.screenshot(path=os.path.join(SHOTS, "v2-desktop-checklist.png"))

    # ② 면세 한도 잔액 계산기 — 품목 추가·수량 변경 → 남은 한도 바 갱신
    scroll_to(page, "#tool-calc")
    calc0 = page.inner_text("#calc-rows")
    check("calc-rows-5", page.locator("#calc-rows .calc-row").count() == 5, str(page.locator("#calc-rows .calc-row").count()))
    check("calc-limits", all(x in calc0 for x in ["기본 면세 $800", "주류 2L · $400", "향수 100mL", "담배 200개비", "의약품·건기식 6병"]), calc0.replace("\n", " ")[:200])
    check("calc-from-cart", ("720mL" in calc0) and ("100mL" in calc0) and ("1병" in calc0), calc0.replace("\n", " ")[:260])
    page.select_option("#calc-kind", "tobacco")
    page.fill("#calc-name", "면세 담배")
    page.fill("#calc-qty", "200")
    page.click('#calc-add-form button[type="submit"]')
    page.wait_for_timeout(300)
    calc1 = page.inner_text("#calc-rows")
    check("calc-add-item", ("담배 200개비" in calc1) and ("남은 0개비" in calc1) and ("면세 담배" in page.inner_text("#calc-extra")), calc1.replace("\n", " ")[-260:])
    qty_inp = page.locator("#calc-extra input[data-calc-qty]").first
    qty_inp.fill("250")
    page.wait_for_timeout(300)
    calc2 = page.inner_text("#calc-rows")
    check("calc-qty-change", "초과 50개비" in calc2, calc2.replace("\n", " ")[-260:])
    check("calc-over-class", page.locator("#calc-rows .calc-row.over").count() >= 1, str(page.locator("#calc-rows .calc-row.over").count()))
    page.fill("#calc-kind", "basic") if False else None
    page.select_option("#calc-kind", "basic")
    page.fill("#calc-name", "면세점 스카프")
    page.fill("#calc-usd", "900")
    page.fill("#calc-qty", "1")
    page.click('#calc-add-form button[type="submit"]')
    page.wait_for_timeout(300)
    calc3 = page.inner_text("#calc-rows")
    check("calc-basic-over", "초과 $" in calc3 and "기본 면세 $800" in calc3, calc3.replace("\n", " ")[:220])
    # 정리: 추가 품목 삭제
    while page.locator("#calc-extra [data-calc-remove]").count():
        page.locator("#calc-extra [data-calc-remove]").first.click()
        page.wait_for_timeout(150)
    check("calc-remove", page.locator("#calc-extra [data-calc-remove]").count() == 0, "removed")
    page.screenshot(path=os.path.join(SHOTS, "v2-desktop-calc.png"))

    # 5) 새로고침 후 유지: 캐리어·D-Day·체크 상태·프리셋 (도쿄 프리셋 상태)
    page.reload(wait_until="networkidle")
    wait_ready(page)
    check("reload-cart-persist", page.locator("#verdict-items .cart-item").count() == 4, str(page.locator("#verdict-items .cart-item").count()))
    check("reload-dday-persist", ("출국까지 D-5" in page.inner_text("#locker-dday")) and ("귀국까지 D-12" in page.inner_text("#locker-dday")), page.inner_text("#locker-dday").replace("\n", " "))
    chk_after = page.locator("#checklist input[data-chk]:checked").count()
    check("reload-check-persist", chk_after >= 1, str(chk_after))
    check("reload-locker-bags", "도쿄 3박4일 쇼핑백" in page.inner_text("#locker-bags"), page.inner_text("#locker-bags").replace("\n", " ")[:150])
    dec_tokyo = page.inner_text("#declaration")
    check("declare-blocked-tokyo", ("반입 불가·확인 필요" in dec_tokyo) and ("松阪牛" in dec_tokyo) and ("パブロンSゴールドW" in dec_tokyo), dec_tokyo.replace("\n", " ")[:200])

    # ④ 세관 자진신고서 요약 + 공식 링크 — 유럽 프리셋(신고·과세 + 반입불가 둘 다 있는 상태)
    page.click('[data-preset="europe"]')
    page.wait_for_timeout(600)
    scroll_to(page, "#tool-declare")
    dec = page.inner_text("#declaration")
    check("declare-blocks", ("신고·과세 대상" in dec) and ("주류 2,250mL" in dec) and ("향수 160mL" in dec), dec.replace("\n", " ")[:220])
    check("declare-text", "자진신고" in page.inner_text("#declare-text") and "관세청 125" in page.inner_text("#declare-text"), page.inner_text("#declare-text")[:160].replace("\n", " "))
    links = page.eval_on_selector_all("#official-links a", "els => els.map(a => a.getAttribute('href'))")
    check("declare-official-links", any("customs.go.kr" in (h or "") for h in links) and any("qia.go.kr" in (h or "") for h in links) and any("tel:125" in (h or "") for h in links) and any("incheon_airport" in (h or "") for h in links), str(links))
    page.click("#declare-copy")
    page.wait_for_timeout(300)
    check("declare-copy-toast", "자진신고서 요약" in page.inner_text("#toast"), page.inner_text("#toast"))
    page.screenshot(path=os.path.join(SHOTS, "v2-desktop-declare.png"))

    # ③ 공유 링크 (유럽 프리셋: 품목 4개 + D-Day 포함)
    scroll_to(page, "#tool-share")
    share_url = page.input_value("#share-url")
    check("share-url-has-bag", "bag=" in share_url, share_url[:120])
    page.click("#share-btn")
    page.wait_for_timeout(400)
    status = page.inner_text("#share-status")
    check("share-copy-status", "복사" in status, status)
    check("share-url-in-addressbar", "bag=" in page.url, page.url[:150])
    try:
        clip = page.evaluate("navigator.clipboard.readText()")
    except Exception:  # noqa: BLE001
        clip = ""
    if clip:
        check("share-clipboard", clip == share_url, clip[:120])

    page2 = context.new_page()
    rec2 = Rec("v2-share-restore")
    rec2.watch(page2)
    out2 = {"tag": "v2-share-restore", "assertions": rec2.assertions, "consoleErrors": rec2.consoleErrors, "pageErrors": rec2.pageErrors}
    page2.goto(share_url, wait_until="networkidle")
    wait_ready(page2)
    rec2.check("share-restores-items", page2.locator("#verdict-items .cart-item").count() == 4, str(page2.locator("#verdict-items .cart-item").count()))
    rec2.check("share-restores-banner", "신고·과세 대상이 있습니다" in page2.inner_text("#verdict-summary"), page2.inner_text("#verdict-summary")[:140].replace("\n", " "))
    rec2.check("share-restores-bag-name", "유럽 와인·향수 캐리어" in page2.inner_text("#instant-card"), page2.inner_text("#instant-card")[:120].replace("\n", " "))
    rec2.check("share-restores-dday", "출국까지 D-5" in page2.inner_text("#locker-dday"), page2.inner_text("#locker-dday").replace("\n", " "))
    rec2.check("share-restores-calc-extra", page2.locator("#calc-extra [data-calc-remove]").count() == 0, "calc extra empty")
    rec2.check("share-restores-console", len(rec2.consoleErrors) == 0 and len(rec2.pageErrors) == 0, str(rec2.pageErrors)[:200])
    page2.close()
    results.append(out2)

    check("reload-console-errors-0", len(rec.consoleErrors) == 0 and len(rec.pageErrors) == 0, "; ".join(rec.consoleErrors + rec.pageErrors)[:300])

    results.append(out)
    context.close()


def test_v2_deeplinks(results, browser, base_url):
    rec = Rec("v2-deeplink")
    context = browser.new_context(viewport={"width": 1280, "height": 800}, locale="ko-KR", timezone_id="Asia/Seoul")
    page = context.new_page()
    rec.watch(page)
    out = {"tag": "v2-deeplink", "assertions": rec.assertions, "consoleErrors": rec.consoleErrors, "pageErrors": rec.pageErrors}
    check = rec.check

    # /?country=ja&cat=products-health-otc (랜딩 딥링크)
    page.goto(base_url + "/?country=ja&cat=products-health-otc", wait_until="networkidle")
    wait_ready(page)
    check("deeplink-ja-otc", page.get_attribute('[data-gift-lang="ja"]', "aria-selected") == "true" and "일반의약품" in page.inner_text("#gift-head") and page.locator("#gift-grid .gift-card").count() == 20, page.inner_text("#gift-head")[:100].replace("\n", " "))
    check("deeplink-title", "귀국 캐리어 판독기" in page.title(), page.title())

    # /?country=en&cat=products-food-snacks
    page.goto(base_url + "/?country=en&cat=products-food-snacks", wait_until="networkidle")
    wait_ready(page)
    grid = page.inner_text("#gift-grid")
    check("deeplink-en-snacks", page.get_attribute('[data-gift-lang="en"]', "aria-selected") == "true" and "Jack Link" in grid and "Chomps" in grid, grid[:120].replace("\n", " "))

    # /?cat=places-travel-countries (여행지 카테고리 딥링크)
    page.goto(base_url + "/?cat=places-travel-countries#destinations", wait_until="networkidle")
    wait_ready(page)
    check("deeplink-dest-cat", "국가" in page.inner_text("#dest-caption") and "일본" in page.inner_text("#dest-list"), page.inner_text("#dest-caption")[:120])

    # /?q=パブロン
    page.goto(base_url + "/?q=" + "パブロン", wait_until="networkidle")
    wait_ready(page)
    check("deeplink-q-prefill", page.input_value("#hero-search") == "パブロン" and "パブロンSゴールドW" in page.inner_text("#hero-search-results"), page.inner_text("#hero-search-results")[:120].replace("\n", " "))

    # 깨진 ?bag= → 안전 복구 + 안내 배너
    page.goto(base_url + "/?bag=@@@not-a-bag@@@", wait_until="networkidle")
    wait_ready(page)
    notice = page.inner_text("#notice-banner")
    check("broken-bag-notice", page.locator("#notice-banner").is_visible() and "읽을 수 없어" in notice and "빈 캐리어로" in notice, notice[:140])
    check("broken-bag-app-ok", page.locator("#verdict-items .cart-item").count() == 0 and "2,859" in page.inner_text(".hook-card"), "app works with empty bag")
    check("broken-bag-cleaned-url", "bag=" not in page.url, page.url)
    page.click("[data-notice-close]")
    page.wait_for_timeout(150)
    check("notice-close", not page.locator("#notice-banner").is_visible(), "closed")

    # ?bag= 가 유효하지 않은 품목명을 포함해도 건너뛰고 동작 (인코딩 형식은 정상)
    import base64
    bad_payload = json.dumps({"v": 2, "n": "부분 복구", "d": None, "g": ["ko", "products-health-otc"], "t": ["", ""],
                              "c": [["products-health-otc", "ko", "없는품목XYZ", 1, "", "", ""],
                                    ["products-health-otc", "ko", "타이레놀", "1", "", "", "5"]], "x": []}, ensure_ascii=False)
    b = base64.urlsafe_b64encode(bad_payload.encode("utf-8")).decode("ascii").rstrip("=")
    page.goto(base_url + "/?bag=" + b, wait_until="networkidle")
    wait_ready(page)
    check("partial-bag-skip", page.locator("#verdict-items .cart-item").count() == 1 and "건너뛰었" in page.inner_text("#notice-banner"), page.inner_text("#notice-banner")[:120])
    check("partial-bag-console", len(rec.consoleErrors) == 0 and len(rec.pageErrors) == 0, "; ".join(rec.consoleErrors + rec.pageErrors)[:300])

    results.append(out)
    context.close()


def test_v2_errors(results, browser, base_url):
    rec = Rec("v2-errors")
    context = browser.new_context(viewport={"width": 1280, "height": 800}, locale="ko-KR", timezone_id="Asia/Seoul")
    page = context.new_page()
    rec.watch(page)
    out = {"tag": "v2-errors", "assertions": rec.assertions, "consoleErrors": rec.consoleErrors, "pageErrors": rec.pageErrors}
    check = rec.check

    # 1) API 프록시 오류(500) → 안내 배너 + 실패 사유 + 다시 시도 → 성공하면 해제
    page.route("**/api/genrank/**", lambda route: route.fulfill(status=500, content_type="application/json", body='{"error":"upstream"}'))
    page.goto(base_url + "/?api=1", wait_until="networkidle")
    wait_ready(page)
    page.wait_for_selector("#api-banner:not([hidden])", timeout=5000)
    banner = page.inner_text("#api-banner")
    check("api-error-banner", ("실시간 API 연결 실패" in banner) and ("실패 사유: HTTP 500" in banner) and ("정적 스냅샷으로 계속 동작" in banner), banner.replace("\n", " ")[:200])
    check("api-error-retry-btn", page.locator("#api-retry").count() == 1, "retry button present")
    check("api-error-mode-snapshot", page.get_attribute("#api-mode", "data-state") == "snapshot" and "정적 스냅샷" in page.inner_text("#api-mode"), page.inner_text("#api-mode")[:120])
    check("api-error-app-still-works", page.locator("#verdict-empty").is_visible() and "2,859" in page.inner_text(".hook-card"), "app still usable")
    page.screenshot(path=os.path.join(SHOTS, "v2-desktop-api-error.png"))

    page.unroute("**/api/genrank/**")
    page.route("**/api/genrank/**", lambda route: route.fulfill(status=200, content_type="application/json", body='{"week_start":"2026-12-20"}'))
    page.click("#api-retry")
    page.wait_for_timeout(600)
    check("api-retry-live", page.get_attribute("#api-mode", "data-state") == "live" and "실시간 연결" in page.inner_text("#api-mode"), page.inner_text("#api-mode")[:120])
    check("api-banner-hidden-after-retry", not page.locator("#api-banner").is_visible(), "banner hidden")

    results.append(out)
    context.close()

    # 2) 데이터 로드 실패 → 오류 카드 + 사유 + 다시 시도 → 복구
    rec2 = Rec("v2-data-error")
    context2 = browser.new_context(viewport={"width": 1280, "height": 800}, locale="ko-KR", timezone_id="Asia/Seoul")
    page2 = context2.new_page()
    rec2.watch(page2)
    out2 = {"tag": "v2-data-error", "assertions": rec2.assertions, "consoleErrors": rec2.consoleErrors, "pageErrors": rec2.pageErrors}
    page2.route("**/data/simulation.json", lambda route: route.abort())
    page2.goto(base_url + "/", wait_until="domcontentloaded")
    page2.wait_for_selector("#data-error:not([hidden])", timeout=8000)
    err_txt = page2.inner_text("#data-error")
    rec2.check("data-error-card", ("데이터를 불러오지 못했습니다" in err_txt) and ("실패 사유" in err_txt) and ("다시 시도" in err_txt), err_txt.replace("\n", " ")[:200])
    rec2.check("data-error-no-ready", page2.get_attribute("html", "data-app-ready") is None, "not marked ready while failed")
    page2.screenshot(path=os.path.join(SHOTS, "v2-desktop-data-error.png"))
    page2.unroute("**/data/simulation.json")
    page2.click("#data-retry")
    page2.wait_for_selector('html[data-app-ready="1"]', timeout=15000)
    page2.wait_for_timeout(400)
    rec2.check("data-retry-recovered", not page2.locator("#data-error").is_visible() and "2,859" in page2.inner_text(".hook-card"), "recovered after retry")
    rec2.check("data-retry-console", len(rec2.consoleErrors) <= 1 and len(rec2.pageErrors) == 0, "; ".join(rec2.consoleErrors)[:200])
    results.append(out2)
    context2.close()

    # 3) 손상된 localStorage → 안전 초기화
    rec3 = Rec("v2-corrupt-storage")
    context3 = browser.new_context(viewport={"width": 1280, "height": 800}, locale="ko-KR", timezone_id="Asia/Seoul")
    context3.add_init_script("""() => { try {
      localStorage.setItem('carrier-check-v1', '{corrupt');
      localStorage.setItem('carrier-check-locker-v1', '[]');
      localStorage.setItem('carrier-check-checks-v1', '"oops"');
      localStorage.setItem('carrier-check-calc-v1', '{bad json');
    } catch (e) {} }""")
    page3 = context3.new_page()
    rec3.watch(page3)
    out3 = {"tag": "v2-corrupt-storage", "assertions": rec3.assertions, "consoleErrors": rec3.consoleErrors, "pageErrors": rec3.pageErrors}
    page3.goto(base_url + "/", wait_until="networkidle")
    wait_ready(page3)
    rec3.check("corrupt-storage-recovers", "2,859" in page3.inner_text(".hook-card") and page3.locator("#verdict-empty").is_visible(), "app booted with clean state")
    rec3.check("corrupt-storage-no-errors", len(rec3.consoleErrors) == 0 and len(rec3.pageErrors) == 0, "; ".join(rec3.consoleErrors + rec3.pageErrors)[:200])
    # 초기화 후 정상 동작(검색 → 담기)
    page3.fill("#hero-search", "향수")
    page3.wait_for_timeout(350)
    rec3.check("corrupt-storage-search", page3.locator("#hero-search-results .hsr-item").count() >= 1, str(page3.locator("#hero-search-results .hsr-item").count()))
    results.append(out3)
    context3.close()


def test_v2_landing(results, browser, base_url):
    context = browser.new_context(viewport={"width": 1280, "height": 800}, locale="ko-KR", timezone_id="Asia/Seoul")
    page = context.new_page()
    rec = Rec("v2-landing")
    rec.watch(page)
    out = {"tag": "v2-landing", "assertions": rec.assertions, "consoleErrors": rec.consoleErrors, "pageErrors": rec.pageErrors}
    check = rec.check
    titles, canonicals = [], []
    for path, spec in LANDINGS.items():
        resp = page.goto(base_url + path, wait_until="domcontentloaded")
        page.wait_for_timeout(200)
        check(f"landing-{path}-status", resp is not None and resp.status == 200, f"status={resp.status if resp else None}")
        title = page.title()
        titles.append(title)
        canonical = page.get_attribute('link[rel="canonical"]', "href") or ""
        canonicals.append(canonical)
        desc = page.get_attribute('meta[name="description"]', "content") or ""
        check(f"landing-{path}-title", spec["title"] in title, title)
        check(f"landing-{path}-desc", len(desc) >= 60, f"len={len(desc)}")
        check(f"landing-{path}-canonical", canonical == SITE + path, canonical)
        expected_og = f"{SITE}/og/{path.strip('/').replace('/', '-')}.png"
        check(f"landing-{path}-og", (page.get_attribute('meta[property="og:url"]', "content") or "") == SITE + path and (page.get_attribute('meta[property="og:image"]', "content") or "") == expected_og, "og:url/og:image")
        body_txt = page.inner_text("body")
        check(f"landing-{path}-must", all(m in body_txt for m in spec["must"]), str([m for m in spec["must"] if m not in body_txt]))
        check(f"landing-{path}-source", ("출처: GenRank.com" in body_txt or "Source: GenRank.com" in body_txt), "source mark")
        check(f"landing-{path}-deeplink", page.locator(f'a[href^="{spec["deeplink"]}"]').count() >= 1, spec["deeplink"])
        check(f"landing-{path}-no-appjs", page.locator('script[src*="app.js"]').count() == 0, "static page without app.js")
        check(f"landing-{path}-h1", page.locator("h1").count() == 1, str(page.locator("h1").count()))
        if spec["min_rows"]:
            check(f"landing-{path}-rows", page.locator(".landing-table tbody tr").count() >= spec["min_rows"], str(page.locator(".landing-table tbody tr").count()))
        # JSON-LD 검사
        lds = page.eval_on_selector_all('script[type="application/ld+json"]', "els => els.map(e => e.textContent)")
        ld_ok = False
        types = []
        try:
            data = json.loads(lds[0])
            graph = data.get("@graph", [])
            types = [g.get("@type") for g in graph]
            faq = next((g for g in graph if g.get("@type") == "FAQPage"), None)
            crumb = next((g for g in graph if g.get("@type") == "BreadcrumbList"), None)
            item = next((g for g in graph if g.get("@type") == "ItemList"), None)
            ld_ok = bool(faq and faq.get("mainEntity") and crumb and crumb.get("itemListElement") and "WebPage" in types and item and item.get("itemListElement"))
        except Exception as ex:  # noqa: BLE001
            check(f"landing-{path}-jsonld-parse", False, str(ex))
        check(f"landing-{path}-jsonld", ld_ok, str(types))
        # FAQ 가시 텍스트 존재
        check(f"landing-{path}-faq-visible", page.locator("#faq details").count() >= 3, str(page.locator("#faq details").count()))
        # 관련 페이지 상호 링크
        rel = page.eval_on_selector_all(".landing-related a", "els => els.map(a => a.getAttribute('href'))")
        check(f"landing-{path}-related", all(p in rel for p in LANDINGS if p != path), str(rel)[:200])
        check(f"landing-{path}-console", len(rec.consoleErrors) == 0 and len(rec.pageErrors) == 0, "; ".join(rec.consoleErrors + rec.pageErrors)[:200])
        if path == "/ja/otc/":
            page.screenshot(path=os.path.join(SHOTS, "v2-landing-otc.png"), full_page=False)
        if path == "/compare/":
            page.screenshot(path=os.path.join(SHOTS, "v2-landing-compare.png"), full_page=False)
    check("landing-titles-unique", len(set(titles)) == len(titles), str(titles)[:300])
    check("landing-canonicals-unique", len(set(canonicals)) == len(canonicals), str(canonicals)[:300])

    # sitemap·robots
    sm = page.goto(base_url + "/sitemap.xml", wait_until="domcontentloaded").text()
    check("sitemap-all-landings", all(f"{SITE}{p}" in sm for p in LANDINGS), sm[:200])
    check("sitemap-main", f"{SITE}/</loc>" in sm, "main url in sitemap")
    rb = page.goto(base_url + "/robots.txt", wait_until="domcontentloaded").text()
    check("robots-sitemap", f"Sitemap: {SITE}/sitemap.xml" in rb, rb[:120])
    results.append(out)
    context.close()


def test_security_static(results):
    rec = Rec("static-security")
    out = {"tag": "static-security", "assertions": rec.assertions, "consoleErrors": [], "pageErrors": []}
    check = rec.check
    files = []
    for root, _, names in os.walk(DIST):
        for n in names:
            files.append(os.path.join(root, n))
    rels = [os.path.relpath(f, DIST) for f in files]
    check("dist-no-snapshot", not any("genrank_snapshot" in r for r in rels), str([r for r in rels if "snapshot" in r]))
    check("dist-no-raw", not any(r.startswith("data/raw") or "categories_" in r for r in rels), "no raw/categories files")
    grk = []
    for f in files:
        try:
            data = open(f, "rb").read()
        except Exception:  # noqa: BLE001
            continue
        if b"grk_" in data:
            grk.append(os.path.relpath(f, DIST))
    check("dist-no-grk-key", len(grk) == 0, str(grk))
    grk_src = []
    for f in [os.path.join(ROOT, "src", "app.js"), os.path.join(ROOT, "src", "index.html"), os.path.join(ROOT, "src", "styles.css")]:
        if b"grk_" in open(f, "rb").read():
            grk_src.append(os.path.basename(f))
    check("src-no-grk-key", len(grk_src) == 0, str(grk_src))
    check("dist-has-404", "404.html" in rels, "404.html present")
    dist_txt = open(os.path.join(DIST, "index.html"), encoding="utf-8").read() + open(os.path.join(DIST, "app.js"), encoding="utf-8").read()
    check("no-company-internal-leak", ("hanatour.biz" not in dist_txt) and ("hanatour.com" not in dist_txt) and ("ugi@" not in dist_txt), "no internal domains/emails")
    check("no-plain-personal-phone", "8560-6258" not in dist_txt and "010-8560" not in dist_txt, "no personal phone in dist")
    check("dist-bundle-size", all(os.path.getsize(f) < 3_000_000 for f in files), f"max={max(os.path.getsize(f) for f in files):,}")
    # v4: README 상단 화면 미리보기 — docs/screenshots 상대경로 이미지가 실제 파일로 존재해야 렌더된다
    readme = open(os.path.join(ROOT, "README.md"), encoding="utf-8").read()
    imgs = re.findall(r"!\[[^\]]*\]\((docs/screenshots/[^)]+)\)", readme)
    check("readme-preview-images", len(imgs) >= 8 and all(os.path.exists(os.path.join(ROOT, p)) for p in imgs), f"{len(imgs)} images; missing={[p for p in imgs if not os.path.exists(os.path.join(ROOT, p))]}")
    check("readme-v4-item-urls", all(SITE + p in readme for p in ["/item/pabron-s-gold-w/", "/ja/otc/", "/compare/"]), "v4 live URL list in README")
    # v5: README API 경로 표 · 자동 갱신 워크플로 · 이용 순간 문구
    check("readme-v5-api-table", all(x in readme for x in ["/api/genrank/", "https://www.genrank.com/api/v2/", "GENRANK_API_KEY", "X-GenRank-Source"]), "v5 API path table in README")
    check("readme-v5-refresh-workflow", (".github/workflows/refresh-genrank.yml" in readme) and ("workflow_dispatch" in readme) and ("scripts/refresh_week.py" in readme), "refresh workflow documented in README")
    check("readme-v5-moment", all(x in readme for x in ["귀국 전날 밤", "돈키호테", "다시 꺼내", "매주 월요일"]), "v5 user-moment copy in README")
    check("readme-v5-og-per-page", "og/item-pabron-s-gold-w.png" in readme and "og/ja-otc.png" in readme, "per-page og:image listed in README")
    wf = os.path.join(ROOT, ".github", "workflows", "refresh-genrank.yml")
    wf_txt = open(wf, encoding="utf-8").read() if os.path.exists(wf) else ""
    check("workflow-exists-cron", bool(wf_txt) and ("schedule:" in wf_txt) and ("cron: '0 3 * * 1'" in wf_txt) and ("workflow_dispatch:" in wf_txt), "weekly Monday 03:00 UTC cron + dispatch")
    check("workflow-secret-guard", ("secrets.GENRANK_API_KEY" in wf_txt) and ("GENRANK_API_KEY missing" in wf_txt) and ("has_key=false" in wf_txt), "missing secret → warning + skip")
    check("workflow-no-hardcoded-key", not re.search(r"grk_[A-Za-z0-9]", wf_txt), "no key literal in workflow")
    check("workflow-runs-pipeline", all(x in wf_txt for x in ["scripts/fetch_genrank.py", "scripts/simulate.py", "scripts/refresh_week.py", "scripts/build_dist.py"]), "fetch→simulate→refresh_week→build_dist")
    rw = os.path.join(ROOT, "scripts", "refresh_week.py")
    check("refresh-week-script", os.path.exists(rw) and "week_start" in open(rw, encoding="utf-8").read(), "refresh_week.py present")
    week_state = os.path.join(ROOT, ".github", "genrank_week_state.json")
    check("week-state-tracked", os.path.exists(week_state) and "2026-12-20" in open(week_state, encoding="utf-8").read(), "week state file")
    og_dir = os.path.join(DIST, "og")
    og_files = sorted(os.listdir(og_dir)) if os.path.isdir(og_dir) else []
    check("dist-page-og-count", len(og_files) == 12 and all(os.path.getsize(os.path.join(og_dir, f)) > 20000 for f in og_files), f"{len(og_files)} files")
    results.append(out)


# ──────────────────────────────────────────────────────────────
# C. v3 정적 HTML — JS 미실행 크롤러·심사용(교차분석 요약 · 대표 반전 품목 6선 · 품목별 정적 페이지)
# ──────────────────────────────────────────────────────────────
V3_ITEMS = {
    "/item/pabron-s-gold-w/": ("パブロンSゴールドW", "ja", "반입금지·검역"),
    "/item/idatenokura/": ("伊達のくら", "ja", "주의·조건부"),
    "/item/matsusakagyu/": ("松阪牛", "ja", "반입금지·검역"),
    "/item/anker-nano-power-bank-10000/": ("Anker Nano Power Bank", "ja", "주의·조건부"),
    "/item/jack-links/": ("Jack Link’s", "en", "반입금지·검역"),
    "/item/jackery-explorer-1000-v2/": ("Jackery Explorer 1000 v2", "en", "반입금지·검역"),
}


def test_v3_static(results, browser, base_url):
    rec = Rec("v3-static")
    context = browser.new_context(viewport={"width": 1280, "height": 800}, locale="ko-KR", timezone_id="Asia/Seoul")
    page = context.new_page()
    rec.watch(page)
    out = {"tag": "v3-static", "assertions": rec.assertions, "consoleErrors": rec.consoleErrors, "pageErrors": rec.pageErrors}
    check = rec.check

    # 1) JS 를 전혀 실행하지 않은 원본 HTML 응답으로 확인
    import urllib.request
    with urllib.request.urlopen(base_url + "/") as resp:
        raw = resp.read().decode("utf-8")
    raw_txt = re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", re.sub(r"<(script|style).*?</\1>", " ", raw, flags=re.S))).strip()
    check("raw-v3-diff-phrase", all(x in raw for x in ["단순 약품 체커가 아닌", "한·일·북미 3개국 AI 추천", "2,859개", "전수 교차 분석"]), "diff phrase in raw HTML")
    check("raw-v3-three-country", all(x in raw for x in ["50.5%", "50.8%", "46.3%", "4 / 8", "941개 중 475개", "1,007개 중 512개", "911개 중 422개"]), "3-country summary in raw HTML")
    check("raw-v3-e-links", (raw.count("https://www.genrank.com/ja-jp/e/") >= 4) and (raw.count("https://www.genrank.com/en-us/e/") >= 2), f"ja={raw.count('https://www.genrank.com/ja-jp/e/')} en={raw.count('https://www.genrank.com/en-us/e/')}")
    check("raw-v3-item-pages", all(p in raw for p in V3_ITEMS), str([p for p in V3_ITEMS if p not in raw]))
    check("raw-v3-case-ids", all(f'id="{cid}"' in raw for cid in ["case-pabron", "case-idatenokura", "case-matsusakagyu", "case-anker", "case-jack-links", "case-jackery"]), "case anchor ids")
    check("raw-v3-weekly-note", ("북마크" in raw) and ("주간 인덱스가 갱신되면" in raw), "weekly revisit note in raw HTML")
    check("raw-v3-text-length", len(raw_txt) >= 6000, f"text chars={len(raw_txt)}")
    # v4: 경쟁작 대비 차별화 문구 · GenRank.com 정의 · 실시간 API 우선 연결/스냅샷 통계 보조 문장(정적 HTML)
    check("raw-v4-diff-phrase", all(x in raw for x in [
        "단순 공항 반입 판정기가 아닙니다", "AI 답변 속에서 반복 추천된 브랜드를 집계해 순위를 매기는 곳",
        "실시간 API 우선 연결", "주간 스냅샷 통계 보조", "한국 50.5% · 일본 50.8% · 북미 46.3%",
    ]), "v4 diff phrase + GenRank definition + architecture note in raw HTML")

    # 2) 렌더 후 대표 반전 품목 6선
    page.goto(base_url + "/", wait_until="networkidle")
    wait_ready(page)
    brief_txt = page.inner_text("#hero-brief")
    check("brief-visible", ("단순 약품 체커가 아닌" in brief_txt) and ("50.5%" in brief_txt) and ("북마크" in brief_txt), brief_txt.replace("\n", " ")[:180])
    check("brief-v4-genrank-def", ("AI 답변 속에서 반복 추천된 브랜드를 집계해 순위를 매기는 곳" in brief_txt) and ("실시간 API 우선 연결" in brief_txt) and ("주간 스냅샷 통계 보조" in brief_txt), brief_txt.replace("\n", " ")[:200])
    check("case-cards-6", page.locator("#case-grid .case-card").count() == 6, str(page.locator("#case-grid .case-card").count()))
    check("case-cards-genrank-links", page.locator("#case-grid .case-card a[href^='https://www.genrank.com/']").count() >= 6, str(page.locator("#case-grid .case-card a[href^='https://www.genrank.com/']").count()))
    check("case-cards-detail-links", all(page.locator(f"#case-grid a[href='{p}']").count() >= 1 for p in V3_ITEMS), "detail links")
    grid_txt = page.inner_text("#case-grid")
    check("case-cards-text", all(x in grid_txt for x in ["パブロンSゴールドW", "伊達のくら", "松阪牛", "Anker Nano Power Bank", "Jack Link’s", "Jackery Explorer 1000 v2", "디히드로코데인", "160Wh"]), grid_txt.replace("\n", " ")[:200])
    scroll_to(page, "#hero-brief")
    page.wait_for_timeout(250)
    page.screenshot(path=os.path.join(SHOTS, "v3-desktop-hero-brief.png"))
    page.evaluate("() => { const el = document.querySelector('#static-cases'); if (el) el.scrollIntoView({block:'start', behavior:'instant'}); window.scrollBy(0, -70); }")
    page.wait_for_timeout(300)
    page.screenshot(path=os.path.join(SHOTS, "v3-desktop-static-cases.png"))
    check("v3-overflow-desktop", overflow(page, 1280) <= 1, f"overflow={overflow(page, 1280)}px")

    # 3) 빈 검색 상태 스크린샷(안정성 근거)
    page.evaluate("window.scrollTo(0, 0)")
    page.fill("#hero-search", "zzzz없는검색어")
    page.wait_for_timeout(350)
    empty_txt = page.inner_text("#hero-search-results")
    check("v3-search-empty", ("검색 결과가 없습니다" in empty_txt) and ("추천 검색어" in empty_txt), empty_txt.replace("\n", " ")[:160])
    page.evaluate("() => { const el = document.querySelector('#hero-search'); if (el) el.scrollIntoView({block:'center', behavior:'instant'}); }")
    page.wait_for_timeout(200)
    page.screenshot(path=os.path.join(SHOTS, "v3-desktop-search-empty.png"))
    page.fill("#hero-search", "")
    page.wait_for_timeout(250)

    # 4) 품목별 정적 페이지 6종
    titles = []
    for path, (name, lang, vlabel) in V3_ITEMS.items():
        resp = page.goto(base_url + path, wait_until="domcontentloaded")
        page.wait_for_timeout(150)
        check(f"item{path}-status", resp is not None and resp.status == 200, f"status={resp.status if resp else None}")
        title = page.title()
        titles.append(title)
        check(f"item{path}-title", (name in title) and ("귀국 캐리어 판독기" in title), title)
        canonical = page.get_attribute('link[rel="canonical"]', "href") or ""
        check(f"item{path}-canonical", canonical == SITE + path, canonical)
        check(f"item{path}-og-image", (page.get_attribute('meta[property="og:image"]', "content") or "") == SITE + "/og/" + path.strip("/").replace("/", "-") + ".png", page.get_attribute('meta[property="og:image"]', "content") or "")
        body_txt = page.inner_text("body")
        check(f"item{path}-verdict", (vlabel in body_txt) and (name in body_txt), body_txt.replace("\n", " ")[:120])
        check(f"item{path}-genrank-link", page.locator('a[href^="https://www.genrank.com/"]').count() >= 3, str(page.locator('a[href^="https://www.genrank.com/"]').count()))
        check(f"item{path}-deeplink", page.locator(f'a[href^="/?country={lang}&cat="]').count() >= 1, "deeplink")
        check(f"item{path}-no-appjs", page.locator('script[src*="app.js"]').count() == 0, "static page without app.js")
        check(f"item{path}-h1", page.locator("h1").count() == 1, str(page.locator("h1").count()))
        check(f"item{path}-source", ("출처: GenRank.com" in body_txt or "Source: GenRank.com" in body_txt), "source mark")
        lds = page.eval_on_selector_all('script[type="application/ld+json"]', "els => els.map(e => e.textContent)")
        ok = False
        types = []
        try:
            data = json.loads(lds[0])
            types = [g.get("@type") for g in data.get("@graph", [])]
            ok = all(t in types for t in ["WebPage", "BreadcrumbList", "FAQPage", "ItemList"])
        except Exception as ex:  # noqa: BLE001
            check(f"item{path}-jsonld-parse", False, str(ex))
        check(f"item{path}-jsonld", ok, str(types)[:100])
        check(f"item{path}-rows", page.locator(".landing-table tbody tr").count() >= 20, str(page.locator(".landing-table tbody tr").count()))
        check(f"item{path}-console", len(rec.consoleErrors) == 0 and len(rec.pageErrors) == 0, "; ".join(rec.consoleErrors + rec.pageErrors)[:200])
        if path == "/item/pabron-s-gold-w/":
            page.screenshot(path=os.path.join(SHOTS, "v3-item-pabron.png"))
    check("item-titles-unique", len(set(titles)) == len(titles), str(titles)[:200])

    # 5) sitemap: 품목 페이지 포함 + lastmod KST 오늘
    sm = page.goto(base_url + "/sitemap.xml", wait_until="domcontentloaded").text()
    check("v3-sitemap-items", all(f"{SITE}{p}" in sm for p in V3_ITEMS), "item pages in sitemap")
    kst_today = datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=9))).strftime("%Y-%m-%d")
    check("v3-sitemap-lastmod-kst", f"<lastmod>{kst_today}</lastmod>" in sm and "2026-12-23" not in sm and "2026-12-24" not in sm, f"lastmod={kst_today}")

    results.append(out)
    context.close()

    # 6) 모바일 — 새 정적 섹션 가로 오버플로 0 + 스크린샷
    mctx = browser.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2, is_mobile=True, has_touch=True, locale="ko-KR", timezone_id="Asia/Seoul")
    mp = mctx.new_page()
    mrec = Rec("v3-mobile")
    mrec.watch(mp)
    mout = {"tag": "v3-mobile", "assertions": mrec.assertions, "consoleErrors": mrec.consoleErrors, "pageErrors": mrec.pageErrors}
    mp.goto(base_url + "/", wait_until="networkidle")
    wait_ready(mp)
    mrec.check("v3-mobile-case-cards-6", mp.locator("#case-grid .case-card").count() == 6, str(mp.locator("#case-grid .case-card").count()))
    mp.evaluate("() => { const el = document.querySelector('#hero-brief'); if (el) el.scrollIntoView({block:'start', behavior:'instant'}); }")
    mp.wait_for_timeout(250)
    mp.screenshot(path=os.path.join(SHOTS, "v3-mobile-hero-brief.png"))
    mp.evaluate("() => { const el = document.querySelector('#static-cases'); if (el) el.scrollIntoView({block:'start', behavior:'instant'}); window.scrollBy(0, -60); }")
    mp.wait_for_timeout(250)
    mp.screenshot(path=os.path.join(SHOTS, "v3-mobile-static-cases.png"))
    mrec.check("v3-mobile-overflow-cases", overflow(mp, 390) <= 1, f"overflow={overflow(mp, 390)}px")
    mrec.check("v3-mobile-console", len(mrec.consoleErrors) == 0 and len(mrec.pageErrors) == 0, "; ".join(mrec.consoleErrors + mrec.pageErrors)[:200])
    results.append(mout)
    mctx.close()


def test_v5_static(results, browser, base_url):
    """v5: 이용 순간·재방문 안내(첫 화면) · 대체품 · 데이터 옆 GenRank 링크 · 페이지별 og:image."""
    rec = Rec("v5")
    context = browser.new_context(viewport={"width": 1280, "height": 800}, locale="ko-KR", timezone_id="Asia/Seoul")
    page = context.new_page()
    rec.watch(page)
    out = {"tag": "v5", "assertions": rec.assertions, "consoleErrors": rec.consoleErrors, "pageErrors": rec.pageErrors}
    check = rec.check

    import urllib.request
    with urllib.request.urlopen(base_url + "/") as resp:
        raw = resp.read().decode("utf-8")
    check("raw-v5-moment-line", all(x in raw for x in ["id=\"moment-strip\"", "이용 순간", "귀국 전날 밤", "면세점·돈키호테", "다시 꺼내 비교"]), "moment line in raw HTML")
    check("raw-v5-revisit-reasons", all(x in raw for x in ["?bag=", "매주 월요일", "자동 갱신", "대체품", "면세 한도 계산", "기내/위탁 분리"]), "revisit reasons in raw HTML")
    check("raw-v5-genrank-source-links", (raw.count("https://www.genrank.com/") >= 30) and ("/c/products-health-otc" in raw) and ("/c/products-food-snacks" in raw), f"count={raw.count('https://www.genrank.com/')}")

    page.goto(base_url + "/", wait_until="networkidle")
    wait_ready(page)
    strip = page.inner_text("#moment-strip")
    check("moment-strip-visible", page.locator("#moment-strip").is_visible() and all(x in strip for x in ["이용 순간", "귀국 전날 밤", "다음 출국 때", "다시 꺼내 비교", "매주 월요일", "대체품"]), strip.replace("\n", " ")[:200])
    mb = page.locator("#moment-strip").bounding_box()
    check("moment-strip-first-screen", bool(mb) and mb["y"] < 800, str(mb))
    check("moment-points-3", page.locator("#moment-strip .moment-points li").count() == 3, str(page.locator("#moment-strip .moment-points li").count()))
    page.evaluate("window.scrollTo(0, 0)")
    page.wait_for_timeout(200)
    page.screenshot(path=os.path.join(SHOTS, "v5-desktop-moment-strip.png"))
    page.locator("#moment-strip").screenshot(path=os.path.join(SHOTS, "v5-moment-strip-element.png"))

    check("brief-genrank-links", page.locator('#hero-brief a[href^="https://www.genrank.com/"]').count() >= 4, str(page.locator('#hero-brief a[href^="https://www.genrank.com/"]').count()))
    check("cases-category-links", page.locator('#case-grid a[href^="https://www.genrank.com/"][href*="/c/"]').count() >= 6, str(page.locator('#case-grid a[href^="https://www.genrank.com/"][href*="/c/"]').count()))
    check("sim-src-static-links", page.locator('#simulation .sim-src-static a[href^="https://www.genrank.com/"]').count() >= 6, str(page.locator('#simulation .sim-src-static a').count()))
    check("sim-cat-genrank-links", page.locator('#sim-main-cats .sim-cat-src a[href^="https://www.genrank.com/"]').count() >= 8, str(page.locator('#sim-main-cats .sim-cat-src a').count()))
    check("sim-insight-genrank-links", page.locator('#sim-insights .insight-src a[href^="https://www.genrank.com/"]').count() >= 3, str(page.locator('#sim-insights .insight-src a').count()))

    # 대체품 — 도쿄 프리셋(반입금지 2 포함)에서 제안·갈아타기 동작
    page.evaluate("window.scrollTo(0, 0)")
    page.click('[data-preset="tokyo"]')
    page.wait_for_timeout(700)
    scroll_to(page, "#verdict")
    page.wait_for_timeout(400)
    check("v5-alternatives-rendered", page.locator("#verdict-items .ci-alts").count() >= 1, str(page.locator("#verdict-items .ci-alts").count()))
    alt_txt = page.inner_text("#verdict-items .ci-alts")
    check("v5-alternatives-text", ("대체품" in alt_txt) and ("통과" in alt_txt) and ("순위 전체" in alt_txt), alt_txt.replace("\n", " ")[:200])
    check("v5-alternatives-genrank-links", page.locator('#verdict-items .ci-alts a[href^="https://www.genrank.com/"]').count() >= 4, str(page.locator('#verdict-items .ci-alts a').count()))
    before = page.locator("#verdict-items .cart-item").count()
    page.locator("#verdict-items .ci-alt-add").first.click()
    page.wait_for_timeout(500)
    after = page.locator("#verdict-items .cart-item").count()
    check("v5-alternatives-add", after == before + 1, f"{before}->{after}")
    page.evaluate("() => { const el = document.querySelector('#verdict-items .ci-alts'); if (el) el.scrollIntoView({block:'center', behavior:'instant'}); }")
    page.wait_for_timeout(250)
    page.screenshot(path=os.path.join(SHOTS, "v5-desktop-verdict-alternatives.png"))
    page.evaluate("() => { const el = document.querySelector('#sim-main-cats'); if (el) el.scrollIntoView({block:'start', behavior:'instant'}); window.scrollBy(0, -80); }")
    page.wait_for_timeout(250)
    page.screenshot(path=os.path.join(SHOTS, "v5-desktop-sim-cat-links.png"))
    check("v5-overflow-desktop", overflow(page, 1280) <= 1, f"overflow={overflow(page, 1280)}px")

    # 정적 페이지 12종 — 고유 og:image·description, og 이미지 200 PNG
    pages = list(V3_ITEMS) + list(LANDINGS)
    ogs, descs, ok_og = [], [], True
    for p in pages:
        resp = page.goto(base_url + p, wait_until="domcontentloaded")
        page.wait_for_timeout(80)
        og = page.get_attribute('meta[property="og:image"]', "content") or ""
        desc = page.get_attribute('meta[name="description"]', "content") or ""
        exp = SITE + "/og/" + p.strip("/").replace("/", "-") + ".png"
        ogs.append(og); descs.append(desc)
        if og != exp or len(desc) < 60:
            ok_og = False
    check("v5-page-og-unique-12", len(set(ogs)) == 12 and ok_og, f"unique={len(set(ogs))} ok={ok_og}")
    check("v5-page-desc-unique-12", len(set(descs)) == 12 and all(len(d) >= 60 for d in descs), f"unique={len(set(descs))}")
    og_ok = 0
    for p in pages:
        slug = p.strip("/").replace("/", "-")
        try:
            with urllib.request.urlopen(base_url + f"/og/{slug}.png") as r:
                if r.status == 200 and r.headers.get("Content-Type", "").startswith("image/png") and len(r.read()) > 20000:
                    og_ok += 1
        except Exception:  # noqa: BLE001
            pass
    check("v5-page-og-200-png-12", og_ok == 12, f"{og_ok}/12")

    # sitemap lastmod = KST 오늘(2026-12-28)
    sm = page.goto(base_url + "/sitemap.xml", wait_until="domcontentloaded").text()
    kst_today = datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=9))).strftime("%Y-%m-%d")
    check("v5-sitemap-lastmod-today", sm.count(f"<lastmod>{kst_today}</lastmod>") == 17 and "<lastmod>2026-12-26</lastmod>" not in sm, f"today={kst_today}")
    check("v5-console-errors-0", len(rec.consoleErrors) == 0 and len(rec.pageErrors) == 0, "; ".join(rec.consoleErrors + rec.pageErrors)[:200])
    results.append(out)
    context.close()

    # 모바일 — 첫 화면 이용 순간 스트립 가로 오버플로 0
    mctx = browser.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2, is_mobile=True, has_touch=True, locale="ko-KR", timezone_id="Asia/Seoul")
    mp = mctx.new_page()
    mrec = Rec("v5-mobile")
    mrec.watch(mp)
    mout = {"tag": "v5-mobile", "assertions": mrec.assertions, "consoleErrors": mrec.consoleErrors, "pageErrors": mrec.pageErrors}
    mp.goto(base_url + "/", wait_until="networkidle")
    wait_ready(mp)
    mrec.check("v5-mobile-moment-visible", mp.locator("#moment-strip").is_visible() and "귀국 전날 밤" in mp.inner_text("#moment-strip"), "moment strip on mobile")
    mrec.check("v5-mobile-overflow", overflow(mp, 390) <= 1, f"overflow={overflow(mp, 390)}px")
    mp.evaluate("() => { const el = document.querySelector('#moment-strip'); if (el) el.scrollIntoView({block:'center', behavior:'instant'}); }")
    mp.wait_for_timeout(200)
    mp.screenshot(path=os.path.join(SHOTS, "v5-mobile-moment-strip.png"))
    mrec.check("v5-mobile-console", len(mrec.consoleErrors) == 0 and len(mrec.pageErrors) == 0, "; ".join(mrec.consoleErrors + mrec.pageErrors)[:200])
    results.append(mout)
    mctx.close()


def main() -> int:
    os.makedirs(SHOTS, exist_ok=True)
    httpd, port = serve()
    base_url = f"http://127.0.0.1:{port}"
    results = []
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True, args=["--no-sandbox", "--disable-dev-shm-usage"])
        run({"width": 1280, "height": 800}, "desktop", results, browser, base_url)
        run({"width": 390, "height": 844}, "mobile", results, browser, base_url)
        test_v2_flow(results, browser, base_url)
        test_v2_deeplinks(results, browser, base_url)
        test_v2_errors(results, browser, base_url)
        test_v2_landing(results, browser, base_url)
        test_v3_static(results, browser, base_url)
        test_v5_static(results, browser, base_url)
        # 모바일 v2 히어로 스크린샷
        ctx = browser.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2, is_mobile=True, has_touch=True, locale="ko-KR", timezone_id="Asia/Seoul")
        mp = ctx.new_page()
        mp.goto(base_url + "/", wait_until="networkidle")
        wait_ready(mp)
        mp.screenshot(path=os.path.join(SHOTS, "v2-mobile-hero.png"))
        mp.click('[data-preset="tokyo"]')
        mp.wait_for_timeout(500)
        mp.screenshot(path=os.path.join(SHOTS, "v2-mobile-hero-preset.png"))
        ctx.close()
        browser.close()
    httpd.shutdown()
    test_security_static(results)

    report = {"generated_at": time.strftime("%Y-%m-%d %H:%M:%S"), "results": results}
    with open(os.path.join(SHOTS, "verify_report.json"), "w", encoding="utf-8") as f:
        json.dump(report, f, ensure_ascii=False, indent=2)

    all_ok = True
    for r in results:
        bad = [k for k, v in r["assertions"].items() if not v["ok"]]
        all_ok = all_ok and not bad
        print(f"[{r['tag']}] assertions={len(r['assertions'])} failed={len(bad)} consoleErrors={len(r['consoleErrors'])} pageErrors={len(r['pageErrors'])}")
        for k in bad:
            print(f"   FAIL {k}: {r['assertions'][k]['detail'][:220]}")
    print("ALL OK" if all_ok else "SOME FAILED")
    return 0 if all_ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
