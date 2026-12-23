#!/usr/bin/env python3
"""로컬 dist/ 를 띄우고 Playwright(Chromium)로 데스크톱·모바일 검수 + 스크린샷.

사용법: python3 scripts/verify.py [--headed]
산출물: shots/desktop-*.png, shots/mobile-*.png, shots/verify_report.json
"""
from __future__ import annotations

import functools
import http.server
import json
import os
import socketserver
import threading
import time

from playwright.sync_api import sync_playwright

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DIST = os.path.join(ROOT, "dist")
SHOTS = os.path.join(ROOT, "shots")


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


def scroll_to(page, selector):
    page.evaluate("(sel) => { const el = document.querySelector(sel); if (el) el.scrollIntoView({block:'start', behavior:'instant'}); }", selector)
    page.wait_for_timeout(350)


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
    console_errors, page_errors = [], []
    page.on("console", lambda m: console_errors.append(m.text) if m.type == "error" else None)
    page.on("pageerror", lambda e: page_errors.append(str(e)))

    out = {"tag": tag, "viewport": viewport, "assertions": {}, "consoleErrors": console_errors, "pageErrors": page_errors}
    page.goto(base_url + "/", wait_until="networkidle")
    page.wait_for_selector('html[data-app-ready="1"]', timeout=15000)
    page.wait_for_timeout(500)

    def check(name, cond, detail=""):
        out["assertions"][name] = {"ok": bool(cond), "detail": detail}

    # 0) 기본
    title = page.title()
    check("title", "귀국 캐리어 판독기" in title, title)
    hero_txt = page.inner_text("#hero-title")
    check("hero-h1", "공항에서 뺏길까" in hero_txt, hero_txt)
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

    overflow0 = page.evaluate("(w) => Math.max(document.documentElement.scrollWidth, window.innerWidth) - w", viewport["width"])
    check("no-horizontal-overflow-top", overflow0 <= 1, f"overflow={overflow0}px")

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

    # 일본 AI 탭 → 1위 台湾
    page.click('[data-dest-lang="ja"]')
    page.wait_for_timeout(250)
    first_ja = page.inner_text("#dest-list .dest-item:first-child .dest-name")
    check("dest-ja-first", "台湾" in first_ja, first_ja.replace("\n", " "))
    # 다시 ko → 1위 일본 선택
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

    # 선물 언어 ja 전환
    page.click('[data-gift-lang="ja"]')
    page.wait_for_timeout(300)
    grid_txt = page.inner_text("#gift-grid")
    check("gift-ja-otc", "パブロンSゴールドW" in grid_txt and "반입금지·검역" in grid_txt, "パブロン present")
    # 카테고리 칩으로 선물 먹거리 이동가능한지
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
    page.wait_for_timeout(1600)
    page.screenshot(path=os.path.join(SHOTS, f"{tag}-05-gifts-ja.png"))
    ov_gift = page.evaluate("(w) => Math.max(document.documentElement.scrollWidth, window.innerWidth) - w", viewport["width"])
    check("no-horizontal-overflow-gifts", ov_gift <= 1, f"overflow={ov_gift}px")
    page.evaluate("() => { const el = document.querySelector('#gift-head'); if (el) el.scrollIntoView({block:'start', behavior:'instant'}); window.scrollBy(0, -80); }")
    page.wait_for_timeout(300)
    page.screenshot(path=os.path.join(SHOTS, f"{tag}-05b-gifts-ja-grid.png"))
    # 3) 시나리오 A — 일본
    scroll_to(page, "#verdict")
    page.click('[data-demo="japan"]')
    page.wait_for_timeout(700)
    scroll_to(page, "#verdict")
    page.wait_for_timeout(2200)  # 토스트가 사라질 때까지 대기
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
    page.screenshot(path=os.path.join(SHOTS, f"{tag}-06-verdict-japan-top.png"))
    ov_verd = page.evaluate("(w) => Math.max(document.documentElement.scrollWidth, window.innerWidth) - w", viewport["width"])
    check("no-horizontal-overflow-verdict", ov_verd <= 1, f"overflow={ov_verd}px")
    page.evaluate("() => { const el = document.querySelector('#gauges'); if (el) el.scrollIntoView({block:'center', behavior:'instant'}); }")
    page.wait_for_timeout(300)
    page.screenshot(path=os.path.join(SHOTS, f"{tag}-07-verdict-japan-side.png"))

    # 수량/가격 입력 상호작용: 첫 품목 가격 입력 → 기본 합계는 주류라 안 오르지만, 향수 가격 입력 확인
    # (직접 입력 테스트: 향수 가격 120 → $800 게이지에는 안 들어가고, 약 가격 30 → 기본 합계 30)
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
    page.wait_for_timeout(2200)  # 토스트가 사라질 때까지 대기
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
    overflow1 = page.evaluate("(w) => Math.max(document.documentElement.scrollWidth, window.innerWidth) - w", viewport["width"])
    check("no-horizontal-overflow-end", overflow1 <= 1, f"overflow={overflow1}px")
    if is_mobile:
        check("mobile-bar-visible", page.locator("#mobile-bar").is_visible(), "mobile bar")
        check("mobile-count", page.inner_text("#mobile-count") != "0", page.inner_text("#mobile-count"))
        page.evaluate("window.scrollTo(0, document.body.scrollHeight)")
        page.wait_for_timeout(300)
        page.screenshot(path=os.path.join(SHOTS, f"{tag}-11-bottom.png"))

    check("console-errors-0", len(console_errors) == 0, "; ".join(console_errors)[:300])
    check("page-errors-0", len(page_errors) == 0, "; ".join(page_errors)[:300])

    results.append(out)
    context.close()


def main() -> int:
    os.makedirs(SHOTS, exist_ok=True)
    httpd, port = serve()
    base_url = f"http://127.0.0.1:{port}"
    results = []
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True, args=["--no-sandbox", "--disable-dev-shm-usage"])
        run({"width": 1280, "height": 800}, "desktop", results, browser, base_url)
        run({"width": 390, "height": 844}, "mobile", results, browser, base_url)
        browser.close()
    httpd.shutdown()

    report = {"generated_at": time.strftime("%Y-%m-%d %H:%M:%S"), "results": results}
    with open(os.path.join(SHOTS, "verify_report.json"), "w", encoding="utf-8") as f:
        json.dump(report, f, ensure_ascii=False, indent=2)

    all_ok = True
    for r in results:
        bad = [k for k, v in r["assertions"].items() if not v["ok"]]
        all_ok = all_ok and not bad
        print(f"[{r['tag']}] assertions={len(r['assertions'])} failed={len(bad)} consoleErrors={len(r['consoleErrors'])} pageErrors={len(r['pageErrors'])}")
        for k in bad:
            print(f"   FAIL {k}: {r['assertions'][k]['detail'][:200]}")
    print("ALL OK" if all_ok else "SOME FAILED")
    return 0 if all_ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
