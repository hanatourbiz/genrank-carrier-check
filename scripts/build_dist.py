#!/usr/bin/env python3
"""정적 배포본(dist/) 빌드.

- src/ 의 HTML·CSS·JS 와 src/data/{simulation.json, rules.json} 만 dist/ 로 복사
- 원본 순위 응답 스냅샷(data/genrank_snapshot.json·data/raw·data/categories_*.json)은
  GenRank.com 약관 §3(인덱스 대량 재배포 금지) 보호를 위해 배포본에 넣지 않는다(로컬 재현용으로만 보관)
- robots.txt / sitemap.xml / site.webmanifest / og.png 생성
- (선택) worker·functions 는 프로젝트 루트에 그대로 두어 Cloudflare Pages Functions 로 배포 가능
"""
from __future__ import annotations

import html
import json
import os
import re
import shutil
import sys
from datetime import datetime, timedelta, timezone

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build_landing  # noqa: E402  (같은 scripts/ 폴더)

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, "src")
DATA = os.path.join(ROOT, "data")
DIST = os.path.join(ROOT, "dist")
SITE = "https://genrank-carrier-check.pages.dev"

NOT_FOUND_HTML = """<!doctype html>
<html lang="ko">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="robots" content="noindex">
<title>404 — 페이지를 찾을 수 없습니다 · 귀국 캐리어 판독기</title>
<style>
  body { margin: 0; min-height: 100vh; display: grid; place-items: center; background: #f2ecdf; color: #16233a;
         font-family: "Noto Sans CJK KR", "Apple SD Gothic Neo", "Malgun Gothic", sans-serif; }
  main { max-width: 34em; padding: 32px 24px; text-align: center; }
  .stamp { display: inline-block; border: 3px double #c2372c; color: #c2372c; border-radius: 10px; padding: 8px 16px;
           font-weight: 800; font-size: 22px; transform: rotate(-6deg); }
  h1 { font-size: 26px; margin: 18px 0 8px; }
  p { color: #4a5568; line-height: 1.6; }
  a { display: inline-block; margin-top: 16px; background: #16233a; color: #fbf7ee; text-decoration: none;
      padding: 12px 20px; border-radius: 10px; font-weight: 700; }
</style>
</head>
<body>
<main>
  <div class="stamp">404 · 세관 보류</div>
  <h1>이 페이지는 없습니다</h1>
  <p>주소를 다시 확인해 주세요. 이 앱은 한 장짜리 페이지이며, 데이터는 <code>/data/simulation.json</code> 과 <code>/data/rules.json</code> 만 제공합니다.</p>
  <a href="__SITE__/">귀국 캐리어 판독기로 돌아가기</a>
  <p style="margin-top:18px;font-size:12px">데이터 출처: GenRank.com</p>
</main>
</body>
</html>
"""

def _pick_font(candidates: list[str]) -> str:
    """로컬(픽클 작업환경) 우선, 없으면 GitHub Actions 등에 설치한 Noto CJK 글꼴로 대체한다."""
    for c in candidates:
        if os.path.exists(c):
            return c
    return candidates[0]


FONT_SANS = _pick_font([
    "/usr/share/fonts/pickle-hwp/NotoSansCJKkr-Regular.ttf",
    "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc",
    "/usr/share/fonts/opentype/noto/NotoSansCJKkr-Regular.otf",
])
FONT_SERIF = _pick_font([
    "/usr/share/fonts/pickle-hwp/NotoSerifCJKkr-Regular.ttf",
    "/usr/share/fonts/opentype/noto/NotoSerifCJK-Regular.ttc",
    "/usr/share/fonts/opentype/noto/NotoSerifCJKkr-Regular.otf",
])
FONT_MONO = _pick_font([
    "/usr/share/fonts/pickle-hwp/NotoSansMonoCJKkr-Regular.ttf",
    "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc",
    "/usr/share/fonts/opentype/noto/NotoSansMonoCJK-Regular.otf",
])


def ensure(d: str) -> None:
    os.makedirs(d, exist_ok=True)


def copy(src: str, dst: str) -> None:
    ensure(os.path.dirname(dst))
    shutil.copy2(src, dst)


def make_og(path: str) -> None:
    from PIL import Image, ImageDraw, ImageFont

    W, H = 1200, 630
    paper = (242, 236, 223)
    paper2 = (251, 247, 238)
    ink = (22, 35, 58)
    red = (194, 55, 44)
    gold = (241, 196, 83)
    soft = (90, 105, 128)

    img = Image.new("RGB", (W, H), paper)
    d = ImageDraw.Draw(img)

    # 배경 격자
    for x in range(0, W, 30):
        d.line([(x, 0), (x, H)], fill=(233, 225, 208), width=1)
    for y in range(0, H, 30):
        d.line([(0, y), (W, y)], fill=(233, 225, 208), width=1)

    # 탑승권 카드
    d.rounded_rectangle([40, 40, W - 40, H - 40], radius=26, fill=paper2, outline=ink, width=4)
    d.line([(848, 40), (848, H - 40)], fill=ink, width=3)
    for y in range(58, H - 56, 22):
        d.line([(848, y), (848, y + 10)], fill=paper, width=6)

    try:
        f_title = ImageFont.truetype(FONT_SERIF, 72)
        f_sub = ImageFont.truetype(FONT_SERIF, 40)
        f_sans = ImageFont.truetype(FONT_SANS, 24)
        f_small = ImageFont.truetype(FONT_SANS, 20)
        f_tiny = ImageFont.truetype(FONT_SANS, 16)
        f_mono = ImageFont.truetype(FONT_MONO, 20)
        f_mono_s = ImageFont.truetype(FONT_MONO, 16)
        f_big = ImageFont.truetype(FONT_SERIF, 96)
        f_icn = ImageFont.truetype(FONT_SERIF, 84)
        f_stamp = ImageFont.truetype(FONT_SERIF, 22)
        f_stamp_s = ImageFont.truetype(FONT_MONO, 15)
    except Exception:
        f_title = f_sub = f_sans = f_small = f_tiny = f_mono = f_mono_s = f_big = f_icn = f_stamp = f_stamp_s = ImageFont.load_default()

    # ── 왼쪽 본문 ──
    d.text((88, 78), "GENRANK.COM 3개국 AI 추천 × 한국 입국 규정", font=f_mono_s, fill=soft)
    d.text((84, 104), "귀국 캐리어 판독기", font=f_title, fill=ink, stroke_width=1, stroke_fill=ink)
    d.text((88, 214), "AI가 추천한 귀국 선물,", font=f_sub, fill=ink)
    d.text((88, 266), "공항에서 뺏길까?", font=f_sub, fill=red, stroke_width=1, stroke_fill=red)

    # 훅 숫자 박스
    d.rounded_rectangle([84, 344, 804, 506], radius=18, fill=ink)
    d.text((106, 364), "49.3%", font=f_big, fill=gold, stroke_width=1, stroke_fill=gold)
    d.text((450, 366), "세관·검역 확인 대상 비율", font=f_mono_s, fill=(251, 247, 238))
    d.text((450, 404), "AI 추천 2,859개 중 1,409개", font=f_small, fill=(251, 247, 238))
    d.text((450, 438), "반입금지·성분 제한 21개", font=f_small, fill=(251, 247, 238))
    d.text((450, 472), "위탁 금지(기내 전용) 27개", font=f_small, fill=(251, 247, 238))

    d.text((88, 534), "출처: GenRank.com · API v2.13.1", font=f_mono_s, fill=soft)
    d.text((88, 558), "ko 2026-12-20 · ja/en 2026-11-29(동일 시점 아님) · 규정 2026-12-24", font=f_tiny, fill=soft)

    # ── 오른쪽 탑승권 스터브 ──
    sx = 878
    d.text((sx, 88), "BOARDING PASS", font=f_mono_s, fill=soft)
    d.text((sx, 238), "FROM", font=f_mono_s, fill=soft)
    d.text((sx, 260), "AI 추천 여행지", font=f_sans, fill=ink)
    d.text((sx, 330), "TO", font=f_mono_s, fill=soft)
    d.text((sx, 348), "ICN", font=f_icn, fill=ink, stroke_width=2, stroke_fill=ink)
    d.text((sx, 470), "세관 · 검역 · 기내 반입", font=f_small, fill=ink)

    # 바코드
    bx = sx
    for wbar in [3, 2, 5, 2, 4, 2, 3, 5, 2, 4, 3, 2, 5, 3, 2, 4, 2, 5, 3, 2, 4, 2, 3, 5, 2, 3, 4, 2, 5, 2, 3, 4]:
        d.rectangle([bx, 512, bx + wbar, 552], fill=ink)
        bx += wbar + 3
        if bx > 1110:
            break

    # 스탬프
    stamp_cx, stamp_cy, rr = 1078, 128, 56
    d.ellipse([stamp_cx - rr, stamp_cy - rr, stamp_cx + rr, stamp_cy + rr], outline=red, width=4)
    d.ellipse([stamp_cx - rr + 8, stamp_cy - rr + 8, stamp_cx + rr - 8, stamp_cy + rr - 8], outline=red, width=2)
    d.text((stamp_cx, stamp_cy - 14), "세관 확인", font=f_stamp, fill=red, anchor="mm")
    d.text((stamp_cx, stamp_cy + 20), "CHECKED", font=f_stamp_s, fill=red, anchor="mm")

    img.save(path, "PNG")


def _wrap_text(draw, text: str, font, max_width: int, max_lines: int) -> list[str]:
    """글자 단위로 줄바꿈(한국어·일본어 제목) — max_width 픽셀을 넘지 않는 줄 목록."""
    lines, cur = [], ""
    for ch in str(text):
        if ch == "\n":
            lines.append(cur); cur = ""; continue
        if draw.textlength(cur + ch, font=font) > max_width and cur:
            lines.append(cur); cur = ch
        else:
            cur += ch
    if cur:
        lines.append(cur)
    if len(lines) > max_lines:
        lines = lines[:max_lines]
        lines[-1] = lines[-1][:-1].rstrip() + "…"
    return lines


def make_page_og(out_path: str, title: str, desc: str) -> None:
    """페이지별 전용 공유 그림(1200×630) — 페이지의 title·description을 그대로 담는다."""
    from PIL import Image, ImageDraw, ImageFont

    W, H = 1200, 630
    paper = (242, 236, 223)
    paper2 = (251, 247, 238)
    ink = (22, 35, 58)
    red = (194, 55, 44)
    soft = (90, 105, 128)

    img = Image.new("RGB", (W, H), paper)
    d = ImageDraw.Draw(img)
    for x in range(0, W, 30):
        d.line([(x, 0), (x, H)], fill=(233, 225, 208), width=1)
    for y in range(0, H, 30):
        d.line([(0, y), (W, y)], fill=(233, 225, 208), width=1)
    d.rounded_rectangle([36, 36, W - 36, H - 36], radius=24, fill=paper2, outline=ink, width=4)
    d.line([(36, 108), (W - 36, 108)], fill=ink, width=2)

    try:
        f_head = ImageFont.truetype(FONT_MONO, 22)
        f_title = ImageFont.truetype(FONT_SERIF, 58)
        f_desc = ImageFont.truetype(FONT_SANS, 26)
        f_foot = ImageFont.truetype(FONT_MONO, 20)
        f_stamp = ImageFont.truetype(FONT_SERIF, 20)
    except Exception:
        f_head = f_title = f_desc = f_foot = f_stamp = ImageFont.load_default()

    d.text((76, 58), "GENRANK.COM 3국 AI 추천 × 한국 입국 규정 · 귀국 캐리어 판독기", font=f_head, fill=soft)

    # 오른쪽 아래 세관 스탬프(제목·본문과 겹치지 않는 빈자리)
    cx, cy, rr = W - 132, H - 96, 52
    d.ellipse([cx - rr, cy - rr, cx + rr, cy + rr], outline=red, width=4)
    d.ellipse([cx - rr + 7, cy - rr + 7, cx + rr - 7, cy + rr - 7], outline=red, width=2)
    d.text((cx, cy - 12), "세관 확인", font=f_stamp, fill=red, anchor="mm")
    d.text((cx, cy + 18), "CHECKED", font=f_foot, fill=red, anchor="mm")

    y = 148
    for line in _wrap_text(d, title, f_title, W - 180, 3):
        d.text((76, y), line, font=f_title, fill=ink, stroke_width=1, stroke_fill=ink)
        y += 74
    y += 12
    d.line([(76, y), (W - 76, y)], fill=(220, 210, 190), width=2)
    y += 20
    for line in _wrap_text(d, desc, f_desc, W - 170, 3):
        d.text((76, y), line, font=f_desc, fill=(43, 59, 85))
        y += 38

    d.text((76, H - 78), "genrank-carrier-check.pages.dev · 출처: GenRank.com", font=f_foot, fill=soft)
    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    img.save(out_path, "PNG")


def generate_page_ogs(dist_dir: str, paths: list[str]) -> list[str]:
    """생성된 정적 페이지들의 title·description 으로 페이지별 og 이미지를 만든다(/og/<slug>.png)."""
    made = []
    for path in paths:
        page = os.path.join(dist_dir, path.strip("/"), "index.html")
        if not os.path.exists(page):
            continue
        src = open(page, encoding="utf-8").read()
        tm = re.search(r"<title>(.*?)</title>", src, re.S)
        dm = re.search(r'<meta name="description" content="([^"]*)"', src)
        title = html.unescape(tm.group(1)).split(" | ")[0] if tm else path
        desc = html.unescape(dm.group(1)) if dm else ""
        slug = path.strip("/").replace("/", "-")
        out = os.path.join(dist_dir, "og", f"{slug}.png")
        make_page_og(out, title, desc)
        made.append(f"/og/{slug}.png")
    return made


def main() -> int:
    if os.path.exists(DIST):
        shutil.rmtree(DIST)
    ensure(os.path.join(DIST, "data"))

    copy(os.path.join(SRC, "index.html"), os.path.join(DIST, "index.html"))
    copy(os.path.join(SRC, "styles.css"), os.path.join(DIST, "styles.css"))
    copy(os.path.join(SRC, "app.js"), os.path.join(DIST, "app.js"))
    copy(os.path.join(SRC, "data", "rules.json"), os.path.join(DIST, "data", "rules.json"))
    copy(os.path.join(SRC, "data", "simulation.json"), os.path.join(DIST, "data", "simulation.json"))
    # genrank_snapshot.json 은 배포본에 복사하지 않는다(GenRank.com 약관 §3 보호).

    # 주제별 정적 가이드 랜딩 페이지 6종 (검색 노출: 고유 title·description·canonical·og·JSON-LD + 정적 표·FAQ)
    with open(os.path.join(SRC, "data", "simulation.json"), encoding="utf-8") as f:
        sim_data = json.load(f)
    with open(os.path.join(SRC, "data", "rules.json"), encoding="utf-8") as f:
        rules_data = json.load(f)
    landing_paths = build_landing.build_pages(sim_data, rules_data, DIST)
    print("landing pages:", ", ".join(landing_paths))
    item_paths = build_landing.build_item_pages(sim_data, rules_data, DIST)
    print("item pages:", ", ".join(item_paths))
    # 페이지별 전용 og:image (/og/<slug>.png) — 페이지 title·description 을 그대로 담아 생성
    try:
        page_ogs = generate_page_ogs(DIST, landing_paths + item_paths)
        print("page og images:", len(page_ogs))
    except Exception as e:  # pragma: no cover
        print("page og skipped:", e)

    # sitemap lastmod 는 한국 시간(KST) 기준 날짜 — UTC 빌드는 자정 전후로 하루 어긋난다.
    now = datetime.now(timezone(timedelta(hours=9))).strftime("%Y-%m-%d")
    with open(os.path.join(DIST, "robots.txt"), "w", encoding="utf-8") as f:
        f.write(
            "User-agent: *\n"
            "Allow: /\n"
            "\n"
            f"Sitemap: {SITE}/sitemap.xml\n"
        )
    with open(os.path.join(DIST, "sitemap.xml"), "w", encoding="utf-8") as f:
        urls = [
            f'  <url><loc>{SITE}/</loc><lastmod>{now}</lastmod><changefreq>weekly</changefreq><priority>1.0</priority></url>\n',
            f'  <url><loc>{SITE}/#destinations</loc><lastmod>{now}</lastmod><priority>0.8</priority></url>\n',
            f'  <url><loc>{SITE}/#gifts</loc><lastmod>{now}</lastmod><priority>0.8</priority></url>\n',
            f'  <url><loc>{SITE}/#verdict</loc><lastmod>{now}</lastmod><priority>0.8</priority></url>\n',
            f'  <url><loc>{SITE}/#simulation</loc><lastmod>{now}</lastmod><priority>0.8</priority></url>\n',
        ]
        landing_priority = {
            "/ja/otc/": "0.9", "/ja/gifts/": "0.9", "/en/snacks/": "0.9",
            "/ko/powerbank/": "0.9", "/ko/liquor/": "0.9", "/compare/": "0.9",
        }
        for path in landing_paths:
            urls.append(
                f'  <url><loc>{SITE}{path}</loc><lastmod>{now}</lastmod><changefreq>weekly</changefreq>'
                f'<priority>{landing_priority.get(path, "0.9")}</priority></url>\n'
            )
        for path in item_paths:
            urls.append(
                f'  <url><loc>{SITE}{path}</loc><lastmod>{now}</lastmod><changefreq>weekly</changefreq>'
                f'<priority>0.8</priority></url>\n'
            )
        f.write(
            '<?xml version="1.0" encoding="UTF-8"?>\n'
            '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
            + "".join(urls) +
            "</urlset>\n"
        )
    manifest = {
        "name": "귀국 캐리어 판독기",
        "short_name": "캐리어 판독기",
        "description": "GenRank.com 3개국 AI 추천 여행지·귀국 선물을 한국 입국 세관·검역·기내 반입 기준으로 판정",
        "start_url": "/",
        "display": "standalone",
        "background_color": "#f2ecdf",
        "theme_color": "#16233a",
        "lang": "ko",
    }
    with open(os.path.join(DIST, "site.webmanifest"), "w", encoding="utf-8") as f:
        json.dump(manifest, f, ensure_ascii=False, indent=2)

    # 404.html 이 있어야 Cloudflare Pages 가 없는 경로에 index.html(200) 대신 404 를 돌려준다.
    # (예: /data/genrank_snapshot.json 같은 제외 파일 — 약관 §3 보호 확인용)
    with open(os.path.join(DIST, "404.html"), "w", encoding="utf-8") as f:
        f.write(NOT_FOUND_HTML.replace("__SITE__", SITE))

    try:
        make_og(os.path.join(DIST, "og.png"))
        print("og.png generated")
    except Exception as e:  # pragma: no cover
        print("og.png skipped:", e)

    print("dist built:", DIST)
    for root, _, files in os.walk(DIST):
        for fn in sorted(files):
            p = os.path.join(root, fn)
            print(f"  {os.path.relpath(p, DIST):<34} {os.path.getsize(p):>10,} bytes")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
