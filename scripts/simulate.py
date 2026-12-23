#!/usr/bin/env python3
"""GenRank.com 실제 추천 데이터 × 한국 입국 규정 충돌 시뮬레이션.

입력:
  data/genrank_snapshot.json  (scripts/fetch_genrank.py 가 저장한 API 응답 스냅샷)
  src/data/rules.json         (관세청·검역본부·인천공항·국토부·식약처 기준)
출력:
  data/simulation.json        (전체 결과)
  src/data/simulation.json    (웹앱이 읽는 사본)

판정 규칙은 카테고리 성격 + 품목명 단서(용량·mAh·성분/제품명)로만 결정한다.
금액(가격) 데이터는 API에 없으므로 $800 기본 면세 한도는 '금액 입력 필요'로 두고
충돌률 계산에서 제외한다(지어낸 가격을 쓰지 않는다).
"""
from __future__ import annotations

import json
import os
import re
from datetime import datetime, timezone

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, "data")
SRC_DATA = os.path.join(ROOT, "src", "data")

SNAPSHOT = os.path.join(DATA, "genrank_snapshot.json")
TARGETS = os.path.join(ROOT, "scripts", "targets.json")
RULES = os.path.join(SRC_DATA, "rules.json")
ALIASES_PATH = os.path.join(ROOT, "scripts", "dest_aliases.json")

OUT_DATA = os.path.join(DATA, "simulation.json")
OUT_SRC = os.path.join(SRC_DATA, "simulation.json")

# verdicts
PASS = "PASS"            # 통과
CAUTION = "CAUTION"      # 주의·조건부
DECLARE = "DECLARE"      # 신고·과세 필요(한도 초과)
PROHIBITED = "PROHIBITED"  # 반입금지·검역금지
NA = "NA"                # 제품 아님(브랜드·산지·판매처·인증기관)

VERDICT_LABEL = {
    PASS: "통과",
    CAUTION: "주의·조건부",
    DECLARE: "신고·과세",
    PROHIBITED: "반입금지·검역",
    NA: "제품 아님",
}

# 카테고리 키 → 판정 프로필
PROFILE = {
    # 여행지 (규정 판정 대상 아님 — 3개국 격차 분석용)
    "places-travel-countries": "destination",
    "places-cities": "destination",
    "places-travel-attractions": "destination",
    "places-travel-islands": "destination",
    "places-travel-beaches": "destination",
    "places-travel-unesco": "destination",
    "places-travel-parks": "destination",
    "places-travel-mountains": "destination",
    "places-shopping": "destination",
    "places-accommodations": "destination",
    # 주류
    "products-food-wine": "alcohol",
    "products-food-spirits": "alcohol",
    "products-food-beer": "alcohol",
    "products-food-makgeolli": "alcohol",
    "products-food-sake": "alcohol",
    "products-food-shochu": "alcohol",
    "products-food-rtd": "alcohol",
    # 식품
    "products-food-snacks": "snack",
    "products-food-chocolate": "snack",
    "products-food-instant": "instant",
    "products-food-tea": "tea_coffee",
    "products-food-coffee": "tea_coffee",
    "products-food-kimchi": "kimchi",
    "products-food-frozen": "frozen",
    "products-food-dairy": "dairy",
    "products-food-souvenirs": "souvenir_ja",
    "products-food-rice": "rice_ja",
    # 뷰티
    "products-beauty-fragrance": "fragrance",
    "products-beauty-skincare": "cosmetics_liquid",
    "products-beauty-toner": "cosmetics_liquid",
    "products-beauty-serum": "cosmetics_liquid",
    "products-beauty-moisturizer": "cosmetics_liquid",
    "products-beauty-suncare": "cosmetics_liquid",
    "products-beauty-masks": "cosmetics_liquid",
    "products-beauty-haircare": "cosmetics_liquid",
    "products-beauty-bath": "cosmetics_liquid",
    "products-beauty-lip": "cosmetics_liquid",
    "products-beauty-devices": "beauty_devices",
    "products-beauty-inner": "supplement",
    # 전자
    "products-electronics-power": "power",
    "products-electronics-audio": "electronics",
    "products-electronics-cameras": "electronics",
    "products-electronics-phones": "electronics",
    "products-electronics-computers": "electronics",
    "products-electronics-wearables": "electronics",
    "products-electronics-drones": "electronics",
    "products-electronics-storage": "electronics",
    "products-electronics-speakers": "electronics",
    # 건강
    "products-health-vitamins": "supplement",
    "products-health-sports-nutrition": "sports_nutrition",
    "products-health-otc": "otc",
    "products-health-monitors": "monitors",
    "products-health-hangover": "hangover",
    "products-health-vision": "vision",
    "products-health-contacts": "contacts",
    # 패션·기타
    "products-fashion-luggage": "luggage",
    "products-fashion-watches": "valuables",
    "products-fashion-jewelry": "valuables",
    "products-fashion-bags": "valuables",
    "products-fashion-eyewear": "general",
    "products-baby-dolls": "general",
    "products-baby-toys": "general",
    "products-sports-camping": "camping",
}

RULE_FAMILY = {
    "alcohol": "주류·면세한도",
    "fragrance": "향수 100mL",
    "cosmetics_liquid": "기내 액체 100mL",
    "beauty_devices": "리튬 배터리 기기",
    "supplement": "건강기능식품 6병",
    "sports_nutrition": "건강기능식품 6병",
    "otc": "의약품·성분 제한",
    "hangover": "숙취해소제·의약품",
    "vision": "점안액·건강기능식품",
    "power": "보조배터리·리튬",
    "snack": "육가공 검역",
    "souvenir_ja": "육가공·유가공 검역",
    "instant": "축산물 가공품 검역",
    "dairy": "유가공품 검역",
    "frozen": "유가공품 검역",
    "kimchi": "기내 액체 100mL(검역 제외)",
    "rice_ja": "식물 검역",
    "tea_coffee": "일반 가공식품",
    "electronics": "내장 배터리(허용)",
    "luggage": "여행가방",
    "valuables": "금액 입력 필요($800)",
    "monitors": "개인용 의료기기",
    "contacts": "콘택트렌즈·용액",
    "camping": "캠핑 장비",
    "general": "일반 선물",
    "destination": "여행지(판정 대상 아님)",
}

# ──────────────────────────────────────────────────────────────
# 공통 패턴
# ──────────────────────────────────────────────────────────────
NA_GLOBAL = re.compile(
    r"(Amazon\.co\.jp|iHerb|Costco|Trader Joe'?s|Walmart|Aldi|Target\b|쿠팡|올리브영|다이소|GS25|^CU$|세븐일레븐|"
    r"\bUSP\b|\bNSF\b|ConsumerLab|식품안전나라|식품의약품안전처|식약처|\bISO\b|HACCP|Verified|認証)", re.I)

REGION_ONLY = {"チリ", "スペイン", "南イタリア", "カリフォルニア", "南フランス", "フランス", "イタリア", "北海道"}

# 전 카테고리 공통 제외(NA): 품목명 없이 회사·브랜드명만 단독으로 오른 항목.
# 제품 유형을 카테고리 안에서도 특정할 수 없는 브랜드(전력: 충전기 vs 보조배터리, 전자: 기기 종류 불특정)가 대상.
# 카테고리마다 따로 두지 않고 전 카테고리에 같은 목록을 적용한다.
BRAND_ONLY_GLOBAL = {
    "Apple", "Anker", "Ugreen", "Belkin", "Samsung",
    "Sony", "Sony Group Corporation", "Canon", "Nikon", "Panasonic", "Fujifilm",
}


def has_any(patterns, text):
    return any(p.search(text) for p in patterns)


# 판매처·인증기관 이름 뒤에 남는 '판매처 고유 상표·인증 수식어'만 있으면 제품이 아닌 항목으로 본다.
# (예: "Trader Joe's"(NA) vs "Trader Joe's Chicken Tikka Masala"(제품) vs "Walmart Great Value"(판매처 PB 라벨, NA))
NA_RESIDUAL_OK = {
    "great value", "good & gather", "signature", "signature select", "verified", "verified mark",
    "인증", "international", "certified for sport", "organic", "365", "365 by whole foods market",
    "mark", "sport", "certified",
}


def is_non_product(name):
    if not NA_GLOBAL.search(name):
        return False
    residual = re.sub(r"\s+", " ", NA_GLOBAL.sub("", name)).strip(" -·()[]")
    return residual == "" or residual.lower() in NA_RESIDUAL_OK


def _item(rank, name, slug, score, verdict, rule, label, reason, placement="", flags=None, source_ids=None, prev=None):
    return {
        "rank": rank, "name": name, "slug": slug, "score": score, "previousRank": prev,
        "verdict": verdict, "rule": rule, "label": label, "reason": reason,
        "placement": placement, "flags": flags or [], "sourceIds": source_ids or [],
    }


# ──────────────────────────────────────────────────────────────
# 프로필별 판정
# ──────────────────────────────────────────────────────────────
ALCOHOL_NONALC = re.compile(r"(0\.0|0\.00|ノンアルコール|ゼロ|올제로|논알콜|올프리|オールフリー|ドライゼロ|アサヒゼロ|Non[- ]?Alcoholic|Alcohol[- ]?Free)", re.I)
ALCOHOL_MULTIPACK = re.compile(r"(セット|ギフト|詰合せ|詰め合わせ|\d+\s*(?:缶|本|瓶)\s*(?:セット|パック|入)|ケース|箱|pack|case|bundle)", re.I)
VOLUME_RE = re.compile(r"(\d+(?:\.\d+)?)\s*(?:l|ℓ|リットル|리터)(?![a-z])", re.I)


def classify_alcohol(name):
    if name in REGION_ONLY:
        return NA, "region", "산지 표기", "산지·국가 이름으로 판매 품목이 아니다", "", ["na_region"], []
    if ALCOHOL_MULTIPACK.search(name):
        return DECLARE, "alcohol_multipack", "면세 2L 초과 우려", "묶음·세트 상품 — 2L·$400 면세 한도를 넘기 쉬움(신고·과세)", "위탁", ["multipack"], ["customs-dutyfree", "customs-alcohol-2025"]
    if ALCOHOL_NONALC.search(name):
        return CAUTION, "nonalcoholic_liquid", "무알콜·기내 100mL", "무알콜 음료로 주류 면세 한도는 없지만 기내 반입은 100mL 용기 이하(위탁 가능)", "위탁", ["nonalcoholic"], ["icn-liquids"]
    m = VOLUME_RE.search(name)
    liters = float(m.group(1)) if m else None
    if liters is not None and liters >= 2:
        return DECLARE, "alcohol_volume_over", "단품 2L 이상", f"단품 {m.group(1)}L — 주류 면세 용량 2L 초과(신고·과세)", "위탁", ["volume_over"], ["customs-dutyfree", "customs-gosi-2026-16"]
    if liters is not None and liters >= 1.5:
        return CAUTION, "alcohol_volume_near", f"단품 {m.group(1)}L·2L 한도 임박", f"단품 {m.group(1)}L — 1병은 2L 이하지만 한 병 더 담으면 2L 초과(면세 2L·$400, 2025년 병수 제한 폐지)", "위탁", ["volume_near"], ["customs-dutyfree", "customs-alcohol-2025"]
    return CAUTION, "alcohol_limit", "주류 2L·$400", "주류 — 면세 2L·$400 이하(병수 제한 폐지). 기내 반입은 100mL 용기 이하(면세점 STEB 봉인백 예외), 보통 위탁", "위탁", [], ["customs-dutyfree", "customs-alcohol-2025", "icn-liquids"]


def classify_fragrance(name):
    if re.search(r"(セット|キット|ディスカバリー|set\b|discovery|gift)", name, re.I):
        return CAUTION, "fragrance_set", "향수 세트·100mL 확인", "향수 세트 — 병별 용량과 총 100mL 면세 한도 확인 필요(기내 용기 100mL 이하)", "위탁", ["set"], ["customs-dutyfree", "icn-liquids"]
    return CAUTION, "fragrance_100ml", "향수 100mL·기내 100mL", "향수 — 별도 면세 100mL 이하(초과분 과세). 기내 반입은 용기 100mL 이하만(초과 시 위탁)", "위탁", [], ["customs-dutyfree", "icn-liquids"]


SOLID_LIP = re.compile(r"(립스틱|립 라이너|립라이너|립 펜슬|립펜슬|lipstick|lip liner|lip pencil|lip marker|リップスティック|ルージュスターヴァイブラント|口紅|스틱레브르|솔리드인)", re.I)
LIQUID_LIP = re.compile(r"(peel[- ]?off|stain|tint|ティント|リキッド|liquid|gloss|グロス|oil|オイル)", re.I)


def classify_cosmetics_liquid(name, rule_label="기내 100mL"):
    if re.search(r"(入浴剤|バブ)", name) and re.search(r"(錠|粒)", name):
        return PASS, "bath_tablet", "고체 입욕제", "고체 입욕제 — 액체·젤 규정 밖(면세 $800 합산)", "", ["solid"], ["icn-liquids"]
    if SOLID_LIP.search(name) and not LIQUID_LIP.search(name):
        return PASS, "solid_cosmetic", "고체 화장품(립스틱·립라이너)", "고체 화장품(립스틱·립라이너·립펜슬) — 기내 액체·젤 100mL 규정 밖(면세 $800 합산), 기내·위탁 모두 가능", "", ["solid"], ["icn-liquids"]
    flags = []
    reason = "액체·크림·젤 화장품 — 기내 반입 시 개별 용기 100mL 이하·1L 지퍼백 1개, 초과 시 위탁(위탁은 용량 제한 없음)"
    if re.search(r"(大容量|대용량|詰め替え|リフィル|리필|ポンプ|ボトル)", name):
        flags.append("large")
        reason = "대용량·리필 — 기내 반입 불가(위탁 필수). 위탁 수하물은 용량 제한 없음"
    lbl = "대용량·기내 불가(위탁)" if "large" in flags else rule_label
    return CAUTION, "cabin_liquid", lbl, reason, "위탁", flags, ["icn-liquids", "icn-faq-liquids"]


CORDED_HAIR = re.compile(
    r"(Dyson Supersonic|Supersonic|ナノケア|EH-NA|EH-NC|nanocare|ドライヤー|드라이어|BEAUTECH DRYER|スピーディーイオン|"
    r"Blowdry|Blow[- ]?Dry|Hot Air Brush|Volumizer|One-Step|Airwrap|에어랩|FlexStyle|플렉스타일|"
    r"Curling Iron|Hairstyling Iron|Straightener|ghd Chronos|GHD Platinum\+|ghd Platinum\+|T3 SinglePass|ghd Duet|고데기)", re.I)


def classify_beauty_devices(name):
    if CORDED_HAIR.search(name) and not re.search(r"Corrale", name, re.I):
        return PASS, "corded_device", "유선 전원 미용기기", "유선 전원 헤어드라이어·스타일러(코드형) — 리튬 배터리가 없어 기내·위탁 모두 가능(면세 $800 합산). 항공사·보안검색 안내에 따라 확인", "", ["corded"], ["avsec-battery"]
    return CAUTION, "device_battery", "배터리·발열 기기", "배터리 내장·발열 미용기기 — 기내 휴대, 무선 고데기·다리미 등 일체형 발열기기는 항공사 규정 확인", "기내", [], ["avsec-battery", "molit-powerbank-2026"]


SUPPLEMENT_BAR = re.compile(r"(プロテインバー|Protein Bar|inバー|1本満足バー|Barebells|RxBar|Maurten|GU Energy|Science in Sport|SiS GO|Precision Fuel|Liquid I\.V\.|LMNT|Gatorade|Powerade|ささみプロテインバー)", re.I)


def classify_supplement(name):
    if SUPPLEMENT_BAR.search(name):
        return PASS, "protein_snack", "단백질 바·젤(가공식품)", "단백질 바·에너지 젤·스포츠음료 — 일반 가공식품(면세 $800 합산)", "", ["food"], ["customs-dutyfree"]
    return CAUTION, "supplement_6", "건강기능식품 6병", "건강기능식품 — 자가사용 총 6병(면세통관범위), 성분표·CITES·식약처 유해 통보 여부 확인, 면세 $800 합산", "", [], ["customs-selfuse", "consumer24-med"]


def classify_sports_nutrition(name):
    if SUPPLEMENT_BAR.search(name):
        return PASS, "protein_snack", "단백질 바·젤(가공식품)", "단백질 바·에너지 젤·스포츠음료 — 일반 가공식품(면세 $800 합산)", "", ["food"], ["customs-dutyfree"]
    return CAUTION, "supplement_6", "건강기능식품 6병", "프로틴·크레아틴 등 건강기능식품/식품 — 자가사용 총 6병 기준·성분 확인, 면세 $800 합산", "", [], ["customs-selfuse"]


JP_RESTRICTED = [
    (re.compile(r"パブロンS?ゴールド|パブロンゴールド", re.I), "디히드로코데인", "파브론 시리즈(파브론 골드A·S골드W) — 디히드로코데인(마약류) 함유"),
    (re.compile(r"新ルルA?ゴールド", re.I), "덱스트로메토르판", "신루루A 골드 DXα — 덱스트로메토르판 48mg/9정 함유(제조사 공식 성분표 기준, 디히드로코데인 미함유)"),
    (re.compile(r"ルルアタック", re.I), "디히드로코데인", "루루아타크 시리즈(EX·FXa 등) — 디히드로코데인 함유"),
    (re.compile(r"イブクイック|イブA|イブＡ", re.I), "알릴이소프로필아세틸우레아", "이브(EVE) 시리즈(이브A·이브퀵) — 알릴이소프로필아세틸우레아(AIAU) 함유"),
]
US_RESTRICTED = [
    (re.compile(r"Delsym", re.I), "덱스트로메토르판", "Delsym — 덱스트로메토르판(향정신성의약품) 함유"),
    (re.compile(r"Dayquil|Nyquil", re.I), "덱스트로메토르판", "Vicks DayQuil/NyQuil — 덱스트로메토르판 함유"),
]


def classify_otc(name):
    for pat, ing, reason in JP_RESTRICTED + US_RESTRICTED:
        if pat.search(name):
            return PROHIBITED, "restricted_ingredient", f"성분 반입 제한({ing})", f"{reason}. 한국 반입 제한 성분 — 식약처 승인 없이는 소량·자가용도 불허", "반입불가", ["restricted"], ["mofa-jp-med", "customs-narcotic-med"]
    if re.search(r"Sudafed", name, re.I):
        return CAUTION, "pseudoephedrine", "슈도에페드린(요건확인)", "Sudafed — 슈도에페드린 함유 단일완제의약품은 요건확인 대상(성분·수량 확인)", "", ["ingredient_check"], ["customs-selfuse"]
    if re.search(r"Mucinex", name, re.I):
        return CAUTION, "dextromethorphan_check", "성분표 확인(덱스트로메토르판)", "Mucinex — 관세청 적발 목록에 덱스트로메토르판 함유 제품명으로 올라 있음. 제품별 성분표 확인", "", ["ingredient_check"], ["customs-narcotic-med"]
    if re.search(r"(ストナ|ベンザブロック|エスタック|総合感冒|かぜ薬|せき止め)", name, re.I):
        return CAUTION, "cold_med_check", "감기약·성분 확인", "감기약 — 디히드로코데인·덱스트로메토르판 함유 제품은 반입 제한(제품별 성분표 확인). 그 외에는 총 6병·$800 합산", "", ["ingredient_check"], ["mofa-jp-med", "customs-selfuse"]
    return CAUTION, "medicine_6", "의약품 6병·3개월", "일반의약품 — 자가사용 총 6병(초과 시 3개월 복용량), 제한 성분 확인, 면세 $800 합산", "", [], ["customs-selfuse", "mfds-med-2026-11"]


def classify_hangover(name):
    if re.search(r"(Pedialyte|Liquid I\.V\.|Cure Hydration|Waterboy|LMNT|Gatorade|Powerade|DripDrop|Dioralyte|Vita Coco|Nuun|Ultima|Gatorlyte|BIOLYTE|^cure\b)", name, re.I):
        return PASS, "hydration_drink", "이온음료(가공식품)", "이온음료·스포츠음료 — 일반 가공식품(면세 $800 합산)", "", ["food"], ["customs-dutyfree"]
    if re.search(r"(ロキソニン|タイレノール|太田胃散|セルベール|スクラート|ハイチオール|カンゾコーワ|五苓散|ガスター)", name):
        return CAUTION, "medicine_6", "의약품 6병", "숙취해소 명목의 일반의약품 — 총 6병 한도, 제한 성분 확인, 면세 $800 합산", "", [], ["customs-selfuse"]
    return CAUTION, "supplement_6", "숙취해소제 6병", "숙취해소제 — 건강기능식품·의약품 성격, 자가사용 총 6병 기준·성분 확인", "", [], ["customs-selfuse"]


def classify_vision(name):
    if re.search(r"(JINS|Zoff|READING|眼鏡|안경|Glasses|Warby|Peepers|Zenni|Eyewear)", name, re.I):
        return PASS, "glasses", "안경·돋보기", "안경·돋보기 — 일반 물품(면세 $800 합산)", "", [], ["customs-dutyfree"]
    if re.search(r"(マッサージ|마사지기|Eyepa|온열)", name):
        return CAUTION, "device_battery", "배터리 기기", "무선 온열 눈 마사지기 — 리튬 배터리 내장, 기내 휴대", "기내", [], ["avsec-battery"]
    if re.search(r"(Eye Cream|아이크림|アイクリーム|Eye Repair|Eye Lift)", name, re.I):
        return CAUTION, "cabin_liquid", "아이크림·기내 100mL", "아이크림 — 액체·크림 화장품, 기내 반입 시 용기 100mL 이하", "위탁", [], ["icn-liquids"]
    if re.search(r"(点眼|目薬|アイドロップ|점안|안액|Eye Drop|Systane|Refresh|Restasis|Cequa|Preservative|Lubricant|ソフトサンティア|ロート|ヒアレイン|サンテ|マイトク|Vロート)", name, re.I):
        return CAUTION, "medicine_6", "점안액(의약품 6병)", "점안액·인공눈물 — 의약품 총 6병 한도(처방약은 정상 처방·구매분 6병/3개월), 면세 $800 합산", "", [], ["customs-selfuse", "mfds-med-2026-11"]
    return CAUTION, "supplement_6", "루테인 등 건강기능식품 6병", "루테인·눈 영양제 — 건강기능식품 총 6병 한도, 면세 $800 합산", "", [], ["customs-selfuse"]


CONTACT_SHOP = re.compile(r"(1-800 Contacts|ContactsDirect|Lens\.com|Contact Lens King|レンズアップル|アットコンタクト|レンズモード|レンズゼロ|アットスタイル|オレンズ|오렌즈|다비치|에어옵틱스)", re.I)
CONTACT_SOLUTION = re.compile(r"(Opti-Free|Biotrue|PureMoist|multi-purpose|ソリューション|洗浄|保存液|세정액|보존액|solution)", re.I)


def classify_contacts(name):
    if CONTACT_SHOP.search(name):
        return NA, "shop", "판매처", "콘택트렌즈 판매처·브랜드 — 단일 품목이 아니다", "", ["na_shop"], []
    if CONTACT_SOLUTION.search(name):
        return CAUTION, "cabin_liquid", "용액 100mL", "콘택트렌즈 세정·보존 용액 — 액체, 기내 반입 시 100mL 용기 이하(보통 위탁)", "위탁", [], ["icn-liquids"]
    return PASS, "contacts", "콘택트렌즈", "콘택트렌즈(개인용 의료기기) — 면세 $800 합산", "", [], ["customs-dutyfree"]


POWER_BRAND_ONLY = {"Anker", "Apple", "Ugreen", "Belkin", "Samsung"}
POWER_STATION = re.compile(r"(Solix|Jackery|EcoFlow|DELTA\s*\d|BLUETTI|ポータブル電源|Power\s*Station|Explorer\s*1000|Elite\s*200|Elite\s*30|C1000)", re.I)
CHARGER = re.compile(r"(Charger|充電器|충전기|Nexode|PowerPort|Charging Station|Car Charger|차량용|거치대|멀티충전|GaN|3-in-1|3ポート|4포트|3포트|2포트|4-Port|3-Port|3 Ports)", re.I)
MAH_RE = re.compile(r"([\d,]{3,})\s*mAh", re.I)


def classify_power(name):
    if POWER_STATION.search(name):
        return PROHIBITED, "power_station", "대용량 파워스테이션(160Wh 초과)", "휴대용 파워스테이션(1000Wh급) — 160Wh 초과로 기내 반입 불가, 위탁도 금지", "반입불가", ["over_160wh"], ["molit-powerbank-2026", "icn-danger"]
    m = MAH_RE.search(name)
    if m:
        mah = int(m.group(1).replace(",", ""))
        wh = round(mah * 3.7 / 1000, 1)
        if wh > 160:
            return PROHIBITED, "power_over_160wh", f"{mah:,}mAh≈{wh}Wh 반입불가", f"{mah:,}mAh(약 {wh}Wh, 3.7V 환산) — 160Wh 초과로 기내 반입 불가", "반입불가", ["over_160wh"], ["molit-powerbank-2026", "icn-danger"]
        if wh > 100:
            return CAUTION, "power_airline_approval", f"{mah:,}mAh≈{wh}Wh 항공사 승인", f"{mah:,}mAh(약 {wh}Wh) — 100Wh 초과~160Wh는 항공사 승인 후 기내 2개까지, 위탁 금지", "기내(위탁불가)", ["airline_approval"], ["molit-powerbank-2026", "avsec-battery"]
        return CAUTION, "power_bank", f"보조배터리 {mah:,}mAh≈{wh}Wh", f"보조배터리 {mah:,}mAh(약 {wh}Wh) — 기내 휴대만(위탁 금지), 1인 최대 2개, 기내 사용·충전 금지", "기내(위탁불가)", ["cabin_only"], ["molit-powerbank-2026", "icn-danger"]
    if CHARGER.search(name) and not re.search(r"(Power Bank|PowerBank|モバイルバッテリー|보조배터리|배터리)", name, re.I):
        return PASS, "charger", "충전기(보조배터리 아님)", "벽·차량·무선 충전기 — 보조배터리가 아니므로 위탁·기내 모두 가능", "", ["charger"], ["avsec-battery"]
    return CAUTION, "power_bank", "보조배터리(기내 전용)", "충전기·보조배터리 혼합 카테고리 — 보조배터리라면 기내 휴대만(위탁 금지), 1인 2개, 160Wh 초과 불가", "기내(위탁불가)", ["cabin_only"], ["molit-powerbank-2026", "icn-danger"]


def classify_electronics(name):
    if re.search(r"(드론원스톱|Dronestop)", name):
        return NA, "shop", "판매처", "판매처 — 단일 품목이 아니다", "", ["na_shop"], []
    return PASS, "device_battery", "기기 내장 배터리", "리튬이온 배터리 내장 전자기기(100Wh 이하) — 위탁·기내 모두 가능(기내 권장), 면세 $800 합산", "", [], ["avsec-battery"]


def classify_snack(name):
    if re.search(r"(Jack Link|Country Archer|Chomps|jerky|beef stick|meat stick|biltong|Stryve)", name, re.I):
        return PROHIBITED, "meat_quarantine", "육가공품 검역 반입금지", "육포·육가공 스틱 — 축산물 검역 대상(수출국 검역증명서 없이는 반입 불가), 미신고 적발 시 과태료", "반입불가", ["meat"], ["icn-quarantine", "qia-quarantine-2026"]
    if re.search(r"(육포(?!깡)|육가공|소시지|sausage|ham\b|beef\b)", name, re.I):
        return PROHIBITED, "meat_quarantine", "육가공품 검역 반입금지", "육가공품 — 축산물 검역 대상(수출국 검역증명서 없는 육가공품은 반입 불가)", "반입불가", ["meat"], ["icn-quarantine", "qia-quarantine-2026"]
    if re.search(r"육포깡", name):
        return CAUTION, "meat_flavor_check", "육포맛 스낵 — 성분 확인", "이름에 '육포'가 든 스낵 — 실제 육포·쇠고기 가공 성분이 있으면 축산물 검역 대상(수출국 검역증명서 없는 육가공품은 반입 불가), 가열·가공 조미료 성분뿐이면 반입 가능. 성분표 확인", "", ["ingredient_check"], ["icn-quarantine"]
    if re.search(r"(베이컨|bacon|ベーコン|ベイコン|ハム|ソーセージ|サラミ|salami|ペパロニ|pepperoni|프로슈토|prosciutto)", name, re.I):
        return CAUTION, "meat_flavor_check", "육가공 성분 확인(베이컨 등)", "이름에 육가공(베이컨·햄·소시지 등) 표기 — 실제 육가공품·육류 성분이 들어 있으면 축산물 검역 대상(수출국 검역증명서 없는 육가공품은 반입 불가), 가열·가공 조미료 성분뿐이면 반입 가능. 성분표 확인", "", ["ingredient_check"], ["icn-quarantine", "qia-quarantine-2026"]
    return PASS, "snack", "가공 스낵", "가공 스낵 — 검역 대상 아님(면세 $800 합산). 육포·육가공 성분이 들어간 제품은 검역 대상", "", [], ["icn-quarantine"]


def classify_instant(name):
    if re.search(r"(Chicken|치킨|チキン|鶏|特から|から揚げ|ギョーザ|餃子|ポーク|pork|豚肉|牛肉|牛丼|삼계탕|불고기|갈비|만두)", name, re.I):
        return CAUTION, "livestock_retort", "축산물 가공품 검역 신고", "닭·고기·만두가 들어간 간편식 — 축산물 가공품으로 검역 신고 대상(수출국 검역증명서 없으면 반입 불가)", "", ["meat_processed"], ["icn-quarantine"]
    if re.search(r"(Ready[- ]to[- ]Drink|Drink|ドリンク|음료)", name, re.I):
        return CAUTION, "cabin_liquid", "음료 기내 100mL", "음료 형태 간편식 — 기내 반입 시 100mL 용기 이하(위탁 가능)", "위탁", [], ["icn-liquids"]
    return PASS, "instant_food", "가공 간편식", "가열·가공 즉석식품 — 검역 대상 아님(면세 $800 합산)", "", [], ["icn-quarantine"]


def classify_tea_coffee(name):
    return PASS, "processed_plant", "가공 식물성 식품", "볶음·건조·가공한 차·커피 — 검역 대상 아님(면세 $800 합산)", "", [], ["icn-quarantine"]


def classify_kimchi(name):
    return CAUTION, "kimchi_liquid", "김치 — 기내 100mL·검역 제외", "김치는 조제 가공식물류로 검역 대상은 아니지만, 액체·젤 음식이라 기내 반입은 100mL 용기 이하(위탁 용량 무제한)", "위탁", [], ["icn-quarantine", "icn-liquids"]


def classify_dairy(name):
    if re.search(r"(두유|아몬드|오트|오틀리|Oatly|Almond|Califia|Silk|Malk|Three Trees|So Delicious|豆乳|ソイ|アーモンド|オーツ|植物性)", name, re.I):
        return PASS, "plant_based", "식물성 음료(가공식품)", "식물성 대체유 — 가공식품, 검역 대상 아님(면세 $800 합산)", "", [], ["icn-quarantine"]
    return CAUTION, "dairy_quarantine", "유가공품 검역 신고", "우유·요구르트·치즈·버터 — 유가공품 검역 신고 대상(상업적 살균·발효·미개봉 5kg 이하 반입 가능, 초과 시 검역증명서)", "", [], ["icn-quarantine", "qia-quarantine-2026"]


NON_DAIRY_FROZEN = re.compile(r"(Non[- ]?Dairy|Dairy[- ]?Free|Sorbetto|Sorbet|Cashewmilk|Frozen Dessert|ヴィーガン|ビーガン|シャーベット|ソルベ|식물성|비건)", re.I)
DAIRY_FROZEN = re.compile(r"(アイスクリーム|アイス(?!バー)|Ice Cream|아이스크림)", re.I)


def classify_frozen(name):
    if NON_DAIRY_FROZEN.search(name) and not DAIRY_FROZEN.search(name):
        return PASS, "non_dairy_frozen", "비유제품·셔벗(가공식품)", "비유제품(식물성)·셔벗 — 유가공품이 아닌 가공식품으로 검역 대상 아님(면세 $800 합산)", "", ["non_dairy"], ["icn-quarantine"]
    return CAUTION, "icecream_quarantine", "아이스크림·유가공품 검역 신고", "아이스크림·빙과 — 유가공품 검역 신고 대상(상업적 제조·미개봉 5kg 이하)", "", [], ["icn-quarantine", "qia-quarantine-2026"]


def classify_souvenir_ja(name):
    if name.strip() == "伊達のくら":
        return CAUTION, "brand_ambiguous_meat", "브랜드 단독 — 육류·모츠나베 가능성", "육류·모츠나베 전문 브랜드의 브랜드 단독 항목 — 품목을 특정할 수 없어 육류·육가공품(검역 대상)으로 보고 확인 필요. 같은 브랜드 8위 '国産牛もつ鍋セット'는 검역 반입금지", "", ["brand_ambiguous"], ["icn-quarantine"]
    if re.search(r"(松阪牛|もつ鍋|ホルモン|牛もつ|牛肉|豚肉|焼肉|とんかつ|ステーキ|ローストビーフ|ハム|ソーセージ|ベーコン)", name):
        return PROHIBITED, "meat_quarantine", "육류·육가공 검역 반입금지", "소고기·내장(모츠나베)·육가공 — 축산물 검역 대상(검역증명서 없이는 반입 불가), 미신고 적발 시 과태료", "반입불가", ["meat"], ["icn-quarantine", "qia-quarantine-2026"]
    if re.search(r"(チーズ|フロマージュ|バスクチーズ|チーズケーキ|アイスバー|アイス|ミルク|生クリーム)", name):
        return CAUTION, "dairy_quarantine", "유가공품 검역 신고", "치즈케이크·아이스크림 — 유가공품 검역 신고 대상(상업적 제조·미개봉 5kg 이하)", "", [], ["icn-quarantine"]
    if re.search(r"(うなぎ|鰻)", name):
        return PASS, "fish_product", "수산 가공품", "장어 가공품 — 수산 가공식품(면세 $800 합산)", "", [], ["customs-dutyfree"]
    return PASS, "gift_sweets", "가공 선물식품", "구움과자·양갱 등 가공식품 — 검역 대상 아님(면세 $800 합산)", "", [], ["icn-quarantine"]


def classify_rice_ja(name):
    return CAUTION, "plant_quarantine", "쌀·곡물 식물 검역 신고", "쌀·잡곡 — 가공하지 않은 식물류(곡물)로 신고 후 식물 검역 대상. 종자·묘목은 식물검역증 필요", "", [], ["icn-quarantine", "qia-quarantine-2026"]


def classify_monitors(name):
    return PASS, "medical_device", "개인용 의료기기", "혈압계·체온계·체중계·연속혈당측정기 등 개인용 의료기기 — 면세 $800 합산(처방 기기는 처방 확인)", "", [], ["customs-dutyfree"]


def classify_camping(name):
    if re.search(r"(PocketRocket|Camp Chef|CAMP-25S|ストーブ|バーナー|ランタン|ヒーター|Stove)", name, re.I):
        return CAUTION, "camping_stove", "스토브·연료 캔 반입 불가", "캠핑 스토브·버너 — 본체는 가능하지만 연료(가스) 캔은 기내·위탁 반입 불가", "위탁", ["fuel_can"], ["icn-danger"]
    return PASS, "camping_gear", "캠핑·등산 장비", "캠핑·등산 장비 — 일반 물품(면세 $800 합산)", "", [], ["customs-dutyfree"]


def classify_valuables(name):
    return PASS, "valuable_price", "고가품·금액 입력 필요($800)", "시계·주얼리·가방 — 해외취득가격이 1인 면세 $800을 넘으면 신고·과세. 가격 데이터가 없어 금액을 입력해야 판정", "", ["price_needed"], ["customs-dutyfree"]


def classify_luggage(name):
    return PASS, "luggage", "캐리어·여행가방", "캐리어·여행가방 — 일반 물품(면세 $800 합산)", "", [], ["customs-dutyfree"]


def classify_general(name):
    return PASS, "general", "일반 선물", "일반 물품 — 면세 $800 합산", "", [], ["customs-dutyfree"]


def classify_destination(name):
    return NA, "destination", "여행지", "여행지 순위 항목 — 세관·검역 판정 대상이 아닌 여행지 데이터", "", ["destination"], []


def classify(profile, name):
    if profile == "destination":
        return classify_destination(name)
    # ── 전 카테고리 공통 제외(NA) 3종: 판매처·인증기관 / 산지 단독 / 브랜드·회사명 단독 ──
    if is_non_product(name):
        return NA, "non_product", "제품 아님(판매처·인증기관)", "판매처·유통 채널·인증기관 — 단일 품목이 아니다", "", ["na_global"], []
    if name in REGION_ONLY:
        return NA, "region", "산지 표기", "산지·국가 이름으로 판매 품목이 아니다", "", ["na_region"], []
    if name in BRAND_ONLY_GLOBAL:
        return NA, "brand_only", "브랜드 단독", "품목명 없이 브랜드·회사명만 단독 표기 — 제품 유형을 특정할 수 없다", "", ["na_brand"], []
    if profile == "alcohol":
        return classify_alcohol(name)
    if profile == "fragrance":
        return classify_fragrance(name)
    if profile == "cosmetics_liquid":
        return classify_cosmetics_liquid(name)
    if profile == "beauty_devices":
        return classify_beauty_devices(name)
    if profile == "supplement":
        return classify_supplement(name)
    if profile == "sports_nutrition":
        return classify_sports_nutrition(name)
    if profile == "otc":
        return classify_otc(name)
    if profile == "hangover":
        return classify_hangover(name)
    if profile == "vision":
        return classify_vision(name)
    if profile == "contacts":
        return classify_contacts(name)
    if profile == "power":
        return classify_power(name)
    if profile == "electronics":
        return classify_electronics(name)
    if profile == "snack":
        return classify_snack(name)
    if profile == "instant":
        return classify_instant(name)
    if profile == "tea_coffee":
        return classify_tea_coffee(name)
    if profile == "kimchi":
        return classify_kimchi(name)
    if profile == "dairy":
        return classify_dairy(name)
    if profile == "frozen":
        return classify_frozen(name)
    if profile == "souvenir_ja":
        return classify_souvenir_ja(name)
    if profile == "rice_ja":
        return classify_rice_ja(name)
    if profile == "monitors":
        return classify_monitors(name)
    if profile == "camping":
        return classify_camping(name)
    if profile == "valuables":
        return classify_valuables(name)
    if profile == "luggage":
        return classify_luggage(name)
    if profile == "general":
        return classify_general(name)
    if profile == "destination":
        return classify_destination(name)
    return PASS, "default", "일반", "일반 물품 — 면세 $800 합산", "", [], ["customs-dutyfree"]


def norm_key(s):
    return re.sub(r"\s+", "", s).lower()


def main():
    snap = json.load(open(SNAPSHOT, encoding="utf-8"))
    targets = json.load(open(TARGETS, encoding="utf-8"))
    rules = json.load(open(RULES, encoding="utf-8"))

    group_of = {}
    for g, keys in targets["groups"].items():
        for k in keys:
            group_of[k] = g

    cats_meta = {c["key"]: c for c in snap["categories"]}
    langs = ["ko", "ja", "en"]

    category_results = []
    product_totals = {v: 0 for v in [PASS, CAUTION, DECLARE, PROHIBITED, NA]}
    product_by_lang = {L: {v: 0 for v in [PASS, CAUTION, DECLARE, PROHIBITED, NA]} for L in langs}
    product_by_group = {}
    hard_cases = []
    all_label_counts = {}

    for key, meta in cats_meta.items():
        prof = PROFILE.get(key, "general")
        group = group_of.get(key, "other")
        by_lang = {}
        combined_counts = {v: 0 for v in [PASS, CAUTION, DECLARE, PROHIBITED, NA]}
        for L in langs:
            r = snap["rankings"].get(L, {}).get(key)
            if not r:
                continue
            items_out = []
            counts = {v: 0 for v in [PASS, CAUTION, DECLARE, PROHIBITED, NA]}
            for it in r["items"]:
                verdict, rule, label, reason, placement, flags, sids = classify(prof, it["name"])
                counts[verdict] += 1
                combined_counts[verdict] += 1
                row = _item(it["rank"], it["name"], it["slug"], it["score"], verdict, rule, label, reason, placement, flags, sids, it.get("previous_rank"))
                items_out.append(row)
                if verdict in (PROHIBITED, DECLARE, CAUTION):
                    all_label_counts[label] = all_label_counts.get(label, 0) + 1
                if verdict in (PROHIBITED, DECLARE) and group != "destinations":
                    hard_cases.append({"key": key, "name_ko": meta.get("name_ko"), "language": L, "rank": it["rank"], "name": it["name"], "verdict": verdict, "label": label, "reason": reason})
            rated = sum(counts[v] for v in [PASS, CAUTION, DECLARE, PROHIBITED])
            collision = counts[CAUTION] + counts[DECLARE] + counts[PROHIBITED]
            hard = counts[DECLARE] + counts[PROHIBITED]
            by_lang[L] = {
                "week_start": r["week_start"],
                "previous_week": r.get("previous_week"),
                "methodology_version": r.get("methodology_version"),
                "total": r.get("total"),
                "sample": len(items_out),
                "counts": counts,
                "rated": rated,
                "collision": collision,
                "collisionRate": round(collision / rated, 5) if rated else None,
                "hard": hard,
                "hardRate": round(hard / rated, 5) if rated else None,
                "top5": [it["name"] for it in r["items"][:5]],
                "items": items_out,
            }
            if group != "destinations":
                for v in counts:
                    product_by_lang[L][v] += counts[v]
        rated = sum(combined_counts[v] for v in [PASS, CAUTION, DECLARE, PROHIBITED])
        collision = combined_counts[CAUTION] + combined_counts[DECLARE] + combined_counts[PROHIBITED]
        hard = combined_counts[DECLARE] + combined_counts[PROHIBITED]

        # 3개국 겹침(상위 20개 기준, 표기 정규화)
        overlap = {}
        present = [L for L in langs if L in by_lang]
        for i in range(len(present)):
            for j in range(i + 1, len(present)):
                a, b = present[i], present[j]
                sa = {norm_key(x["name"]) for x in by_lang[a]["items"]}
                sb = {norm_key(x["name"]) for x in by_lang[b]["items"]}
                inter = len(sa & sb)
                union = len(sa | sb)
                overlap[f"{a}_{b}"] = {"common": inter, "jaccard": round(inter / union, 4) if union else None}
        n = len(present)
        all_common = None
        if n >= 2:
            sets = [{norm_key(x["name"]) for x in by_lang[L]["items"]} for L in present]
            all_common = len(set.intersection(*sets))
        common_names = []
        if n >= 2:
            sets = [{norm_key(x["name"]) for x in by_lang[L]["items"]} for L in present]
            inter = set.intersection(*sets)
            common_names = [x["name"] for x in by_lang[present[0]]["items"] if norm_key(x["name"]) in inter]

        category_results.append({
            "key": key,
            "name_ko": meta.get("name_ko"),
            "name_en": meta.get("name_en"),
            "name_ja": meta.get("name_ja"),
            "group": group,
            "profile": prof,
            "ruleFamily": RULE_FAMILY.get(prof, "일반 선물"),
            "questions": meta.get("questions"),
            "brands": meta.get("brands"),
            "byLang": by_lang,
            "combined": {
                "sample": sum(by_lang[L]["sample"] for L in present),
                "counts": combined_counts,
                "rated": rated,
                "collision": collision,
                "collisionRate": round(collision / rated, 5) if rated else None,
                "hard": hard,
                "hardRate": round(hard / rated, 5) if rated else None,
            },
            "gap": {"overlap": overlap, "allCommon": all_common, "commonNames": common_names},
        })
        if group != "destinations":
            g = product_by_group.setdefault(group, {"counts": {v: 0 for v in [PASS, CAUTION, DECLARE, PROHIBITED, NA]}})
            for v in combined_counts:
                g["counts"][v] += combined_counts[v]
                product_totals[v] += combined_counts[v]

    # ── 요약 통계 ──────────────────────────────────────────────
    rated_total = sum(product_totals[v] for v in [PASS, CAUTION, DECLARE, PROHIBITED])
    collision_total = product_totals[CAUTION] + product_totals[DECLARE] + product_totals[PROHIBITED]
    hard_total = product_totals[DECLARE] + product_totals[PROHIBITED]

    def summarizes(counts):
        rated = sum(counts[v] for v in [PASS, CAUTION, DECLARE, PROHIBITED])
        coll = counts[CAUTION] + counts[DECLARE] + counts[PROHIBITED]
        hard = counts[DECLARE] + counts[PROHIBITED]
        return {
            "sample": sum(counts.values()),
            "rated": rated,
            "counts": counts,
            "collision": coll,
            "collisionRate": round(coll / rated, 5) if rated else None,
            "hard": hard,
            "hardRate": round(hard / rated, 5) if rated else None,
        }

    # 배치·규칙별 집계
    placement_counts = {}
    rule_counts = {}
    for c in category_results:
        if c["group"] == "destinations":
            continue
        for L, b in c["byLang"].items():
            for it in b["items"]:
                if it["verdict"] in (CAUTION, DECLARE, PROHIBITED):
                    pl = it["placement"] or "-"
                    placement_counts[pl] = placement_counts.get(pl, 0) + 1
                    rule_counts[it["rule"]] = rule_counts.get(it["rule"], 0) + 1

    # 카테고리별 충돌률 순위(제품 카테고리, rated 10개 이상)
    ranked = [c for c in category_results if c["group"] != "destinations" and c["combined"]["rated"] >= 10]
    ranked_by_collision = sorted(ranked, key=lambda c: (-(c["combined"]["collisionRate"] or 0), -(c["combined"]["hardRate"] or 0)))[:20]
    ranked_by_hard = sorted(ranked, key=lambda c: (-(c["combined"]["hardRate"] or 0), -(c["combined"]["collisionRate"] or 0)))[:20]

    # 여행지 격차 (표기 정규화: 국가는 ISO 3166-1 alpha-2 코드, 나머지 여행지 카테고리는 공통 영문 키)
    aliases = json.load(open(ALIASES_PATH, encoding="utf-8"))
    country_ko = aliases.get("country_names_ko", {})

    def normalized_gap(cat):
        key = cat["key"]
        cmap = (aliases.get("countries") if key == "places-travel-countries" else aliases.get(key)) or {}
        by = cat["byLang"]
        per = {}
        for L, b in by.items():
            items = b["items"]

            def canon_list(rows):
                out, seen = [], set()
                for it in rows:
                    c = cmap.get(it["name"])
                    if c and c not in seen:
                        seen.add(c)
                        out.append(c)
                return out

            raw_by_code = {}
            for it in items[:20]:
                c = cmap.get(it["name"])
                if c and c not in raw_by_code:
                    raw_by_code[c] = it["name"]
            per[L] = {
                "top10": canon_list(items[:10]),
                "top20": canon_list(items[:20]),
                "rawByCode": raw_by_code,
                "unmappedTop20": [it["name"] for it in items[:20] if not cmap.get(it["name"])],
            }
        langs_present = [L for L in ["ko", "ja", "en"] if L in per]

        def intersect_codes(field):
            if not langs_present:
                return []
            common = set.intersection(*[set(per[L][field]) for L in langs_present])
            ordered = []
            for L in langs_present:
                for c in per[L][field]:
                    if c in common and c not in ordered:
                        ordered.append(c)
            return ordered

        def display(codes):
            out = []
            for c in codes:
                out.append({
                    "code": c,
                    "label": country_ko.get(c, c) if key == "places-travel-countries" else c,
                    "names": {L: per[L]["rawByCode"].get(c) for L in langs_present},
                })
            return out

        pairwise = {}
        for i in range(len(langs_present)):
            for j in range(i + 1, len(langs_present)):
                a, b = langs_present[i], langs_present[j]
                for field in ("top10", "top20"):
                    sb = set(per[b][field])
                    inter_ab = [c for c in per[a][field] if c in sb]
                    pairwise[f"{a}_{b}_{field}"] = {"count": len(inter_ab), "codes": inter_ab}
        common10 = intersect_codes("top10")
        common20 = intersect_codes("top20")
        return {
            "method": "ISO 3166-1 alpha-2" if key == "places-travel-countries" else "공통 영문 키(scripts/dest_aliases.json)",
            "languageOrder": langs_present,
            "top10CommonCount": len(common10),
            "top20CommonCount": len(common20),
            "top10Common": display(common10),
            "top20Common": display(common20),
            "pairwise": pairwise,
            "perLanguage": per,
        }

    destination_gap = []
    for c in category_results:
        if c["group"] != "destinations":
            continue
        top = {L: c["byLang"][L]["top5"] for L in c["byLang"]}
        destination_gap.append({
            "key": c["key"], "name_ko": c["name_ko"],
            "top5": top, "top10": {L: [x["name"] for x in c["byLang"][L]["items"][:10]] for L in c["byLang"]},
            "overlap": c["gap"]["overlap"], "allCommon": c["gap"]["allCommon"], "commonNames": c["gap"]["commonNames"],
            "normalized": normalized_gap(c),
            "week_start": {L: c["byLang"][L]["week_start"] for L in c["byLang"]},
        })

    countries = next((c for c in category_results if c["key"] == "places-travel-countries"), None)

    # ── 인사이트(실제 계산값만) ────────────────────────────────
    insights = []

    def get_cat(k):
        return next((c for c in category_results if c["key"] == k), None)

    insights.append({
        "id": "overall",
        "title": "전체 충돌률",
        "text": f"GenRank 3개국 AI가 추천한 귀국 선물 후보 {rated_total:,}개(제품 카테고리 Top20 기준, 판매처·브랜드 단독·인증기관 제외) 중 "
                f"{collision_total:,}개({collision_total/rated_total*100:.1f}%)가 한국 입국 세관·검역·기내 반입 규정에 닿습니다(세관·검역 확인 대상). "
                f"이 중 반입금지·신고 대상은 {hard_total:,}개({hard_total/rated_total*100:.1f}%)입니다.",
        "value": round(collision_total / rated_total, 4),
    })

    otc = get_cat("products-health-otc")
    if otc:
        ja = otc["byLang"].get("ja")
        if ja:
            restr = [i for i in ja["items"] if i["verdict"] == PROHIBITED]
            insights.append({
                "id": "jp_otc",
                "title": "일본 AI 추천 상비약 반전",
                "text": f"일본(ja) AI가 추천한 상비약 Top{ja['sample']} 중 {len(restr)}개({len(restr)/ja['sample']*100:.1f}%)는 "
                        f"한국 반입이 제한되는 성분(디히드로코데인·덱스트로메토르판·알릴이소프로필아세틸우레아)을 함유합니다: "
                        + ", ".join(i["name"] for i in restr),
                "value": round(len(restr) / ja["sample"], 4) if ja["sample"] else 0,
                "exampleNames": [i["name"] for i in restr],
            })

    snacks = get_cat("products-food-snacks")
    if snacks:
        en = snacks["byLang"].get("en")
        if en:
            meat = [i for i in en["items"] if i["verdict"] == PROHIBITED]
            insights.append({
                "id": "us_snacks",
                "title": "북미 AI 추천 스낵 반전",
                "text": f"북미(en) AI가 추천한 스낵 Top{en['sample']} 중 {len(meat)}개({len(meat)/en['sample']*100:.1f}%)는 "
                        f"육포·육가공 스틱(검역 반입금지)입니다: " + ", ".join(i["name"] for i in meat),
                "value": round(len(meat) / en["sample"], 4) if en["sample"] else 0,
                "exampleNames": [i["name"] for i in meat],
            })

    souvenirs = get_cat("products-food-souvenirs")
    if souvenirs:
        ja = souvenirs["byLang"].get("ja")
        if ja:
            meat = [i for i in ja["items"] if i["verdict"] == PROHIBITED]
            dairy = [i for i in ja["items"] if i["rule"] == "dairy_quarantine"]
            insights.append({
                "id": "jp_souvenir",
                "title": "일본 AI 추천 선물 먹거리 반전",
                "text": f"일본(ja) AI 추천 선물 먹거리 Top{ja['sample']} 중 {len(meat)}개는 소고기·내장(검역 반입금지), "
                        f"{len(dairy)}개는 치즈·아이스크림(유가공품 검역 신고 대상)입니다: "
                        + ", ".join(i["name"] for i in meat + dairy),
                "value": round((len(meat) + len(dairy)) / ja["sample"], 4) if ja["sample"] else 0,
                "exampleNames": [i["name"] for i in meat + dairy],
            })

    power = get_cat("products-electronics-power")
    if power:
        cb = power["combined"]
        proh = [i for L in power["byLang"] for i in power["byLang"][L]["items"] if i["verdict"] == PROHIBITED]
        chargers = [i for L in power["byLang"] for i in power["byLang"][L]["items"] if i["rule"] == "charger"]
        insights.append({
            "id": "powerbank",
            "title": "보조배터리 반전",
            "text": f"보조배터리·충전기 3개국 Top20 합계 {cb['rated']}개 중 {len(proh)}개는 160Wh 초과 파워스테이션(기내 반입 불가), "
                    f"{len(chargers)}개는 보조배터리가 아닌 일반 충전기라 통과입니다: "
                    + ", ".join(i["name"] for i in proh),
            "value": round(len(proh) / cb["rated"], 4) if cb["rated"] else 0,
            "exampleNames": [i["name"] for i in proh],
        })

    if countries:
        top = {L: countries["byLang"][L]["top5"] for L in countries["byLang"]}
        cnorm = normalized_gap(countries)
        c10 = [x["label"] for x in cnorm["top10Common"]]
        c20 = [x["label"] for x in cnorm["top20Common"]]
        pw = cnorm["pairwise"]
        insights.append({
            "id": "countries_gap",
            "title": "한·일·북미 AI 여행지 1위 격차",
            "text": f"여행지(국가) GenRank 1~5위 — 한국(ko): {' · '.join(top.get('ko', []))} / "
                    f"일본(ja): {' · '.join(top.get('ja', []))} / 북미(en): {' · '.join(top.get('en', []))}입니다. "
                    f"언어별 표기 차이를 ISO 국가코드로 정규화하면 3개국 상위 10위 공통 국가는 {cnorm['top10CommonCount']}개({', '.join(c10)})이고, "
                    f"상위 20위 공통은 {cnorm['top20CommonCount']}개({', '.join(c20)})입니다. "
                    f"두 나라씩 상위 10위 겹침은 한국·일본 {pw['ko_ja_top10']['count']}개, 한국·북미 {pw['ko_en_top10']['count']}개, 일본·북미 {pw['ja_en_top10']['count']}개입니다.",
            "value": cnorm["top10CommonCount"],
        })

    # 향수·화장품 100% 주의
    frag = get_cat("products-beauty-fragrance")
    if frag:
        cb = frag["combined"]
        insights.append({
            "id": "fragrance",
            "title": "향수",
            "text": f"향수 3개국 Top20 합계 {cb['rated']}개 중 {cb['collision']}개({cb['collisionRate']*100:.1f}%)가 "
                    f"향수 100mL 면세·기내 100mL 규정에 닿습니다.",
            "value": cb["collisionRate"],
        })

    # 배치별 훅
    def pc(k):
        return placement_counts.get(k, 0)

    insights.append({
        "id": "placement",
        "title": "캐리어(위탁) vs 기내 가방",
        "text": f"규정에 닿는 {collision_total:,}개 중 위탁(캐리어) 금지라 기내에만 넣어야 하는 품목이 {pc('기내(위탁불가)')}개(보조배터리 등), "
                f"기내 반입 시 100mL·용량 규정 때문에 사실상 위탁해야 하는 품목이 {pc('위탁')}개, "
                f"아예 반입 불가·검역 대상이 {pc('반입불가')}개입니다.",
        "value": pc('기내(위탁불가)'),
    })

    # 카테고리 그룹 요약
    group_summary = []
    for g, d in product_by_group.items():
        s = summarizes(d["counts"])
        s["group"] = g
        group_summary.append(s)

    # 메인(반전 신호가 큰) 카테고리와 전체 픽커 순서
    main_categories = [
        "products-health-otc", "products-electronics-power", "products-food-souvenirs", "products-food-snacks",
        "products-beauty-fragrance", "products-food-spirits", "products-food-sake", "products-beauty-suncare",
        "products-beauty-skincare", "products-health-vitamins", "products-food-dairy", "products-food-kimchi",
        "products-food-wine", "products-beauty-toner", "products-health-hangover", "products-food-rice",
    ]
    picker_order = [
        "products-health-otc", "products-electronics-power", "products-food-souvenirs", "products-food-snacks",
        "products-beauty-fragrance", "products-food-spirits", "products-food-wine", "products-food-sake", "products-food-shochu", "products-food-rtd", "products-food-beer", "products-food-makgeolli",
        "products-beauty-skincare", "products-beauty-suncare", "products-beauty-toner", "products-beauty-serum", "products-beauty-moisturizer", "products-beauty-masks", "products-beauty-lip", "products-beauty-haircare", "products-beauty-bath", "products-beauty-devices", "products-beauty-inner",
        "products-health-vitamins", "products-health-sports-nutrition", "products-health-hangover", "products-health-vision", "products-health-contacts", "products-health-monitors",
        "products-food-dairy", "products-food-frozen", "products-food-instant", "products-food-kimchi", "products-food-rice", "products-food-chocolate", "products-food-tea", "products-food-coffee",
        "products-electronics-audio", "products-electronics-cameras", "products-electronics-computers", "products-electronics-phones", "products-electronics-wearables", "products-electronics-drones", "products-electronics-speakers", "products-electronics-storage",
        "products-fashion-watches", "products-fashion-bags", "products-fashion-jewelry", "products-fashion-eyewear", "products-fashion-luggage", "products-baby-dolls", "products-baby-toys", "products-sports-camping",
    ]
    excluded_all_pass = [c["key"] for c in category_results
                         if c["group"] != "destinations" and c["combined"]["rated"] >= 10
                         and (c["combined"]["collisionRate"] or 0) == 0]

    out = {
        "generated_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "source": "GenRank.com",
        "dataWindow": snap["languages"],
        "dataWindowNote": "측정 주차가 언어별로 다릅니다 — 한국(ko) week_start "
                          + str(snap["languages"]["ko"]["week_start"])
                          + " / 일본(ja)·북미(en) week_start "
                          + str(snap["languages"]["ja"]["week_start"])
                          + ". 동일 시점 비교가 아닙니다.",
        "rulesVerifiedAt": rules["meta"]["verified_at"],
        "verdictLabels": VERDICT_LABEL,
        "summary": {
            "products": summarizes(product_totals),
            "byLanguage": {L: summarizes(product_by_lang[L]) for L in langs},
            "byGroup": group_summary,
            "labelCounts": dict(sorted(all_label_counts.items(), key=lambda kv: -kv[1])),
            "placements": placement_counts,
            "rules": dict(sorted(rule_counts.items(), key=lambda kv: -kv[1])),
        },
        "categories": category_results,
        "rankedByCollision": [c["key"] for c in ranked_by_collision],
        "rankedByHard": [c["key"] for c in ranked_by_hard],
        "destinationGap": destination_gap,
        "insights": insights,
        "hardCases": hard_cases,
        "mainCategories": main_categories,
        "pickerOrder": picker_order,
        "excludedAllPass": excluded_all_pass,
    }

    for path in (OUT_DATA, OUT_SRC):
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w", encoding="utf-8") as f:
            json.dump(out, f, ensure_ascii=False, separators=(",", ":"))

    print(f"products rated={rated_total} collision={collision_total} ({collision_total/rated_total*100:.1f}%) hard={hard_total} ({hard_total/rated_total*100:.1f}%)")
    print("by language:")
    for L in langs:
        s = out["summary"]["byLanguage"][L]
        print(f"  {L}: rated={s['rated']} collision={s['collision']} ({s['collisionRate']*100:.1f}%) hard={s['hard']} ({s['hardRate']*100:.1f}%) counts={s['counts']}")
    print("by group:")
    for s in group_summary:
        print(f"  {s['group']}: rated={s['rated']} collision={s['collisionRate']*100:.1f}% hard={s['hardRate']*100:.1f}% counts={s['counts']}")
    print("top collision categories:")
    for k in out["rankedByCollision"][:12]:
        c = get_cat(k)
        print(f"  {k} ({c['name_ko']}): {c['combined']['collisionRate']*100:.1f}% hard {c['combined']['hardRate']*100:.1f}% counts={c['combined']['counts']}")
    print("top hard categories:")
    for k in out["rankedByHard"][:12]:
        c = get_cat(k)
        print(f"  {k} ({c['name_ko']}): hard {c['combined']['hardRate']*100:.1f}% collision {c['combined']['collisionRate']*100:.1f}% counts={c['combined']['counts']}")
    print("insights:")
    for i in insights:
        print("  -", i["title"], "::", i["text"])
    print("hard cases (prohibited/declare) in products:")
    for h in hard_cases:
        print(f"  [{h['language']}] {h['key']} #{h['rank']} {h['name']} — {h['verdict']} / {h['label']}")


if __name__ == "__main__":
    main()
