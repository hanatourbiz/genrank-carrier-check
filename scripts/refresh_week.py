#!/usr/bin/env python3
"""측정 주차 갱신 동기화 — 새 주 GenRank.com API 응답을 반영한 뒤 화면·문서의 주차 표기를 맞춘다.

`.github/workflows/refresh-genrank.yml` (매주 월요일 03:00 UTC = 12:00 KST) 이
  1) scripts/fetch_genrank.py  → data/genrank_snapshot.json (API v2 재수집)
  2) scripts/simulate.py       → src/data/simulation.json (판정 재계산, dataWindow 갱신)
  3) scripts/refresh_week.py   → 이 스크립트 (측정 주차 문자열 동기화)
  4) scripts/build_dist.py     → dist/ 재빌드 (랜딩·품목 페이지·sitemap lastmod 포함)
순서로 실행한다.

- 새 주차: src/data/simulation.json 의 dataWindow.{ko,ja,en}.week_start
- 이전 주차: .github/genrank_week_state.json (tracked)
- 치환 대상: src/index.html · src/app.js · scripts/build_landing.py · README.md 의 날짜 문자열만
- 주차가 그대로면 아무 파일도 바꾸지 않는다(exit 0).
"""
from __future__ import annotations

import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SIM = os.path.join(ROOT, "src", "data", "simulation.json")
STATE = os.path.join(ROOT, ".github", "genrank_week_state.json")
TARGETS = [
    "src/index.html",
    "src/app.js",
    "scripts/build_landing.py",
    "README.md",
]
LANGS = ("ko", "ja", "en")


def main() -> int:
    if not os.path.exists(SIM):
        print("src/data/simulation.json 이 없습니다 — 먼저 scripts/simulate.py 를 실행하세요.", file=sys.stderr)
        return 2
    sim = json.load(open(SIM, encoding="utf-8"))
    dw = sim.get("dataWindow") or {}
    new = {}
    for L in LANGS:
        w = (dw.get(L) or {}).get("week_start")
        if not w:
            print(f"dataWindow.{L}.week_start 가 없습니다 — 시뮬레이션 결과를 확인하세요.", file=sys.stderr)
            return 2
        new[L] = str(w)

    old = None
    if os.path.exists(STATE):
        try:
            old = json.load(open(STATE, encoding="utf-8"))
        except Exception:  # noqa: BLE001
            old = None
    if not old:
        old = dict(new)

    if all(old.get(L) == new[L] for L in LANGS):
        print(f"week unchanged: ko {new['ko']} / ja {new['ja']} / en {new['en']}")
        return 0

    if new["ja"] != new["en"]:
        print(f"note: ja({new['ja']})와 en({new['en']}) 주차가 달라 일본·북미 합산 표기는 ja 날짜로 맞춥니다.")

    changed_files = []
    for rel in TARGETS:
        p = os.path.join(ROOT, rel)
        if not os.path.exists(p):
            continue
        s = open(p, encoding="utf-8").read()
        before = s
        for L in LANGS:
            o, n = str(old.get(L) or ""), new[L]
            if o and o != n:
                s = s.replace(o, n)
        if s != before:
            with open(p, "w", encoding="utf-8") as f:
                f.write(s)
            changed_files.append(rel)

    os.makedirs(os.path.dirname(STATE), exist_ok=True)
    with open(STATE, "w", encoding="utf-8") as f:
        json.dump(new, f, ensure_ascii=False, indent=2)
        f.write("\n")

    print("week updated:",
          f"ko {old.get('ko')}→{new['ko']}",
          f"ja {old.get('ja')}→{new['ja']}",
          f"en {old.get('en')}→{new['en']}",
          "| files:", ", ".join(changed_files) or "(none)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
