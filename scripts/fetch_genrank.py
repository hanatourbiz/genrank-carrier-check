#!/usr/bin/env python3
"""GenRank.com API v2 재현용 수집 스크립트.

사용법:
    export GENRANK_API_KEY="..."   # 볼트에 GENRANK_API_KEY 로 저장된 키를 셸 환경변수로만 사용
    python3 scripts/fetch_genrank.py            # 없는 응답만 새로 조회
    python3 scripts/fetch_genrank.py --force    # 모두 다시 조회
    python3 scripts/fetch_genrank.py --reuse-categories   # categories_*.json 이 이미 있으면 재사용

- 키는 환경변수에서만 읽고 어디에도 출력·저장하지 않는다. 이 파일에도 키를 적지 않는다.
- 응답은 data/raw/{language}/{key}.json 과 data/categories_{language}.json 에 캐싱한다.
- 수집 결과 요약은 data/genrank_snapshot.json 에 저장한다.
- API 한도: 이 대회 키 기준 분당 30회. 요청 간 2.2초 간격으로 맞춘다.
"""
from __future__ import annotations

import argparse
import json
import os
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timezone

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, "data")
RAW = os.path.join(DATA, "raw")
TARGETS = os.path.join(ROOT, "scripts", "targets.json")
API = "https://www.genrank.com/api/v2"
SOURCE = "GenRank.com"
MIN_INTERVAL_S = 2.2

_last_call = 0.0


def _pace() -> None:
    global _last_call
    wait = MIN_INTERVAL_S - (time.time() - _last_call)
    if wait > 0:
        time.sleep(wait)
    _last_call = time.time()


def api_get(path: str, params: dict, key: str, tries: int = 5) -> dict:
    """GET JSON with pacing and Retry-After handling. Never logs the key."""
    url = API + path
    if params:
        url += "?" + urllib.parse.urlencode(params)
    for attempt in range(tries):
        _pace()
        req = urllib.request.Request(url, headers={
            "Authorization": "Bearer " + key,
            "Accept": "application/json",
            "User-Agent": "genrank-carrier-check/1.0 (reproducible fetch; python-urllib)",
        })
        try:
            with urllib.request.urlopen(req, timeout=60) as res:
                body = res.read()
                return json.loads(body.decode("utf-8"))
        except urllib.error.HTTPError as e:
            if e.code == 429 or e.code == 503:
                retry = e.headers.get("Retry-After")
                try:
                    wait = int(retry) if retry else 20
                except ValueError:
                    wait = 20
                wait = max(1, min(wait, 120))
                print(f"  {e.code} {path} {params.get('language','')}: wait {wait}s", flush=True)
                time.sleep(wait + 0.5)
                continue
            if e.code == 404:
                return {"__error__": 404, "path": path, "params": params}
            detail = e.read().decode("utf-8", "replace")[:300]
            raise RuntimeError(f"HTTP {e.code} on {path}: {detail}") from None
        except urllib.error.URLError as e:
            print(f"  network retry {attempt+1}: {e}", flush=True)
            time.sleep(5)
    raise RuntimeError(f"failed after {tries} tries: {path} {params}")


def read_json(path: str):
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def write_json(path: str, obj) -> None:
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(obj, f, ensure_ascii=False, separators=(",", ":"))
    os.replace(tmp, path)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--force", action="store_true")
    ap.add_argument("--reuse-categories", action="store_true")
    ap.add_argument("--limit", type=int, default=None)
    args = ap.parse_args()

    key = os.environ.get("GENRANK_API_KEY", "").strip()
    if not key:
        print("GENRANK_API_KEY 환경변수가 없습니다. 볼트에서 셸로 주입한 뒤 실행하세요.", file=sys.stderr)
        return 2

    targets = read_json(TARGETS)
    langs = targets["languages"]
    limit = args.limit or targets.get("limit", 20)
    os.makedirs(RAW, exist_ok=True)

    # 1) 카테고리 트리 (ko/ja/en) — 후보 선정과 이름·질문 수 기록용
    cats = {}
    for lang in langs:
        p = os.path.join(DATA, f"categories_{lang}.json")
        if os.path.exists(p) and not args.force and args.reuse_categories:
            cats[lang] = read_json(p)
            print(f"categories[{lang}] cached: {cats[lang].get('total')}")
            continue
        if os.path.exists(p) and not args.force:
            cats[lang] = read_json(p)
            print(f"categories[{lang}] exists: {cats[lang].get('total')} (use --force to refresh)")
            continue
        print(f"GET /categories?language={lang}", flush=True)
        cats[lang] = api_get("/categories", {"language": lang}, key)
        write_json(p, cats[lang])
        print(f"  total={cats[lang].get('total')}")

    by_lang = {L: {c["key"]: c for c in cats[L].get("categories", [])} for L in langs}

    # 2) 후보 카테고리별 rankings 조회
    rankings = {L: {} for L in langs}
    index_meta = {}
    calls = 0
    for group, keys in targets["groups"].items():
        for k in keys:
            for lang in langs:
                c = by_lang[lang].get(k)
                if not c or not c.get("brands") or not c.get("questions"):
                    continue  # 해당 언어 인덱스에 측정 문항이 없는 카테고리
                p = os.path.join(RAW, lang, f"{k}.json")
                if os.path.exists(p) and not args.force:
                    d = read_json(p)
                    if "__error__" in d:
                        continue
                    rankings[lang][k] = d
                    continue
                print(f"GET /categories/{k}/rankings?language={lang}&limit={limit}", flush=True)
                d = api_get(f"/categories/{k}/rankings", {"language": lang, "limit": limit}, key)
                calls += 1
                if "__error__" in d:
                    write_json(p, d)
                    continue
                d["_fetched_at"] = datetime.now(timezone.utc).isoformat(timespec="seconds")
                d["_request"] = f"/categories/{k}/rankings?language={lang}&limit={limit}"
                write_json(p, d)
                rankings[lang][k] = d
                index_meta.setdefault(lang, {"week_start": d.get("week_start"), "methodology_version": d.get("methodology_version")})

    # 3) 스냅샷 요약
    cat_summary = []
    for k in sorted({k for ks in targets["groups"].values() for k in ks}):
        c = by_lang["ko"].get(k) or by_lang["en"].get(k) or by_lang["ja"].get(k)
        if not c:
            continue
        cat_summary.append({
            "key": k,
            "name_ko": c.get("name_ko"),
            "name_en": c.get("name_en"),
            "name_ja": c.get("name_ja"),
            "parent_key": c.get("parent_key"),
            "questions": {L: by_lang[L].get(k, {}).get("questions") for L in langs},
            "brands": {L: by_lang[L].get(k, {}).get("brands") for L in langs},
            "leaders": {L: [
                {"id": l.get("id"), "slug": l.get("slug"), "name": l.get("name"), "score": l.get("score")}
                for l in (by_lang[L].get(k, {}).get("leaders") or [])
            ] for L in langs},
        })

    snap_rankings = {L: {} for L in langs}
    for L in langs:
        for k, d in rankings[L].items():
            snap_rankings[L][k] = {
                "week_start": d.get("week_start"),
                "previous_week": d.get("previous_week"),
                "methodology_version": d.get("methodology_version"),
                "total": d.get("total"),
                "fetched_at": d.get("_fetched_at"),
                "items": [
                    {"id": r.get("id"), "slug": r.get("slug"), "name": r.get("name"),
                     "rank": r.get("rank"), "score": r.get("score"), "previous_rank": r.get("previous_rank")}
                    for r in d.get("rankings", [])
                ],
            }

    snapshot = {
        "generated_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "source": SOURCE,
        "api": API,
        "api_version": "2.13.1",
        "languages": {L: {"week_start": (index_meta.get(L) or {}).get("week_start"),
                          "methodology_version": (index_meta.get(L) or {}).get("methodology_version"),
                          "categories_queried": len(rankings[L])} for L in langs},
        "categories": cat_summary,
        "rankings": snap_rankings,
    }
    write_json(os.path.join(DATA, "genrank_snapshot.json"), snapshot)
    total_items = sum(len(v["items"]) for L in langs for v in snap_rankings[L].values())
    print(f"done: api_calls={calls} categories={len(cat_summary)} "
          f"rankings={sum(len(snap_rankings[L]) for L in langs)} items={total_items}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
