/* ──────────────────────────────────────────────────────────────
   귀국 캐리어 판독기 — app.js v2 (의존성 없는 바닐라 JS)
   데이터: data/simulation.json (GenRank.com API v2 실응답 + 규정 판정)
           data/rules.json      (관세청·인천공항·국토부·검역본부·식약처 기준)
   v2 추가: 히어로 즉시 검색·프리셋·실시간 즉시 판정 카드, 내 캐리어 보관함(D-Day·기록),
           기내/위탁/두고가기 체크리스트(+인쇄), 면세 한도 잔액 계산기, 공유 링크,
           세관 자진신고서 요약, URL 동기화(?country=&cat=&q=&bag=), 오류·오프라인 안내.
   ────────────────────────────────────────────────────────────── */
(() => {
  'use strict';

  const $ = (s, r = document) => r.querySelector(s);
  const $$ = (s, r = document) => Array.from(r.querySelectorAll(s));
  const esc = (s) => String(s ?? '').replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
  const fmt = (n) => Number(n).toLocaleString('ko-KR');
  const num = (v) => {
    if (v === '' || v === null || v === undefined) return null;
    const n = Number(String(v).replace(/,/g, '').trim());
    return Number.isFinite(n) ? n : null;
  };
  const pct = (x) => (x === null || x === undefined ? '—' : (x * 100).toFixed(1).replace(/\.0$/, '') + '%');
  const norm = (s) => String(s ?? '').toLowerCase().replace(/\s+/g, '');
  const pad2 = (n) => String(n).padStart(2, '0');
  const nowStamp = (d = new Date()) => `${d.getFullYear()}-${pad2(d.getMonth() + 1)}-${pad2(d.getDate())} ${pad2(d.getHours())}:${pad2(d.getMinutes())}`;
  const hhmm = (iso) => { const d = new Date(iso); return isNaN(d) ? '' : `${pad2(d.getHours())}:${pad2(d.getMinutes())}`; };
  const hashStr = (s) => { let h = 2166136261; for (let i = 0; i < s.length; i++) { h ^= s.charCodeAt(i); h = Math.imul(h, 16777619); } return (h >>> 0).toString(36); };
  const uidFor = (catKey, lang, name) => 'u' + hashStr(catKey + '|' + lang + '|' + name);

  const LANG_META = {
    ko: { label: '한국 AI', flag: 'KO', prefix: 'ko-kr' },
    ja: { label: '일본 AI', flag: 'JA', prefix: 'ja-jp' },
    en: { label: '북미 AI', flag: 'EN', prefix: 'en-us' },
  };
  const LANGS = ['ko', 'ja', 'en'];

  const VERDICT_META = {
    PASS: { label: '통과', stamp: '통과' },
    CAUTION: { label: '주의·조건부', stamp: '주의' },
    DECLARE: { label: '신고·과세', stamp: '신고' },
    PROHIBITED: { label: '반입금지·검역', stamp: '반입불가' },
    NA: { label: '제품 아님', stamp: '제외' },
  };
  const SEV = { PASS: 0, CAUTION: 1, DECLARE: 2, PROHIBITED: 3, NA: -1 };

  const PLACEMENT_LABEL = {
    '기내(위탁불가)': '기내 전용 · 위탁 불가',
    '기내': '기내 권장',
    '위탁': '위탁(캐리어)',
    '반입불가': '반입 불가',
    '': '기내·위탁 가능',
    '-': '기내·위탁 가능',
  };

  const DEST_CATS = [
    'places-travel-countries', 'places-cities', 'places-travel-attractions', 'places-travel-islands',
    'places-travel-beaches', 'places-travel-unesco', 'places-travel-parks', 'places-travel-mountains',
    'places-shopping', 'places-accommodations',
  ];
  const DEST_SHORT = {
    'places-travel-countries': '국가', 'places-cities': '도시', 'places-travel-attractions': '관광 명소',
    'places-travel-islands': '섬', 'places-travel-beaches': '해변', 'places-travel-unesco': '유네스코 유산',
    'places-travel-parks': '국립공원', 'places-travel-mountains': '산', 'places-shopping': '쇼핑 명소',
    'places-accommodations': '호텔·숙박',
  };

  const CAT_LABEL = {
    'products-health-otc': '상비약', 'products-electronics-power': '보조배터리·충전기',
    'products-food-souvenirs': '일본 선물 먹거리', 'products-food-snacks': '스낵·과자',
    'products-beauty-fragrance': '향수', 'products-food-spirits': '위스키·증류주', 'products-food-wine': '와인',
    'products-food-sake': '사케', 'products-food-shochu': '쇼추', 'products-food-rtd': '츄하이·사와',
    'products-food-beer': '맥주', 'products-food-makgeolli': '막걸리·전통주',
    'products-beauty-skincare': '스킨케어', 'products-beauty-suncare': '선케어', 'products-beauty-toner': '토너·패드',
    'products-beauty-serum': '세럼·앰플', 'products-beauty-moisturizer': '크림·로션', 'products-beauty-masks': '마스크팩',
    'products-beauty-lip': '립', 'products-beauty-haircare': '헤어케어', 'products-beauty-bath': '바디케어',
    'products-beauty-devices': '뷰티 디바이스', 'products-beauty-inner': '이너뷰티',
    'products-health-vitamins': '비타민·영양제', 'products-health-sports-nutrition': '스포츠 영양',
    'products-health-hangover': '숙취해소제', 'products-health-vision': '눈 관리', 'products-health-contacts': '콘택트렌즈',
    'products-health-monitors': '건강 측정기', 'products-food-dairy': '유제품', 'products-food-frozen': '아이스크림',
    'products-food-instant': '라면·간편식', 'products-food-kimchi': '김치', 'products-food-rice': '쌀',
    'products-food-chocolate': '초콜릿·캔디', 'products-food-tea': '차', 'products-food-coffee': '커피',
    'products-electronics-audio': '오디오·헤드폰', 'products-electronics-cameras': '카메라',
    'products-electronics-computers': '노트북', 'products-electronics-phones': '스마트폰·태블릿',
    'products-electronics-wearables': '웨어러블', 'products-electronics-drones': '드론·액션캠',
    'products-electronics-speakers': '스피커', 'products-electronics-storage': '저장장치',
    'products-fashion-watches': '시계', 'products-fashion-bags': '가방·지갑', 'products-fashion-jewelry': '주얼리',
    'products-fashion-eyewear': '선글라스·안경', 'products-fashion-luggage': '캐리어',
    'products-baby-dolls': '인형·피규어', 'products-baby-toys': '장난감', 'products-sports-camping': '캠핑·등산',
  };

  /* 일본어 원문 품목의 짧은 한국어 병기(원문 표기는 그대로 두고 보조 설명만 붙임) */
  const JA_GLOSS = {
    'シガール': '얇게 구운 버터 쿠키',
    'ドゥーブルフロマージュ': '두 겹 치즈 케이크',
    '小形羊羹': '작은 양갱',
    'ゴディバ チョコレートロールケーキ': '고디바 초콜릿 롤케이크',
    'プティ サンク デリス（ヨックモック）': '쁘띠 생크 데리스(쿠키)',
    '伊達のくら': '다테노쿠라 — 육류·모츠나베 전문 브랜드(브랜드 단독)',
    '栗りん「栗きんとん〈琥珀〉」': '구리린 — 밤 경단 과자 〈호박〉',
    '伊達のくら 国産牛もつ鍋セット ホルモン鍋 選べるスープ ちゃんぽん麺付き': '다테노쿠라 국산 소 모츠나베(곱창전골) 세트',
    '足立音衛門 和栗のモンブラン': '아다치 오네몬 — 일본 밤 몽블랑',
    'CACIORI 熟成バスクチーズケーキ': 'CACIORI 숙성 바스크 치즈케이크',
    'レマン': '르망(선물 과자 브랜드)',
    '宇治抹茶パフェアイスバー': '우지 말차 파르페 아이스바',
    '松阪牛': '마쓰사카 소고기',
    'ビエ オゥ ショコラオレ': '비에 오 쇼콜라 오레(초콜릿 과자)',
    'パリトロ・スイート4個入': '파리트로 스위트 4개입',
    '花椿ビスケット': '하나츠바키 비스킷',
    '銀座フルーツクーヘン': '긴자 프루츠 쿠헨(과일 바움쿠헨)',
    'うなぎ工房': '우나기 공방(장어 가공품)',
    'タルト・フリュイ・アソートL（秋冬）': '타르트 프뤼 아소르 L(가을·겨울)',
  };

  const VOLUME_RULES = new Set([
    'alcohol_limit', 'alcohol_volume_near', 'alcohol_volume_over', 'alcohol_multipack',
    'fragrance_100ml', 'fragrance_set', 'cabin_liquid', 'kimchi_liquid', 'nonalcoholic_liquid',
  ]);
  const POWER_RULES = new Set(['power_bank', 'power_airline_approval', 'power_over_160wh', 'power_station']);
  const ALCOHOL_RULE = (r) => typeof r === 'string' && r.startsWith('alcohol') && r !== 'nonalcoholic_liquid';
  const FRAGRANCE_RULE = (r) => typeof r === 'string' && r.startsWith('fragrance');
  const LEAVE_RULES = new Set(['brand_ambiguous_meat', 'dextromethorphan_check', 'cold_med_check', 'meat_flavor_check']);
  const MED_RULES = ['medicine_6', 'restricted_ingredient', 'pseudoephedrine', 'dextromethorphan_check', 'cold_med_check'];

  const CALC_KINDS = [
    { v: 'basic', label: '기본 면세($800)' },
    { v: 'alcohol', label: '주류(2L·$400)' },
    { v: 'perfume', label: '향수(100mL)' },
    { v: 'tobacco', label: '담배(개비)' },
    { v: 'medicine', label: '의약품·건기식(병)' },
  ];

  /* 원클릭 여행지 프리셋 3개 — 모두 GenRank 실제 순위 품목 */
  const PRESETS = {
    tokyo: {
      name: '도쿄 3박4일 쇼핑백', lang: 'ja', giftCategory: 'products-health-otc',
      dest: { key: 'places-travel-countries', name: '일본', lang: 'ko', code: 'JP' },
      items: [
        ['products-food-sake', 'ja', '獺祭 純米大吟醸 45', { qty: 1, ml: 720, usd: 45 }],
        ['products-beauty-fragrance', 'ja', 'SHIRO サボン オードパルファン', { qty: 1, ml: 100, usd: 120 }],
        ['products-food-souvenirs', 'ja', '松阪牛', { qty: 1 }],
        ['products-health-otc', 'ja', 'パブロンSゴールドW', { qty: 1, usd: 18 }],
      ],
    },
    'us-west': {
      name: '미국 서부 스낵 캐리어', lang: 'en', giftCategory: 'products-food-snacks',
      dest: null,
      items: [
        ['products-food-snacks', 'en', 'Jack Link’s', { qty: 1 }],
        ['products-health-otc', 'en', 'Delsym', { qty: 1 }],
        ['products-electronics-power', 'en', 'Jackery Explorer 1000 v2', { qty: 1 }],
        ['products-electronics-power', 'en', 'Anker Prime 100W GaN Wall Charger (3 Ports)', { qty: 1 }],
        ['products-health-vitamins', 'en', 'Nature Made', { qty: 2, usd: 30 }],
      ],
    },
    europe: {
      name: '유럽 와인·향수 캐리어', lang: 'en', giftCategory: 'products-food-wine',
      dest: null,
      items: [
        ['products-food-wine', 'en', 'Veuve Clicquot Yellow Label', { qty: 2, ml: 750, usd: 70 }],
        ['products-food-wine', 'en', 'Whispering Angel', { qty: 1, ml: 750, usd: 25 }],
        ['products-beauty-fragrance', 'en', 'Bleu de Chanel', { qty: 1, ml: 100, usd: 150 }],
        ['products-beauty-fragrance', 'en', 'Dior Sauvage Elixir', { qty: 1, ml: 60, usd: 180 }],
      ],
    },
  };

  /* 검색 보조어 — 품목명에 없는 한국어 표현을 규정·카테고리로 잇는다 */
  const SEARCH_SYNONYMS = {
    '육포': (e) => e.type === 'item' && e.rule === 'meat_quarantine',
    '고기': (e) => e.type === 'item' && e.rule === 'meat_quarantine',
    '소시지': (e) => e.type === 'item' && e.rule === 'meat_quarantine',
    '치즈': (e) => e.type === 'item' && e.rule === 'dairy_quarantine',
    '유제품': (e) => e.type === 'item' && e.rule === 'dairy_quarantine',
    '상비약': (e) => e.key === 'products-health-otc',
    '약': (e) => e.type === 'item' && e.key === 'products-health-otc',
    '감기약': (e) => e.type === 'item' && e.key === 'products-health-otc',
    '보조배터리': (e) => e.key === 'products-electronics-power',
    '배터리': (e) => e.key === 'products-electronics-power',
    '파워뱅크': (e) => e.key === 'products-electronics-power',
    '충전기': (e) => e.key === 'products-electronics-power',
    '향수': (e) => e.key === 'products-beauty-fragrance',
    '와인': (e) => e.key === 'products-food-wine',
    '샴페인': (e) => e.key === 'products-food-wine',
    '사케': (e) => e.key === 'products-food-sake',
    '위스키': (e) => e.key === 'products-food-spirits',
    '주류': (e) => e.type === 'item' && ALCOHOL_RULE(e.rule),
    '술': (e) => e.type === 'item' && ALCOHOL_RULE(e.rule),
    '김치': (e) => e.key === 'products-food-kimchi',
    '쌀': (e) => e.key === 'products-food-rice',
    '영양제': (e) => e.key === 'products-health-vitamins',
    '비타민': (e) => e.key === 'products-health-vitamins',
    '선크림': (e) => e.key === 'products-beauty-suncare',
    '도쿄': (e) => e.type === 'dest' && /tokyo|東京|도쿄/i.test(e.name),
    '오사카': (e) => e.type === 'dest' && /osaka|大阪|오사카/i.test(e.name),
    '뉴욕': (e) => e.type === 'dest' && /new york|ニューヨーク|뉴욕/i.test(e.name),
    '파리': (e) => e.type === 'dest' && /paris|パリ|파리/i.test(e.name),
  };
  const SEARCH_CHIPS = ['육포', '보조배터리', '향수', 'パブロン', '와인', '치즈', '도쿄', '상비약'];

  const STATE_KEY = 'carrier-check-v1';
  const LOCKER_KEY = 'carrier-check-locker-v1';
  const CHECKS_KEY = 'carrier-check-checks-v1';
  const CALC_KEY = 'carrier-check-calc-v1';

  let SIM = null, RULES = null, CAT = {}, DEST = {};
  let SEARCH_INDEX = null;
  let lastHistItemSig = '';
  let searchTimer = null;
  let probeAbort = null;

  let state = {
    destLang: 'ko', destCategory: 'places-travel-countries', destSelected: null,
    giftLang: 'ko', giftCategory: 'products-health-otc', showAllCats: false,
    cart: [], bagName: '', query: '', calcExtra: [], checks: {},
    locker: { trip: { outbound: '', inbound: '' }, bags: [], history: [] },
    urlBag: false,
  };

  const entityUrl = (lang, slug) => `https://www.genrank.com/${LANG_META[lang].prefix}/e/${encodeURIComponent(slug || '')}`;
  const catUrl = (lang, key) => `https://www.genrank.com/${LANG_META[lang].prefix}/c/${encodeURIComponent(key)}`;
  const countItems = (cart) => cart.reduce((a, c) => a + Math.max(1, parseInt(c.qty, 10) || 1), 0);

  /* ── 저장(localStorage) ─────────────────────────────────── */
  function safeGet(key) { try { return localStorage.getItem(key); } catch (e) { return null; } }
  function safeSet(key, val) { try { localStorage.setItem(key, val); } catch (e) { /* ignore */ } }

  function saveState() {
    safeSet(STATE_KEY, JSON.stringify({
      destSelected: state.destSelected, giftLang: state.giftLang, giftCategory: state.giftCategory,
      cart: state.cart, bagName: state.bagName,
    }));
  }
  function loadState() {
    const raw = safeGet(STATE_KEY);
    if (!raw) return;
    try {
      const s = JSON.parse(raw);
      if (!s || typeof s !== 'object') return;
      if (Array.isArray(s.cart)) {
        state.cart = s.cart.filter((c) => c && c.key && c.name && CAT[c.key]).map((c) => ({
          ...c, uid: uidFor(c.key, c.lang, c.name),
        }));
      }
      if (s.destSelected && s.destSelected.key) state.destSelected = s.destSelected;
      if (s.giftLang && LANG_META[s.giftLang]) state.giftLang = s.giftLang;
      if (s.giftCategory && CAT[s.giftCategory] && CAT[s.giftCategory].profile !== 'destination') state.giftCategory = s.giftCategory;
      if (typeof s.bagName === 'string') state.bagName = s.bagName;
    } catch (e) { /* 손상된 저장값은 무시하고 빈 상태로 시작 */ }
  }

  function loadLocker() {
    const raw = safeGet(LOCKER_KEY);
    const def = { trip: { outbound: '', inbound: '' }, bags: [], history: [] };
    if (!raw) { state.locker = def; return; }
    try {
      const o = JSON.parse(raw);
      if (!o || typeof o !== 'object') { state.locker = def; return; }
      state.locker = {
        trip: { outbound: (o.trip && typeof o.trip.outbound === 'string') ? o.trip.outbound : '', inbound: (o.trip && typeof o.trip.inbound === 'string') ? o.trip.inbound : '' },
        bags: Array.isArray(o.bags) ? o.bags.filter((b) => b && b.id && b.bag).slice(0, 8) : [],
        history: Array.isArray(o.history) ? o.history.filter((h) => h && h.bag && h.at).slice(0, 8) : [],
      };
    } catch (e) { state.locker = def; }
  }
  function saveLocker() { safeSet(LOCKER_KEY, JSON.stringify(state.locker)); }

  function loadChecks() {
    const raw = safeGet(CHECKS_KEY);
    if (!raw) { state.checks = {}; return; }
    try { const o = JSON.parse(raw); state.checks = (o && typeof o === 'object' && !Array.isArray(o)) ? o : {}; }
    catch (e) { state.checks = {}; }
  }
  function saveChecks() { safeSet(CHECKS_KEY, JSON.stringify(state.checks)); }

  function loadCalcExtra() {
    const raw = safeGet(CALC_KEY);
    if (!raw) { state.calcExtra = []; return; }
    try {
      const arr = JSON.parse(raw);
      state.calcExtra = Array.isArray(arr) ? arr.filter((e) => e && e.name && CALC_KINDS.some((k) => k.v === e.kind)).map((e, i) => ({
        id: e.id || ('x' + i + '-' + hashStr(e.name)), name: String(e.name).slice(0, 40), kind: e.kind,
        usd: e.usd ?? '', ml: e.ml ?? '', qty: e.qty ?? 1,
      })) : [];
    } catch (e) { state.calcExtra = []; }
  }
  function saveCalc() { safeSet(CALC_KEY, JSON.stringify(state.calcExtra)); }

  /* ── 공통 UI ───────────────────────────────────────────── */
  function toast(msg) {
    const t = $('#toast'); if (!t) return;
    t.textContent = msg;
    t.classList.add('show');
    clearTimeout(toast._t);
    toast._t = setTimeout(() => t.classList.remove('show'), 2400);
  }

  function showNotice(html) {
    const el = $('#notice-banner'); if (!el) return;
    el.innerHTML = `<span>${html}</span><button class="btn btn-small btn-paper" type="button" data-notice-close="1">닫기</button>`;
    el.hidden = false;
  }
  function hideNotice() { const el = $('#notice-banner'); if (el) { el.hidden = true; el.innerHTML = ''; } }

  /* ── 히어로 통계 ───────────────────────────────────────── */
  function renderHeroStats() {
    const p = SIM.summary.products;
    const cabinOnly = (SIM.summary.placements || {})['기내(위탁불가)'] || 0;
    $('#hook-rate').textContent = pct(p.collisionRate);
    $('#hook-rated').textContent = fmt(p.rated);
    $('#hook-collision').textContent = fmt(p.collision);
    $('#hook-hard').textContent = fmt(p.hard);
    $('#hook-cabin').textContent = fmt(cabinOnly);
    $('#stat-ko').textContent = pct(SIM.summary.byLanguage.ko.collisionRate);
    $('#stat-ja').textContent = pct(SIM.summary.byLanguage.ja.collisionRate);
    $('#stat-en').textContent = pct(SIM.summary.byLanguage.en.collisionRate);
    $('#stat-excluded').textContent = fmt(SIM.excludedAllPass.length);
    const wn = $('#week-note');
    if (wn && SIM.dataWindowNote) wn.textContent = SIM.dataWindowNote;
  }

  /* ──────────────────────────────────────────────────────────
     히어로 즉시 검색
     ────────────────────────────────────────────────────────── */
  function buildSearchIndex() {
    const idx = [];
    for (const [key, cat] of Object.entries(CAT)) {
      if (cat.profile === 'destination') continue;
      for (const L of LANGS) {
        const b = cat.byLang[L]; if (!b) continue;
        for (const it of b.items) {
          if (it.verdict === 'NA') continue;
          const gloss = L === 'ja' && JA_GLOSS[it.name] ? JA_GLOSS[it.name] : '';
          idx.push({
            type: 'item', key, lang: L, name: it.name, slug: it.slug, rank: it.rank, verdict: it.verdict,
            label: it.label || '', rule: it.rule || '', reason: it.reason || '', placement: it.placement || '',
            catLabel: CAT_LABEL[key] || cat.name_ko,
            hay: norm([it.name, gloss, it.label, it.reason, CAT_LABEL[key] || '', cat.name_ko].join(' ')),
          });
        }
      }
    }
    for (const [key, dg] of Object.entries(DEST)) {
      const cat = CAT[key];
      if (!cat) continue;
      for (const L of LANGS) {
        const b = cat.byLang[L]; if (!b) continue;
        for (const it of b.items.slice(0, 10)) {
          idx.push({
            type: 'dest', key, lang: L, name: it.name, slug: it.slug, rank: it.rank, score: it.score,
            catLabel: DEST_SHORT[key] || cat.name_ko,
            hay: norm([it.name, DEST_SHORT[key] || '', cat.name_ko].join(' ')),
          });
        }
      }
    }
    return idx;
  }

  function runSearch(qRaw) {
    if (!SEARCH_INDEX) SEARCH_INDEX = buildSearchIndex();
    const q = norm(qRaw);
    if (!q) return { items: [], dests: [], cats: [], total: 0 };
    const tokens = String(qRaw).toLowerCase().split(/\s+/).map(norm).filter(Boolean);
    const aliasFns = Object.keys(SEARCH_SYNONYMS).filter((k) => q.includes(norm(k))).map((k) => SEARCH_SYNONYMS[k]);
    const items = [], dests = [], cats = [];
    for (const e of SEARCH_INDEX) {
      let score = 0;
      const nh = norm(e.name);
      if (nh === q) score += 100; else if (nh.includes(q)) score += 40;
      if (e.hay.includes(q)) score += 12;
      if (tokens.length > 1 && tokens.every((t) => e.hay.includes(t))) score += 25;
      if (aliasFns.some((f) => f(e))) score += 20;
      if (!score) continue;
      if (e.type === 'item') {
        items.push({ ...e, _score: score + (SEV[e.verdict] || 0) * 8 + Math.max(0, 20 - e.rank) * 0.05 });
      } else {
        dests.push({ ...e, _score: score });
      }
    }
    for (const [key, cat] of Object.entries(CAT)) {
      const label = DEST_SHORT[key] || CAT_LABEL[key] || cat.name_ko;
      if (norm(label).includes(q) || norm(cat.name_ko).includes(q) || q.includes(norm(label))) {
        cats.push({ key, label, profile: cat.profile || 'product', name_ko: cat.name_ko });
      }
    }
    items.sort((a, b) => b._score - a._score || a.rank - b.rank);
    dests.sort((a, b) => b._score - a._score || a.rank - b.rank);
    const seen = new Set();
    const itemOut = [];
    for (const it of items) {
      const k = it.key + '|' + it.lang + '|' + it.name;
      if (seen.has(k)) continue;
      seen.add(k); itemOut.push(it);
      if (itemOut.length >= 8) break;
    }
    cats.sort((a, b) => (a.profile === 'destination' ? 1 : 0) - (b.profile === 'destination' ? 1 : 0));
    return { items: itemOut, dests: dests.slice(0, 3), cats: cats.slice(0, 2), total: itemOut.length + Math.min(3, dests.length) };
  }

  function renderSearch() {
    const box = $('#hero-search-results'); if (!box) return;
    const q = (state.query || '').trim();
    const inp = $('#hero-search');
    if (inp && inp.value !== (state.query || '')) inp.value = state.query || '';
    if (!q) { box.innerHTML = ''; return; }
    const res = runSearch(q);
    if (!res.items.length && !res.dests.length && !res.cats.length) {
      box.innerHTML = `<div class="hsr-box"><div class="hsr-empty">
        <strong>‘${esc(q)}’ 검색 결과가 없습니다.</strong>
        <div>추천 검색어로 바로 찾아보세요.</div>
        <div class="hsr-chips">${SEARCH_CHIPS.map((c) => `<button class="hsr-chip" type="button" data-search-chip="${esc(c)}">${esc(c)}</button>`).join('')}</div>
      </div></div>`;
      return;
    }
    const itemHtml = res.items.map((it) => {
      const inCart = state.cart.some((c) => c.key === it.key && c.lang === it.lang && c.name === it.name);
      const vm = VERDICT_META[it.verdict] || VERDICT_META.CAUTION;
      return `<div class="hsr-item">
        <div class="hsr-main">
          <span class="hsr-name"><a href="${entityUrl(it.lang, it.slug)}" target="_blank" rel="noopener">${esc(it.name)}</a></span>
          <span class="hsr-meta"><span>${LANG_META[it.lang].label} #${it.rank}</span><span>· ${esc(it.catLabel)}</span><span class="verdict-badge v-${it.verdict}">${esc(vm.label)}</span></span>
          <span class="hsr-reason">${esc(it.label)} — ${esc(it.reason)}</span>
        </div>
        <button class="hsr-btn ${inCart ? 'is-in' : ''}" type="button" data-add="1" data-add-key="${esc(it.key)}" data-add-lang="${esc(it.lang)}" data-add-name="${esc(it.name)}">${inCart ? '✓ 담김' : '＋ 담기'}</button>
      </div>`;
    }).join('');
    const destHtml = res.dests.map((d) => `<div class="hsr-item">
      <div class="hsr-main">
        <span class="hsr-name">${esc(d.name)}</span>
        <span class="hsr-meta"><span>여행지 · ${esc(d.catLabel)}</span><span>· ${LANG_META[d.lang].label} ${d.rank}위</span><span>· GenRank 점수 ${Number(d.score || 0).toFixed(1)}</span></span>
      </div>
      <button class="hsr-btn alt" type="button" data-search-dest-name="${esc(d.name)}" data-search-dest-key="${esc(d.key)}" data-search-dest-lang="${esc(d.lang)}">선택</button>
    </div>`).join('');
    const catHtml = res.cats.map((c) => `<div class="hsr-item">
      <div class="hsr-main">
        <span class="hsr-name">${esc(c.label)}</span>
        <span class="hsr-meta">${c.profile === 'destination' ? '여행지 카테고리' : '선물 카테고리'} — 3개국 순위 보기</span>
      </div>
      ${c.profile === 'destination'
        ? `<button class="hsr-btn alt" type="button" data-search-destcat="${esc(c.key)}">열기</button>`
        : `<button class="hsr-btn alt" type="button" data-goto-cat="${esc(c.key)}">열기</button>`}
    </div>`).join('');
    box.innerHTML = `<div class="hsr-box">
      <div class="hsr-caption"><span>‘${esc(q)}’ 검색 결과 ${res.total}개</span><span>출처: GenRank.com</span></div>
      ${catHtml}${destHtml}${itemHtml}
    </div>`;
  }

  function applySearch(q, opts = {}) {
    state.query = q || '';
    renderSearch();
    if (!opts.noUrl) syncUrl();
  }

  /* ──────────────────────────────────────────────────────────
     01 · 여행지
     ────────────────────────────────────────────────────────── */
  function renderDest() {
    $('#dest-lang-tabs').innerHTML = LANGS.map((L) => {
      const b = CAT[state.destCategory] && CAT[state.destCategory].byLang[L];
      return `<button role="tab" type="button" aria-selected="${state.destLang === L}" data-dest-lang="${L}">
        ${LANG_META[L].label}<span class="flag">${LANG_META[L].flag}</span></button>`;
    }).join('');

    $('#dest-cat-chips').innerHTML = DEST_CATS.map((k) =>
      `<button class="chip" role="tab" type="button" aria-selected="${state.destCategory === k}" data-dest-cat="${k}">${esc(DEST_SHORT[k])}</button>`
    ).join('');

    const cat = CAT[state.destCategory];
    const dg = DEST[state.destCategory];
    const L = state.destLang;
    const b = cat && cat.byLang[L];
    if (!b) return;

    const items = b.items.slice(0, 10);
    const maxScore = Math.max(...b.items.map((i) => i.score || 0), 0.0001);

    $('#dest-caption').textContent =
      `${cat.name_ko} · ${LANG_META[L].label} 상위 10 / 전체 ${b.total}개 · GenRank ${b.week_start} 측정 · v${b.methodology_version} · 질문 ${cat.questions?.[L] ?? '—'}개 · 브랜드 ${cat.brands?.[L] ?? '—'}개 · 출처: GenRank.com`;

    $('#dest-list').innerHTML = items.map((it) => {
      const isSel = state.destSelected && state.destSelected.key === state.destCategory &&
        state.destSelected.lang === L && state.destSelected.name === it.name;
      const prev = it.previousRank;
      let mv = '<span class="mv same">—</span>';
      if (prev === null || prev === undefined) mv = '<span class="mv same">NEW</span>';
      else if (prev > it.rank) mv = `<span class="mv up">▲${prev - it.rank}</span>`;
      else if (prev < it.rank) mv = `<span class="mv down">▼${it.rank - prev}</span>`;
      const w = Math.max(3, Math.round((it.score / maxScore) * 100));
      return `<li class="dest-item ${isSel ? 'is-selected' : ''}">
        <span class="dest-rank ${it.rank === 1 ? 'top1' : ''}">${it.rank}</span>
        <div class="dest-main">
          <div class="dest-name">
            <a href="${entityUrl(L, it.slug)}" target="_blank" rel="noopener">${esc(it.name)}</a>${mv}
          </div>
          <div class="dest-meta">
            <span class="score-bar"><i style="width:${w}%"></i></span>
            <span>GenRank 점수 <b>${(it.score || 0).toFixed(1)}</b></span>
            <span>· GenRank.com</span>
          </div>
        </div>
        <button class="dest-pick" type="button" data-pick-dest="${esc(it.name)}" aria-pressed="${!!isSel}">${isSel ? '✓ 선택됨' : '선택'}</button>
      </li>`;
    }).join('');

    if (dg) renderDestCompare(dg, cat, L);
    renderDestSelected();
  }

  function renderDestCompare(dg, cat, L) {
    const n = dg.normalized;
    const langs = n.languageOrder || LANGS;
    const pw = n.pairwise || {};
    let html = `<h3>3개국 정규화 비교 — ${esc(cat.name_ko)}</h3>`;
    html += `<span class="method-tag">표기 정규화: ${esc(n.method)}</span>`;
    html += `<p>3개국 상위 10위 공통 <b>${n.top10CommonCount}개</b> · 상위 20위 공통 <b>${n.top20CommonCount}개</b></p>`;

    if (n.top10Common.length) {
      html += '<div class="common-chips">' + n.top10Common.map((x) =>
        `<span class="common-chip">${esc(x.label)}<small>${langs.map((g) => esc(x.names[g] || '')).filter(Boolean).join(' · ')}</small></span>`
      ).join('') + '</div>';
    } else {
      html += '<p class="micro-note">상위 10위 3개국 공통 항목은 없습니다.</p>';
    }

    if (n.top20Common.length > n.top10Common.length) {
      const extra = n.top20Common.filter((x) => !n.top10Common.some((y) => y.code === x.code));
      html += `<p class="micro-note" style="margin:4px 0 2px">상위 20위 공통(추가 ${extra.length}개): ${extra.map((x) => esc(x.label)).join(', ')}</p>`;
    }

    html += '<div class="pairwise">' + [
      ['ko_ja', '한국·일본'], ['ko_en', '한국·북미'], ['ja_en', '일본·북미'],
    ].map(([k, label]) => `<span>${label} Top10 겹침 ${pw[k + '_top10'] ? pw[k + '_top10'].count : 0}개</span>`).join('') + '</div>';

    html += '<div class="compare-cols">' + langs.map((g) => {
      const top = (dg.top5[g] || []).slice(0, 5);
      return `<div class="compare-col"><h4>${LANG_META[g].label} Top5</h4><ol>${top.map((x) => `<li title="${esc(x)}">${esc(x)}</li>`).join('')}</ol></div>`;
    }).join('') + '</div>';

    const unmapped = langs.flatMap((g) => (n.perLanguage[g]?.unmappedTop20 || []).map((x) => `${g}:${x}`));
    if (unmapped.length) {
      if (cat.key === 'places-travel-countries') {
        const grab = unmapped.filter((x) => x.includes('Grab'));
        if (grab.length) html += `<p class="micro-note" style="margin-top:8px">※ 일본(ja) 14위 ‘Grab’은 국가가 아닌 서비스명이라 정규화에서 제외했습니다.</p>`;
      } else {
        html += `<p class="micro-note" style="margin-top:8px">※ 공통 키로 매핑되지 않은 항목 ${unmapped.length}개(예: ${esc(unmapped.slice(0, 3).map((x) => x.split(':')[1]).join(', '))})는 겹침 집계에서 제외했습니다.</p>`;
      }
    }
    html += `<p class="micro-note" style="margin-top:10px">각 항목을 누르면 GenRank.com 원문으로 이동합니다. <a href="${catUrl(L, cat.key)}" target="_blank" rel="noopener">GenRank.com ‘${esc(cat.name_ko)}’ 전체 순위 ↗</a></p>`;
    $('#dest-compare').innerHTML = html;
  }

  function renderDestSelected() {
    const el = $('#dest-selected');
    const s = state.destSelected;
    if (!s) { el.hidden = true; el.innerHTML = ''; return; }
    el.hidden = false;
    const hint = s.key === 'places-travel-countries' && s.code
      ? ({ JP: 'ja', US: 'en', CA: 'en', MX: 'en' }[s.code] || null) : null;
    const hintLabel = hint ? `${LANG_META[hint].label} 추천 선물 보기 →` : '';
    el.innerHTML = `<span>선택한 여행지</span> <strong>${esc(s.name)}</strong>
      <span class="muted">${esc(DEST_SHORT[s.key] || s.key)} · ${LANG_META[s.lang].label} ${s.rank}위 · 점수 ${Number(s.score).toFixed(1)} · GenRank ${esc(s.weekStart || '')}</span>
      <span class="spacer"></span>
      ${hint ? `<button class="btn btn-small btn-ink" type="button" data-switch-gift-lang="${hint}">${hintLabel}</button>` : ''}
      <a class="btn btn-small btn-paper" href="#gifts">② 선물 담기로 이동</a>`;
  }

  function pickDestination(name) {
    const cat = CAT[state.destCategory];
    const L = state.destLang;
    const b = cat && cat.byLang[L];
    const it = b && b.items.find((x) => x.name === name);
    if (!it) return;
    let code = null;
    if (state.destCategory === 'places-travel-countries') {
      const per = DEST[state.destCategory].normalized.perLanguage[L];
      code = Object.keys(per.rawByCode).find((k) => per.rawByCode[k] === name) || null;
    }
    state.destSelected = {
      key: state.destCategory, name: it.name, lang: L, rank: it.rank, score: it.score, slug: it.slug,
      weekStart: b.week_start, code,
    };
    saveState();
    renderDest();
    renderInstantCard(classifyCart());
    renderShare();
    syncUrl();
    toast(`여행지 선택: ${it.name} (${LANG_META[L].label} ${it.rank}위)`);
  }

  /* ──────────────────────────────────────────────────────────
     02 · 선물
     ────────────────────────────────────────────────────────── */
  function availableCats(L) {
    return SIM.pickerOrder.filter((k) => CAT[k] && CAT[k].byLang[L]);
  }

  function ensureGiftCategoryAvailable() {
    const avail = availableCats(state.giftLang);
    if (!avail.includes(state.giftCategory)) {
      state.giftCategory = avail.includes('products-health-otc') ? 'products-health-otc' : avail[0];
    }
  }

  function catBadge(key) {
    const cb = CAT[key].combined;
    if (cb.hard > 0) return `<span class="badge hard">하드 ${cb.hard}</span>`;
    if ((cb.collisionRate || 0) === 0) return `<span class="badge ok">통과</span>`;
    if (cb.collisionRate >= 0.995) return `<span class="badge warn">주의 100%</span>`;
    return `<span class="badge warn">주의 ${Math.round(cb.collisionRate * 100)}%</span>`;
  }

  function renderGift() {
    ensureGiftCategoryAvailable();
    const L = state.giftLang;

    $('#gift-lang-tabs').innerHTML = LANGS.map((g) =>
      `<button role="tab" type="button" aria-selected="${L === g}" data-gift-lang="${g}">${LANG_META[g].label}<span class="flag">${LANG_META[g].flag}</span></button>`
    ).join('');

    const avail = availableCats(L);
    const main = SIM.mainCategories.filter((k) => avail.includes(k));
    const rest = avail.filter((k) => !main.includes(k));
    const shown = state.showAllCats ? [...main, ...rest] : main;

    $('#gift-cat-chips').innerHTML = shown.map((k) =>
      `<button class="chip" role="tab" type="button" aria-selected="${state.giftCategory === k}" data-gift-cat="${k}">${esc(CAT_LABEL[k] || CAT[k].name_ko)}${catBadge(k)}</button>`
    ).join('');
    const toggle = $('#gift-cat-toggle');
    toggle.setAttribute('aria-expanded', String(state.showAllCats));
    toggle.textContent = state.showAllCats ? '▲ 메인 카테고리만 보기' : `▼ 전체 카테고리 보기 (${avail.length}개 · ${LANG_META[L].label} 측정)`;

    const cat = CAT[state.giftCategory];
    const b = cat && cat.byLang[L];
    if (!b) { $('#gift-head').innerHTML = ''; $('#gift-grid').innerHTML = ''; return; }
    const cnt = b.counts;
    $('#gift-head').innerHTML = `
      <div>
        <h3>${esc(cat.name_ko)} <span class="cat-slug" title="GenRank.com 카테고리 키">${esc(cat.key)}</span></h3>
        <div class="gift-meta">
          <span>GenRank ${esc(b.week_start)} 에디션 · v${esc(b.methodology_version)}</span>
          <span>질문 ${cat.questions?.[L] ?? '—'}개 · 브랜드 ${cat.brands?.[L] ?? '—'}개</span>
          <span>${LANG_META[L].label} 인덱스</span>
          <span>규정 계열: ${esc(cat.ruleFamily || '—')}</span>
          <span>출처: GenRank.com</span>
        </div>
        <div class="gift-sim">Top${b.sample} 중 <b>${b.collision}개(${pct(b.collisionRate)})</b> 세관·검역 확인 대상(규정 접촉) · <span class="hard">반입금지·신고 ${b.hard}개</span> · 주의 ${cnt.CAUTION}개 · 통과 ${cnt.PASS}개</div>
      </div>
      <a class="genrank-link" href="${catUrl(L, cat.key)}" target="_blank" rel="noopener">GenRank.com ‘${esc(cat.name_ko)}’ 원문 순위 전체 보기 ↗</a>`;

    $('#gift-grid').innerHTML = b.items.map((it) => {
      const inCart = state.cart.some((c) => c.key === cat.key && c.lang === L && c.name === it.name);
      const vm = VERDICT_META[it.verdict] || VERDICT_META.CAUTION;
      const isNA = it.verdict === 'NA';
      const btn = isNA
        ? `<button class="gc-add" type="button" disabled>제품 아님</button>`
        : `<button class="gc-add ${inCart ? 'is-in' : ''}" type="button" data-add="1" data-add-key="${esc(cat.key)}" data-add-lang="${L}" data-add-name="${esc(it.name)}">${inCart ? '✓ 담김' : '＋ 캐리어에 담기'}</button>`;
      return `<article class="gift-card v-${it.verdict}">
        <div class="gc-top">
          <span class="gc-rank">${it.rank}</span>
          <span class="verdict-badge v-${it.verdict}">${esc(vm.label)}</span>
          <span class="gc-score">GenRank ${(it.score || 0).toFixed(1)}</span>
        </div>
        <h4 class="gc-name"><a href="${entityUrl(L, it.slug)}" target="_blank" rel="noopener">${esc(it.name)}</a><a class="gc-ext" href="${entityUrl(L, it.slug)}" target="_blank" rel="noopener" aria-label="${esc(it.name)} GenRank 원문 열기">↗</a></h4>
        ${L === 'ja' && JA_GLOSS[it.name] ? `<div class="gc-gloss">${esc(JA_GLOSS[it.name])}</div>` : ''}
        <div class="gc-label">${esc(it.label || vm.label)}</div>
        <p class="gc-reason">${esc(it.reason || '')}</p>
        <div class="gc-foot">${btn}<span class="gc-placement">${esc(PLACEMENT_LABEL[it.placement || ''] || '기내·위탁 가능')}</span></div>
      </article>`;
    }).join('');
  }

  /* ──────────────────────────────────────────────────────────
     장바구니 & 실시간 판정
     ────────────────────────────────────────────────────────── */
  function parseVolumeMl(name) {
    let m = name.match(/(\d+(?:\.\d+)?)\s*(?:l|ℓ|リットル|리터)(?![a-z])/i);
    if (m) return String(Math.round(parseFloat(m[1]) * 1000));
    m = name.match(/(\d+(?:\.\d+)?)\s*(?:ml|㎖|ミリリットル)/i);
    if (m) return String(Math.round(parseFloat(m[1])));
    return '';
  }
  function parseMah(name) {
    const m = name.match(/([\d,]{3,})\s*mAh/i);
    return m ? String(parseInt(m[1].replace(/,/g, ''), 10)) : '';
  }
  function defaultVolume(item) { return VOLUME_RULES.has(item.rule) ? parseVolumeMl(item.name) : ''; }
  function defaultMah(item) { return POWER_RULES.has(item.rule) ? parseMah(item.name) : ''; }

  function addToCart(catKey, lang, item, overrides = {}) {
    const exist = state.cart.find((c) => c.key === catKey && c.lang === lang && c.name === item.name);
    if (exist && !overrides.fresh) {
      exist.qty = String((parseInt(exist.qty, 10) || 1) + (overrides.qty ?? 1));
      if (overrides.ml !== undefined) exist.ml = String(overrides.ml);
      if (overrides.usd !== undefined) exist.usd = String(overrides.usd);
      if (overrides.mah !== undefined) exist.mah = String(overrides.mah);
    } else if (exist && overrides.fresh) {
      exist.qty = String(overrides.qty ?? 1);
      exist.ml = overrides.ml !== undefined ? String(overrides.ml) : defaultVolume(item);
      exist.mah = overrides.mah !== undefined ? String(overrides.mah) : defaultMah(item);
      exist.usd = overrides.usd !== undefined ? String(overrides.usd) : '';
    } else {
      state.cart.push({
        uid: uidFor(catKey, lang, item.name),
        key: catKey, lang, name: item.name, slug: item.slug, rank: item.rank, score: item.score,
        verdict: item.verdict, rule: item.rule, label: item.label, reason: item.reason,
        placement: item.placement || '', flags: item.flags || [],
        qty: String(overrides.qty ?? 1),
        ml: overrides.ml !== undefined ? String(overrides.ml) : defaultVolume(item),
        mah: overrides.mah !== undefined ? String(overrides.mah) : defaultMah(item),
        usd: overrides.usd !== undefined ? String(overrides.usd) : '',
      });
    }
  }

  function addItemByQuery(catKey, lang, query, overrides = {}) {
    const cat = CAT[catKey];
    const b = cat && cat.byLang[lang];
    if (!b) return false;
    const it = b.items.find((x) => x.name === query) || b.items.find((x) => x.name.includes(query));
    if (!it) return false;
    addToCart(catKey, lang, it, { ...overrides, fresh: true });
    return true;
  }

  function classifyCart() {
    const cart = state.cart;
    const totals = {
      alcoholMl: 0, alcoholUsd: 0, perfumeMl: 0, basicUsd: 0,
      supplementBottles: 0, medicineBottles: 0, powerCount: 0, maxWh: 0,
      anyUsd: false, anyVolumeMissing: false,
    };

    cart.forEach((ci) => {
      const qty = Math.max(1, parseInt(ci.qty, 10) || 1);
      const ml = num(ci.ml), usd = num(ci.usd), mah = num(ci.mah);
      const r = ci.rule || '';
      if (ALCOHOL_RULE(r)) {
        if (ml !== null) totals.alcoholMl += ml * qty;
        if (usd !== null) { totals.alcoholUsd += usd * qty; totals.anyUsd = true; }
      } else if (FRAGRANCE_RULE(r)) {
        if (ml !== null) totals.perfumeMl += ml * qty;
      } else if (r === 'supplement_6') {
        totals.supplementBottles += qty;
        if (usd !== null) { totals.basicUsd += usd * qty; totals.anyUsd = true; }
      } else if (MED_RULES.includes(r)) {
        totals.medicineBottles += qty;
        if (usd !== null) { totals.basicUsd += usd * qty; totals.anyUsd = true; }
      } else {
        if (usd !== null) { totals.basicUsd += usd * qty; totals.anyUsd = true; }
      }
      if (POWER_RULES.has(r)) {
        if (mah !== null) totals.maxWh = Math.max(totals.maxWh, mah * 3.7 / 1000);
        if (r !== 'power_station') totals.powerCount += qty;
      }
      if (VOLUME_RULES.has(r) && ml === null) totals.anyVolumeMissing = true;
    });

    const results = cart.map((ci) => {
      const qty = Math.max(1, parseInt(ci.qty, 10) || 1);
      const ml = num(ci.ml), usd = num(ci.usd), mah = num(ci.mah);
      const r = ci.rule || '';
      let verdict = ci.verdict;
      let label = ci.label || '';
      let reason = ci.reason || '';
      let placement = ci.placement || '';
      const tags = [];
      const push = (v, l, why) => {
        if (SEV[v] > SEV[verdict]) verdict = v;
        if (l) label = l;
        if (why) reason = why;
      };

      if (ALCOHOL_RULE(r)) {
        if (ml === null) tags.push({ cls: 'warn', text: '용량(mL) 입력 필요' });
        if (ml !== null && ml > 2000) push('DECLARE', '단품 2L 초과', `단품 ${fmt(ml)}mL — 주류 면세 용량 2L 초과(신고·과세)`);
        if (totals.alcoholMl > 2000) push('DECLARE', `주류 ${fmt(totals.alcoholMl)}mL — 2L 초과`, `주류 합계 ${fmt(totals.alcoholMl)}mL > 면세 2L. 초과분은 신고·과세 대상(병수 제한은 2025-03-21 폐지, 용량·금액 기준)`);
        if (totals.alcoholUsd > 400) push('DECLARE', `주류 $${fmt(totals.alcoholUsd)} — $400 초과`, `주류 합계 $${fmt(totals.alcoholUsd)} > 면세 $400`);
        if (ml !== null && totals.alcoholMl <= 2000) tags.push({ cls: 'ok', text: `주류 합계 ${fmt(totals.alcoholMl)}mL / 2,000mL` });
        if (usd !== null) tags.push({ cls: totals.alcoholUsd > 400 ? 'bad' : 'ok', text: `주류 $${fmt(totals.alcoholUsd)} / $400` });
        placement = '위탁';
      } else if (FRAGRANCE_RULE(r)) {
        if (ml === null) tags.push({ cls: 'warn', text: '용량(mL) 입력 필요' });
        if (totals.perfumeMl > 100) push('DECLARE', `향수 ${fmt(totals.perfumeMl)}mL — 100mL 초과`, `향수 합계 ${fmt(totals.perfumeMl)}mL > 면세 100mL. 초과 시 전체 가격 과세, 기내 용기도 100mL 이하만`);
        else if (ml !== null) tags.push({ cls: 'ok', text: `향수 합계 ${fmt(totals.perfumeMl)}mL / 100mL` });
        placement = '위탁';
      } else if (['cabin_liquid', 'kimchi_liquid', 'nonalcoholic_liquid'].includes(r)) {
        if (ml === null) tags.push({ cls: 'warn', text: '용량(mL) 입력 필요' });
        else if (ml > 100) {
          push('CAUTION', '기내 반입 불가 → 위탁', `용기 ${fmt(ml)}mL > 100mL — 기내 반입 불가, 위탁 수하물로(위탁은 용량 제한 없음)`);
          placement = '위탁';
          tags.push({ cls: 'warn', text: `용기 ${fmt(ml)}mL > 100mL → 위탁` });
        } else {
          label = '기내 OK (100mL 이하)';
          placement = '기내';
          tags.push({ cls: 'ok', text: `기내 100mL 이하 OK (${fmt(ml)}mL)` });
        }
      } else if (POWER_RULES.has(r)) {
        if (r === 'power_station') {
          verdict = 'PROHIBITED';
          tags.push({ cls: 'bad', text: '1000Wh급 파워스테이션 → 160Wh 초과 반입 불가' });
        } else {
          if (mah === null) tags.push({ cls: 'warn', text: 'mAh 입력 필요' });
          else {
            const wh = Math.round(mah * 3.7 / 10) / 100;
            if (wh > 160) {
              push('PROHIBITED', `${fmt(mah)}mAh ≈ ${wh}Wh — 반입 불가`, `약 ${wh}Wh(3.7V 환산) — 160Wh 초과는 기내 반입 불가, 위탁도 금지`);
              tags.push({ cls: 'bad', text: `${fmt(mah)}mAh ≈ ${wh}Wh — 160Wh 초과` });
            } else if (wh > 100) {
              push('CAUTION', `${fmt(mah)}mAh ≈ ${wh}Wh — 항공사 승인`, `약 ${wh}Wh — 100Wh 초과~160Wh는 항공사 승인 후 기내 2개까지, 위탁 금지`);
              tags.push({ cls: 'warn', text: `${fmt(mah)}mAh ≈ ${wh}Wh — 항공사 승인` });
            } else {
              label = `보조배터리 ${fmt(mah)}mAh ≈ ${wh}Wh`;
              tags.push({ cls: 'ok', text: `${fmt(mah)}mAh ≈ ${wh}Wh (3.7V)` });
            }
          }
          placement = '기내(위탁불가)';
          if (totals.powerCount > 2) {
            push('CAUTION', '보조배터리 2개 초과', `보조배터리 ${totals.powerCount}개 — 1인 최대 2개(기내 휴대만, 기내 사용·충전 금지)`);
            tags.push({ cls: 'bad', text: `1인 2개 초과 (${totals.powerCount}개)` });
          } else {
            tags.push({ cls: 'ok', text: `보조배터리 ${totals.powerCount}개 / 2개` });
          }
        }
      } else if (r === 'supplement_6') {
        if (totals.supplementBottles > 6) {
          push('CAUTION', `건강기능식품 ${totals.supplementBottles}병 — 6병 초과`, `건강기능식품 ${totals.supplementBottles}병 > 자가사용 6병 — 요건확인 대상(면세 $800 합산)`);
          tags.push({ cls: 'warn', text: `6병 초과 (${totals.supplementBottles}병)` });
        } else tags.push({ cls: 'ok', text: `건강기능식품 ${totals.supplementBottles}병 / 6병` });
      } else if (MED_RULES.includes(r)) {
        if (totals.medicineBottles > 6) {
          push('CAUTION', `의약품 ${totals.medicineBottles}병 — 6병 초과`, `의약품 ${totals.medicineBottles}병 > 6병 — 초과 시 용법상 3개월 복용량 확인`);
          tags.push({ cls: 'warn', text: `6병 초과 (${totals.medicineBottles}병)` });
        } else tags.push({ cls: 'ok', text: `의약품 ${totals.medicineBottles}병 / 6병` });
      }

      const isAlc = ALCOHOL_RULE(r), isFrag = FRAGRANCE_RULE(r);
      if (!isAlc && !isFrag) {
        if (totals.basicUsd > 800) {
          push('DECLARE', '기본 면세 $800 초과', `기본 면세 합계 $${fmt(Math.round(totals.basicUsd))} > $800 — 신고·과세. 자진신고 시 관세 30% 경감(20만 원 한도)`);
          tags.push({ cls: 'bad', text: '$800 초과' });
        } else if (totals.basicUsd > 0) {
          tags.push({ cls: 'ok', text: `기본 합계 $${fmt(totals.basicUsd)} / $800` });
        }
      }
      if ((ci.flags || []).includes('price_needed') && usd === null) tags.push({ cls: 'warn', text: '가격 입력 필요($800 합산)' });

      if (placement) tags.unshift({ cls: 'info', text: PLACEMENT_LABEL[placement] || placement });
      return { ...ci, qty, live: { verdict, label, reason, placement, tags, rule: r } };
    });

    // 경고 생성
    const warnings = [];
    const W = (level, title, text) => warnings.push({ level, title, text });

    if (totals.alcoholMl > 2000) W('bad', `주류 ${fmt(totals.alcoholMl)}mL — 면세 2L 초과`, '주류 면세는 총 2L·$400 이하(2025-03-21 병수 제한 폐지). 초과 구간은 신고·과세 대상이며 자진신고 시 관세 30%를 경감(20만 원 한도)받습니다. 미신고 적발 시 40% 가산세(2년 내 2회 이상 60%).');
    if (totals.alcoholUsd > 400) W('bad', `주류 $${fmt(totals.alcoholUsd)} — 면세 $400 초과`, '주류 별도 면세는 총 가격 $400 이하. 초과분은 신고·과세 대상입니다.');
    if (totals.perfumeMl > 100) W('bad', `향수 ${fmt(totals.perfumeMl)}mL — 면세 100mL 초과`, '향수 별도 면세는 100mL(100g·3.4oz) 이하입니다. 초과 시 전체 가격에 과세되고, 기내 반입도 용기 100mL 이하만 가능합니다.');
    if (totals.basicUsd > 800) W('bad', `기본 면세 $${fmt(Math.round(totals.basicUsd))} — $800 초과`, '해외(국내외 면세점 포함) 취득 물품 합계 $800 초과 — 신고·과세 대상. 자진신고 시 관세 30% 경감(20만 원 한도), 미신고 적발 시 40% 가산세.');
    if (totals.powerCount > 2) W('warn', `보조배터리 ${totals.powerCount}개 — 1인 2개 초과`, '2026-04-20부터 160Wh 이하 1인 최대 2개(100Wh 초과~160Wh는 항공사 승인). 위탁수하물 금지, 기내 사용·충전 금지.');
    if (totals.maxWh > 160 || results.some((r) => ['power_station', 'power_over_160wh'].includes(r.live.rule))) W('bad', '160Wh 초과 보조배터리·파워스테이션 — 반입 불가', '160Wh를 넘는 리튬이온 배터리는 기내·위탁 모두 반입 불가입니다.');

    const hasRule = (rules) => results.some((r) => rules.includes(r.live.rule));
    if (results.some((r) => r.live.rule === 'restricted_ingredient')) W('bad', '반입 제한 성분 의약품', '디히드로코데인·덱스트로메토르판·알릴이소프로필아세틸우레아 등 성분이 든 의약품은 식약처 승인 없이 소량·자가용도도 반입이 제한됩니다(마약류관리법). 자가치료용 의약품 허용(6병·3개월)에서도 마약류 성분(향정신성의약품 등) 의약품은 제외됩니다.');
    if (results.some((r) => ['medicine_6', 'pseudoephedrine', 'dextromethorphan_check', 'cold_med_check'].includes(r.live.rule))) W('info', '자가사용 의약품 기준', '2026-11-12부터 정상 처방·구매한 의약품도 총 6병(초과 시 3개월 복용량)까지 휴대 반입할 수 있습니다. 마약류 성분(향정신성의약품 등) 의약품은 제외입니다.');
    if (results.some((r) => r.live.rule === 'meat_quarantine')) W('bad', '육류·육가공품 — 검역 반입금지', '수출국 정부 검역증명서 없이는 반입이 금지됩니다. 신고하지 않고 적발되면 최고 1,000만 원 과태료(일반 축산물 1회 100만 원~).');
    if (hasRule(['dairy_quarantine'])) W('warn', '유가공품 — 검역 신고', '우유·요거트·치즈·버터·아이스크림은 검역 신고 대상. 상업적으로 제조·살균·발효해 미개봉 5kg 이하인 경우 검역 후 반입 가능.');
    if (hasRule(['plant_quarantine'])) W('warn', '쌀·곡물 — 식물 검역 신고', '곡물 등 가공하지 않은 식물류는 신고 후 식물 검역 대상입니다. 생과실·열매채소는 원칙적으로 반입 금지.');
    if (results.some((r) => ['cabin_liquid', 'kimchi_liquid'].includes(r.live.rule) && num(r.ml) !== null && num(r.ml) > 100)) W('warn', '기내 반입 100mL 초과 액체 — 위탁', '개별 용기 100mL 이하(용기 표기 기준)만 기내 가능, 1인 1L 투명 지퍼백 1개. 초과분은 위탁 수하물로.— 면세점 STEB 봉인백은 예외.');
    if (totals.anyVolumeMissing) W('info', '용량(mL)을 입력하세요', '주류·향수·화장품은 용량을 입력해야 2L·100mL·기내 100mL 한도를 정확히 판정합니다.');
    if (!totals.anyUsd) W('info', '가격($)을 입력하면 $800 면세 한도까지 판정', '기본 면세 $800은 해외취득가격 합계 기준입니다. GenRank.com API에는 가격이 없어 직접 입력이 필요합니다.');
    if (results.some((r) => r.live.verdict === 'PROHIBITED' || r.live.verdict === 'DECLARE')) {
      W('info', '공식 기준 확인', '최종 통관·검역 판단은 세관·검역관의 것입니다. 관세청 125 · 인천공항 세관 T1 032-722-4422 / T2 032-723-5119.');
    }

    let overall = 'PASS';
    results.forEach((r) => { if (SEV[r.live.verdict] > SEV[overall]) overall = r.live.verdict; });
    const counts = { PASS: 0, CAUTION: 0, DECLARE: 0, PROHIBITED: 0, NA: 0 };
    results.forEach((r) => { counts[r.live.verdict] = (counts[r.live.verdict] || 0) + 1; });

    return { results, totals, warnings, overall, counts };
  }

  function tagsHtml(tags) {
    return (tags || []).map((t) => {
      const cls = t.cls === 'info' ? '' : (t.cls === 'warn' ? 'warn' : (t.cls === 'bad' ? 'bad' : (t.cls === 'ok' ? 'ok' : '')));
      return `<span class="flag ${cls}">${esc(t.text)}</span>`;
    }).join('');
  }

  function gaugeHtml(title, valueText, ratio, note, extraClass = '') {
    const r = Math.max(0, ratio || 0);
    const w = Math.min(100, Math.round(r * 1000) / 10);
    const cls = r > 1 ? 'over' : (r >= 0.8 ? 'warn' : '');
    return `<div class="gauge ${extraClass}">
      <div class="gauge-head"><span>${title}</span><span class="gv ${r > 1 ? 'over' : ''}">${valueText}</span></div>
      <div class="gauge-bar"><i class="${cls}" style="width:${w}%"></i></div>
      <div class="gauge-note">${note}</div>
    </div>`;
  }

  function renderGauges(ev) {
    const t = ev.totals;
    let html = '<h3>면세 한도 게이지</h3>';
    html += gaugeHtml('기본 면세 $800', `$${fmt(Math.round(t.basicUsd))} / $800`, t.basicUsd / 800,
      '해외(국내외 면세점 포함) 취득 물품 합계 · 주류·향수·담배는 별도 면세');
    html += gaugeHtml('주류 2L · $400', `${fmt(t.alcoholMl)}mL / 2,000mL · $${fmt(t.alcoholUsd)} / $400`,
      Math.max(t.alcoholMl / 2000, t.alcoholUsd / 400),
      '총 2L·$400 이하(2025-03-21 병수 제한 폐지) · 만 19세 미만 면세 없음');
    html += gaugeHtml('향수 100mL', `${fmt(t.perfumeMl)}mL / 100mL`, t.perfumeMl / 100,
      '100mL(100g·3.4oz) 이하 별도 면세 · 초과 시 과세 + 기내 용기 100mL');
    html += gaugeHtml('담배 200개비', '0 / 200개비', 0,
      '궐련 200개비 · 엽궐련 50개비 · 전자담배 궐련형 200개비 · 니코틴용액 20mL(1% 미만) · 기타유형 110g · 그 밖의 담배 250g · 두 종류 이상은 한 종류만 면세 (GenRank 후보에 담배 카테고리 없음)', 'dim');
    html += gaugeHtml('보조배터리 2개 · 160Wh', `${t.powerCount}개 / 2개 · 최대 ${t.maxWh > 0 ? (Math.round(t.maxWh * 10) / 10) + 'Wh' : '—'}`,
      Math.max(t.powerCount / 2, t.maxWh / 160),
      '160Wh 이하 1인 2개 · 100Wh 초과는 항공사 승인 · 위탁 금지 · 기내 사용·충전 금지');
    $('#gauges').innerHTML = html;
  }

  function renderWarnings(ev) {
    const el = $('#warnings');
    let html = '<h3>주의 안내</h3>';
    if (!ev.results.length) {
      html += '<p class="warn-empty">담은 물품이 없습니다. ②에서 선물을 담거나 예시 시나리오를 불러오세요.</p>';
    } else if (!ev.warnings.length) {
      html += '<div class="warn-item ok"><strong>규정 경고 없음</strong>입력한 범위에서는 별도 주의 사항이 없습니다.</div>';
    } else {
      html += ev.warnings.map((w) => `<div class="warn-item ${w.level === 'bad' ? 'bad' : (w.level === 'info' ? 'info' : '')}"><strong>${esc(w.title)}</strong>${esc(w.text)}</div>`).join('');
    }
    el.innerHTML = html;
  }

  function renderInsightCard(ev) {
    const el = $('#insight-card');
    let html = '<h3>한·일·북미 AI 추천 차이</h3>';
    const keys = [...new Set(ev.results.map((r) => r.key))].slice(0, 1);
    if (keys.length) {
      const key = keys[0];
      const cat = CAT[key];
      html += `<p class="micro-note">${esc(cat.name_ko)} — 같은 카테고리, 3개국 AI의 상위 3</p><div class="cmp3">`;
      LANGS.forEach((L) => {
        const b = cat.byLang[L];
        const top = b ? b.items.slice(0, 3).map((i) => `<li title="${esc(i.name)}">${esc(i.name)}</li>`).join('') : '<li>—</li>';
        html += `<div><h4>${LANG_META[L].label}</h4><ol>${top}</ol></div>`;
      });
      html += '</div>';
    } else {
      html += '<p class="micro-note">물품을 담으면 그 카테고리의 3개국 AI 추천 상위 3을 나란히 비교해 드립니다.</p>';
    }
    const cg = DEST['places-travel-countries'] && DEST['places-travel-countries'].normalized;
    if (cg) {
      html += `<p class="note" style="margin-top:8px"><b>여행지(국가) 3개국 상위 10위 공통 ${cg.top10CommonCount}개</b> — ${cg.top10Common.map((x) => esc(x.label)).join(', ')} <span class="muted">(ISO 코드 정규화 · 상위 20위 공통 ${cg.top20CommonCount}개)</span></p>`;
    }
    if (state.destSelected && state.destSelected.key === 'places-travel-countries') {
      html += `<p class="note">선택한 여행지: <b>${esc(state.destSelected.name)}</b> (${LANG_META[state.destSelected.lang].label} ${state.destSelected.rank}위)</p>`;
    }
    el.innerHTML = html;
  }

  const BANNER_TEXT = {
    PROHIBITED: ['반입 불가 품목이 있습니다', '공항에서 압수·과태료 위험 — 지금 빼거나 성분을 확인하세요'],
    DECLARE: ['신고·과세 대상이 있습니다', '자진신고 시 관세 30% 경감(20만 원 한도) · 미신고 적발 시 40% 가산세'],
    CAUTION: ['주의·조건부', '배치(기내/위탁)·한도·성분을 확인하세요'],
    PASS: ['통과', '이대로 챙겨도 좋습니다 — 면세 $800 합산 금액을 확인하세요'],
  };
  const overallLabel = (v) => (VERDICT_META[v] ? VERDICT_META[v].label : v);

  function summaryHtml(ev) {
    const bannerText = BANNER_TEXT[ev.overall];
    let html = `<div class="verdict-banner v-${ev.overall}"><span>${bannerText[0]}</span><small>${bannerText[1]}</small></div>`;
    ['PROHIBITED', 'DECLARE', 'CAUTION', 'PASS'].forEach((v) => {
      if (!ev.counts[v]) return;
      html += `<span class="sum-stamp v-${v}"><b>${ev.counts[v]}</b>${VERDICT_META[v].stamp}</span>`;
    });
    return html;
  }

  /* ──────────────────────────────────────────────────────────
     대체품 제안 — 같은 카테고리의 통과 품목(없으면 같은 언어의 통과 추천 품목)
     판정 결과 옆에서 바로 "그럼 뭐를 사지?"에 답하고, 통과 품목을 한 번에 담는다.
     ────────────────────────────────────────────────────────── */
  /* ── 대체품 폴백 — 같은 카테고리에 통과 품목이 없을 때 같은 용도의 카테고리부터 살핀다 ── */
  const ALT_FALLBACK = {
    alcohol: ['products-food-souvenirs', 'products-food-snacks', 'products-food-chocolate', 'products-food-tea', 'products-food-coffee'],
    health: ['products-health-hangover', 'products-health-sports-nutrition', 'products-health-vitamins', 'products-food-snacks', 'products-food-souvenirs', 'products-food-chocolate'],
    beauty: ['products-beauty-lip', 'products-beauty-bath', 'products-beauty-devices', 'products-beauty-skincare', 'products-beauty-suncare', 'products-beauty-masks', 'products-beauty-serum', 'products-beauty-moisturizer', 'products-beauty-toner', 'products-beauty-haircare', 'products-beauty-inner'],
    food: ['products-food-souvenirs', 'products-food-snacks', 'products-food-chocolate', 'products-food-tea', 'products-food-coffee', 'products-food-instant', 'products-food-dairy', 'products-food-frozen'],
    electronics: ['products-electronics-power', 'products-electronics-audio', 'products-electronics-cameras', 'products-electronics-computers', 'products-electronics-phones', 'products-electronics-wearables', 'products-electronics-speakers', 'products-electronics-storage', 'products-electronics-drones'],
    other: ['products-fashion-bags', 'products-fashion-eyewear', 'products-fashion-jewelry', 'products-fashion-watches', 'products-fashion-luggage', 'products-sports-camping', 'products-baby-toys', 'products-baby-dolls'],
  };

  function alternativesFor(r) {
    const byRank = (a, b) => (a.item.rank || 99) - (b.item.rank || 99);
    const cat = CAT[r.key];
    const b = cat && cat.byLang && cat.byLang[r.lang];
    if (b && Array.isArray(b.items)) {
      const same = b.items
        .filter((x) => x.name !== r.name && x.verdict === 'PASS')
        .map((x) => ({ catKey: r.key, lang: r.lang, item: x }))
        .sort(byRank).slice(0, 3);
      if (same.length) {
        return { scope: 'same', label: CAT_LABEL[r.key] || cat.name_ko || r.key, alts: same };
      }
    }
    const order = ALT_FALLBACK[(cat && cat.group) || 'food'] || ALT_FALLBACK.food;
    const pick = [];
    for (const ck of order) {
      const c = CAT[ck];
      const lb = c && c.byLang && c.byLang[r.lang];
      if (!lb || !Array.isArray(lb.items)) continue;
      const pass = lb.items
        .filter((x) => x.verdict === 'PASS' && x.name !== r.name)
        .sort((x, y) => (x.rank || 99) - (y.rank || 99));
      if (pass.length) pick.push({ catKey: ck, lang: r.lang, item: pass[0] });
      if (pick.length >= 3) break;
    }
    if (pick.length) return { scope: 'cross', label: LANG_META[r.lang].label, alts: pick };
    return null;
  }

  function alternativesHtml(r) {
    const alt = alternativesFor(r);
    if (!alt) return '';
    const catLabel = CAT_LABEL[r.key] || (CAT[r.key] && CAT[r.key].name_ko) || r.key;
    const title = alt.scope === 'same'
      ? `대체품 — 같은 ‘${esc(catLabel)}’ 카테고리에서 통과한 품목`
      : `대체품 — ${esc(alt.label)} 추천 중 통과한 품목`;
    const lis = alt.alts.map((a) => {
      const x = a.item;
      const cname = CAT_LABEL[a.catKey] || (CAT[a.catKey] && CAT[a.catKey].name_ko) || a.catKey;
      const meta = alt.scope === 'same' ? `${LANG_META[a.lang].label} ${x.rank}위` : `${esc(cname)} ${x.rank}위`;
      return `<li><a href="${entityUrl(a.lang, x.slug)}" target="_blank" rel="noopener">${esc(x.name)}</a><span class="ci-alt-meta">${meta} · 통과</span><button class="ci-alt-add" type="button" data-add="1" data-add-key="${esc(a.catKey)}" data-add-lang="${esc(a.lang)}" data-add-name="${esc(x.name)}">＋ 담기</button></li>`;
    }).join('');
    return `<div class="ci-alts" data-role="alts"><p class="ci-alts-title">${title} <a href="${catUrl(r.lang, r.key)}" target="_blank" rel="noopener">GenRank.com ‘${esc(catLabel)}’ 순위 전체 ↗</a></p><ul>${lis}</ul></div>`;
  }

  function renderVerdict(ev) {
    const empty = $('#verdict-empty');
    const items = $('#verdict-items');
    const sum = $('#verdict-summary');

    if (!state.cart.length) {
      empty.hidden = false;
      items.innerHTML = '';
      sum.innerHTML = '';
      renderGauges(ev);
      renderWarnings(ev);
      renderInsightCard(ev);
      renderMobileBar();
      return;
    }
    empty.hidden = true;
    sum.innerHTML = summaryHtml(ev);

    items.innerHTML = ev.results.map((r) => {
      const volInput = VOLUME_RULES.has(r.rule)
        ? `<label>용량(mL/개)<input type="number" min="0" step="1" inputmode="numeric" data-uid="${r.uid}" data-field="ml" value="${esc(r.ml ?? '')}" placeholder="예: 750"></label>` : '';
      const mahInput = POWER_RULES.has(r.rule) && r.rule !== 'power_station'
        ? `<label>mAh<input type="number" min="0" step="100" inputmode="numeric" data-uid="${r.uid}" data-field="mah" value="${esc(r.mah ?? '')}" placeholder="예: 20000"></label>` : '';
      return `<article class="cart-item v-${r.live.verdict}" data-uid="${r.uid}">
        <div class="ci-top">
          <span class="ci-rank">#${r.rank} · ${esc(CAT_LABEL[r.key] || r.key)} · ${LANG_META[r.lang].label}</span>
          <span class="verdict-badge v-${r.live.verdict}">${esc(VERDICT_META[r.live.verdict].label)}</span>
          <button class="ci-remove" type="button" data-remove="${r.uid}" aria-label="${esc(r.name)} 빼기">×</button>
        </div>
        <h4 class="ci-name"><a href="${entityUrl(r.lang, r.slug)}" target="_blank" rel="noopener" style="color:inherit;text-decoration:none">${esc(r.name)}</a></h4>
        <div class="ci-controls">
          <label>수량<input type="number" min="1" max="99" step="1" inputmode="numeric" data-uid="${r.uid}" data-field="qty" value="${esc(r.qty)}"></label>
          ${volInput}${mahInput}
          <label>가격($/개)<input type="number" min="0" step="1" inputmode="numeric" data-uid="${r.uid}" data-field="usd" value="${esc(r.usd ?? '')}" placeholder="예: 120"></label>
        </div>
        <p class="ci-reason" data-role="reason">${esc(r.live.label)} — ${esc(r.live.reason)}</p>
        <div class="ci-flags" data-role="flags">${tagsHtml(r.live.tags)}</div>
        ${alternativesHtml(r)}
      </article>`;
    }).join('');

    renderGauges(ev);
    renderWarnings(ev);
    renderInsightCard(ev);
    renderMobileBar();
  }

  /* ──────────────────────────────────────────────────────────
     실시간 즉시 판정 카드 (히어로)
     ────────────────────────────────────────────────────────── */
  function renderInstantCard(ev) {
    const el = $('#instant-card'); if (!el) return;
    const dd = ddayInfo();
    const has = state.cart.length > 0;
    el.className = 'instant-card' + (has ? ' ic-has v-' + ev.overall : '');
    const head = `<div class="ic-head"><span class="ic-tag">실시간 즉시 판정 카드</span><span class="ic-dday" id="instant-dday">${esc(dd.short)}</span></div>`;
    if (!has) {
      el.innerHTML = head + `<div class="ic-empty">
        <p class="stamp-empty">EMPTY BAG</p>
        <h3>검색하거나 프리셋을 누르면 바로 판정합니다</h3>
        <p>‘도쿄 3박4일 쇼핑백’을 누르면 담기·판정·게이지가 1초 만에 갱신됩니다.</p>
        <p class="micro-note">담은 캐리어는 <a href="#locker">내 캐리어 보관함</a>에 자동 저장됩니다.</p>
      </div>`;
      return;
    }
    const bannerText = BANNER_TEXT[ev.overall];
    const stamps = ['PROHIBITED', 'DECLARE', 'CAUTION', 'PASS'].filter((v) => ev.counts[v])
      .map((v) => `<span class="sum-stamp v-${v}"><b>${ev.counts[v]}</b>${VERDICT_META[v].stamp}</span>`).join('');
    const items = ev.results.slice(0, 4).map((r) =>
      `<li><span class="verdict-badge v-${r.live.verdict}">${esc(VERDICT_META[r.live.verdict].stamp)}</span><span class="ic-iname" title="${esc(r.name)}">${esc(r.name)}</span><span class="ic-iqty">×${r.qty}</span></li>`
    ).join('');
    const more = ev.results.length > 4 ? `<li class="ic-more">외 ${ev.results.length - 4}개 품목…</li>` : '';
    const t = ev.totals;
    const mg = (label, val, ratio) => {
      const cls = ratio > 1 ? 'over' : (ratio >= 0.8 ? 'warn' : '');
      return `<div class="ic-mg ${cls}"><small>${label}</small><b>${val}</b><i><em style="width:${Math.min(100, Math.round((ratio || 0) * 100))}%"></em></i></div>`;
    };
    const gauges = [
      mg('기본 $800', `$${fmt(Math.round(t.basicUsd))}`, t.basicUsd / 800),
      mg('주류 2L', `${fmt(t.alcoholMl)}mL`, t.alcoholMl / 2000),
      mg('향수 100mL', `${fmt(t.perfumeMl)}mL`, t.perfumeMl / 100),
      mg('보조배터리', `${t.powerCount}개`, t.powerCount / 2),
    ].join('');
    const warns = ev.warnings.filter((w) => w.level !== 'info').slice(0, 2).map((w) => `<li class="${w.level === 'bad' ? 'bad' : ''}"><b>${esc(w.title)}</b></li>`).join('');
    el.innerHTML = head +
      `<div class="ic-bag-name">${esc(state.bagName || '내 캐리어')}<small>품목 ${fmt(countItems(state.cart))}개 · ${esc(dd.short)}</small></div>
       <div class="ic-banner v-${ev.overall}"><span>${bannerText[0]}</span><small>${bannerText[1]}</small></div>
       <div class="ic-stamps">${stamps}</div>
       <ul class="ic-items">${items}${more}</ul>
       <div class="ic-mini-gauges">${gauges}</div>
       ${warns ? `<ul class="ic-warns">${warns}</ul>` : ''}
       <div class="ic-actions">
         <a class="btn btn-small btn-ink" href="#verdict">③ 판정 상세 보기 ↓</a>
         <button class="btn btn-small btn-paper" type="button" id="ic-share-btn">공유 링크 복사</button>
       </div>`;
  }

  function updateVerdictOutputs() {
    const ev = classifyCart();
    ev.results.forEach((r) => {
      const el = document.querySelector(`.cart-item[data-uid="${r.uid}"]`);
      if (!el) return;
      el.className = `cart-item v-${r.live.verdict}`;
      const badge = el.querySelector('.verdict-badge');
      if (badge) { badge.className = `verdict-badge v-${r.live.verdict}`; badge.textContent = VERDICT_META[r.live.verdict].label; }
      const reason = el.querySelector('[data-role="reason"]');
      if (reason) reason.textContent = `${r.live.label} — ${r.live.reason}`;
      const flags = el.querySelector('[data-role="flags"]');
      if (flags) flags.innerHTML = tagsHtml(r.live.tags);
    });
    if (state.cart.length) $('#verdict-summary').innerHTML = summaryHtml(ev);
    renderGauges(ev);
    renderWarnings(ev);
    renderInsightCard(ev);
    renderInstantCard(ev);
    renderChecklist(ev);
    renderCalc(ev);
    renderShare();
    renderDeclaration(ev);
    renderPrintSheet(ev);
    renderMobileBar();
    recordHistory(ev);
    renderLocker();
  }

  function renderMobileBar() {
    const count = countItems(state.cart);
    const el = $('#mobile-count'); if (el) el.textContent = String(count);
  }

  function refreshAfterCartChange() {
    saveState();
    renderGift();
    refreshDerived();
    renderSearch();
    renderLocker();
    syncUrl();
  }

  function refreshDerived() {
    const ev = classifyCart();
    renderVerdict(ev);
    renderInstantCard(ev);
    renderChecklist(ev);
    renderCalc(ev);
    renderShare();
    renderDeclaration(ev);
    renderPrintSheet(ev);
    recordHistory(ev);
    return ev;
  }

  /* ──────────────────────────────────────────────────────────
     내 캐리어 보관함 — D-Day · 보관한 캐리어 · 최근 판정 기록
     ────────────────────────────────────────────────────────── */
  function todayLocal() { const d = new Date(); return new Date(d.getFullYear(), d.getMonth(), d.getDate()); }
  function parseYmd(s) {
    const m = /^(\d{4})-(\d{2})-(\d{2})$/.exec(s || '');
    if (!m) return null;
    const d = new Date(+m[1], +m[2] - 1, +m[3]);
    return isNaN(d) ? null : d;
  }
  function ddayInfo() {
    const t = todayLocal();
    const out = parseYmd(state.locker.trip.outbound);
    const inb = parseYmd(state.locker.trip.inbound);
    const diff = (a, b) => Math.round((a - b) / 86400000);
    const parts = [];
    let short = '';
    if (out) {
      const d = diff(out, t);
      if (d > 0) { parts.push(`출국까지 D-${d}`); short = `출국 D-${d}`; }
      else if (d === 0) { parts.push('오늘 출국!'); short = '출국 D-DAY'; }
      else parts.push(`출국 D+${-d}`);
    }
    if (inb) {
      const d = diff(inb, t);
      if (d > 0) { parts.push(`귀국까지 D-${d}`); if (!short) short = `귀국 D-${d}`; }
      else if (d === 0) { parts.push('오늘 귀국!'); if (!short) short = '귀국 D-DAY'; }
      else parts.push(`귀국 D+${-d}`);
    }
    return { parts, short: short || 'D-Day 미설정', out, inb };
  }
  function todayStr() { const d = todayLocal(); return `${d.getFullYear()}-${pad2(d.getMonth() + 1)}-${pad2(d.getDate())}`; }

  function recordHistory(ev) {
    if (!state.cart.length) { lastHistItemSig = ''; return; }
    const itemSig = state.cart.map((c) => `${c.key}|${c.lang}|${c.name}|${c.qty}|${c.ml}|${c.mah}|${c.usd}`).join('~');
    const sig = ev.overall + '|' + JSON.stringify(ev.counts) + '|' + itemSig;
    const l = state.locker;
    const now = Date.now();
    const names = state.cart.map((c) => c.name);
    const last = l.history[0];
    if (last && last.sig === sig) return;
    // 같은 품목 구성이 30초 안에 다시 바뀐 것이면(수량·금액 입력 중) 새 기록 대신 최신 상태로 갱신
    if (last && last.itemSig === itemSig && (now - new Date(last.at).getTime()) < 30000) {
      l.history[0] = { at: new Date(now).toISOString(), sig, itemSig, overall: ev.overall, counts: ev.counts, n: names.length, names: names.slice(0, 3), bag: encodeBag() };
    } else {
      l.history = l.history.filter((h) => h.sig !== sig);
      l.history.unshift({ at: new Date(now).toISOString(), sig, itemSig, overall: ev.overall, counts: ev.counts, n: names.length, names: names.slice(0, 3), bag: encodeBag() });
      if (l.history.length > 8) l.history.length = 8;
    }
    lastHistItemSig = itemSig;
    saveLocker();
    renderLocker();
  }

  function saveLockerBag(name, silent = false) {
    if (!state.cart.length) { if (!silent) toast('캐리어가 비어 있어 저장할 수 없습니다.'); return false; }
    const nm = String(name || '').trim() || state.bagName || (state.destSelected ? `${state.destSelected.name} 캐리어` : '내 캐리어');
    const ev = classifyCart();
    const l = state.locker;
    const entry = {
      id: 'b' + Date.now().toString(36) + Math.random().toString(36).slice(2, 5),
      name: nm, savedAt: new Date().toISOString(), count: countItems(state.cart), overall: ev.overall, bag: encodeBag(),
    };
    l.bags = (l.bags || []).filter((b) => b.name !== nm);
    l.bags.unshift(entry);
    if (l.bags.length > 8) l.bags.length = 8;
    state.bagName = nm;
    saveLocker(); saveState();
    renderLocker(); renderInstantCard(ev); renderShare();
    if (!silent) toast(`보관함에 저장했습니다: ${nm}`);
    return true;
  }

  function loadLockerBag(id) {
    const b = (state.locker.bags || []).find((x) => x.id === id);
    if (!b) return;
    const obj = decodeBag(b.bag);
    if (!obj) { toast('저장된 캐리어를 읽지 못했습니다.'); return; }
    applyBag(obj);
    state.bagName = b.name;
    saveState();
    renderAll();
    syncUrl();
    toast(`보관한 캐리어를 불러왔습니다: ${b.name}`);
  }

  function deleteLockerBag(id) {
    state.locker.bags = (state.locker.bags || []).filter((b) => b.id !== id);
    saveLocker(); renderLocker();
  }

  function restoreHistory(i) {
    const h = (state.locker.history || [])[i];
    if (!h) return;
    const obj = decodeBag(h.bag);
    if (!obj) { toast('판정 기록을 읽지 못했습니다.'); return; }
    applyBag(obj);
    saveState();
    renderAll();
    syncUrl();
    toast('최근 판정 기록을 되돌렸습니다.');
  }

  function renderLocker() {
    const outEl = $('#locker-outbound'), inEl = $('#locker-inbound');
    if (outEl) outEl.value = state.locker.trip.outbound || '';
    if (inEl) inEl.value = state.locker.trip.inbound || '';
    const dd = ddayInfo();
    const ddEl = $('#locker-dday');
    if (ddEl) {
      ddEl.innerHTML = dd.parts.length
        ? `<b>${esc(dd.parts.join(' · '))}</b><span>오늘 ${todayStr()} 기준 (Asia/Seoul)</span>`
        : '출국일·귀국일을 입력하면 D-Day를 셉니다.';
    }
    const badge = $('#locker-badge');
    if (badge) badge.textContent = `${countItems(state.cart)}개`;

    const bags = state.locker.bags || [];
    const cnt = $('#locker-count'); if (cnt) cnt.textContent = `${bags.length}개`;
    const bagsEl = $('#locker-bags');
    if (bagsEl) {
      bagsEl.innerHTML = bags.length ? bags.map((b) => `<li class="locker-bag">
        <div><strong>${esc(b.name)}</strong><small>${esc(String(b.savedAt || '').slice(0, 16).replace('T', ' '))} · 품목 ${fmt(b.count || 0)}개 · ${esc(overallLabel(b.overall))}</small></div>
        <div class="lb-actions"><button class="btn btn-small btn-paper" type="button" data-locker-load="${esc(b.id)}">불러오기</button><button class="chip" type="button" data-locker-del="${esc(b.id)}" aria-label="${esc(b.name)} 삭제">삭제</button></div>
      </li>`).join('') : '<li class="locker-empty">아직 보관한 캐리어가 없습니다. 프리셋을 누르거나 위에서 담은 뒤 ‘현재 캐리어 저장’을 누르세요.</li>';
    }

    const hist = state.locker.history || [];
    const histEl = $('#locker-history');
    if (histEl) {
      histEl.innerHTML = hist.length ? hist.map((h, i) => `<li><button class="hist-item" type="button" data-hist-index="${i}" title="이 판정 상태로 되돌리기">
        <span class="hist-time">${esc(hhmm(h.at))}</span>
        <span class="hist-stamp v-${esc(h.overall)}">${esc(VERDICT_META[h.overall] ? VERDICT_META[h.overall].stamp : '')}</span>
        <span class="hist-text">${esc((h.names || []).join(' · '))}${(h.n || 0) > (h.names || []).length ? ` 외 ${(h.n || 0) - (h.names || []).length}` : ''}</span>
      </button></li>`).join('') : '<li class="locker-empty">캐리어에 품목을 담으면 판정 기록이 자동으로 쌓입니다.</li>';
    }
  }

  /* ──────────────────────────────────────────────────────────
     차별화 섹션 — 3개국 AI 추천 전수 교차 분석
     ────────────────────────────────────────────────────────── */
  function renderDiff() {
    const cat = CAT['products-beauty-fragrance'];
    const el = $('#diff-same-cat');
    if (el && cat) {
      const cols = LANGS.map((L) => {
        const b = cat.byLang[L];
        const top = b ? b.items.slice(0, 3) : [];
        return `<div><h4>${LANG_META[L].label} 1~3위</h4><ol>${top.map((i) => `<li title="${esc(i.name)}">${esc(i.name)}</li>`).join('')}</ol></div>`;
      }).join('');
      el.innerHTML = `<p class="micro-note">예: ‘향수’ 카테고리 — 3개국 AI의 1위가 모두 다릅니다.</p><div class="cmp3">${cols}</div>`;
    }
    const dg = DEST['places-travel-countries'] && DEST['places-travel-countries'].normalized;
    const cc = $('#diff-common-countries');
    if (cc && dg) {
      cc.innerHTML = `3개국 상위 10위 공통 국가 <b>${dg.top10CommonCount}개</b>(${dg.top10Common.map((x) => esc(x.label)).join(' · ')}) · 상위 20위 공통 <b>${dg.top20CommonCount}개</b>(${dg.top20Common.map((x) => esc(x.label)).join(' · ')}). <a href="/compare/">교차 비교 전체 보기 →</a>`;
    }
    const p = SIM.summary.products;
    const placements = SIM.summary.placements || {};
    const cabin = placements['기내(위탁불가)'] || 0;
    const power = CAT['products-electronics-power'] && CAT['products-electronics-power'].combined;
    const loss = [
      `위탁 금지(기내 전용) <b>${fmt(cabin)}개</b> — 보조배터리·보조배터리형 기기를 캐리어(위탁)에 넣으면 탑승 전 꺼내야 합니다.`,
      `반입 불가·성분 제한 <b>${fmt(p.hard)}개</b> — 검역 반입금지(육포·소시지·생과일)는 최고 1,000만 원 과태료, 성분 제한 의약품은 통관 보류·반송.`,
      power ? `160Wh 초과 파워스테이션 <b>${fmt(power.hard)}/${fmt(power.rated)}(${pct(power.hardRate)})</b> — 보조배터리·충전기 카테고리에서 기내·위탁 모두 반입 불가.` : '',
      `주류 2L·$400 초과 또는 향수 100mL 초과 — 신고·과세 대상이고, 미신고 적발 시 40% 가산세.`,
    ].filter(Boolean);
    const lossEl = $('#diff-loss'); if (lossEl) lossEl.innerHTML = loss.map((x) => `<li>${x}</li>`).join('');
    const facts = [
      `GenRank.com API v2 응답 176건 · <b>3,519개 항목</b>(3개국 Top20)`,
      `제품 53개 카테고리에서 판매처·인증기관·브랜드 단독을 뺀 <b>${fmt(p.rated)}개</b> 품목 판정`,
      `세관·검역 확인 대상 <b>${fmt(p.collision)}개(${pct(p.collisionRate)})</b> · 반입금지·성분 제한 <b>${fmt(p.hard)}개</b> · 위탁 금지 <b>${fmt(cabin)}개</b>`,
      `여행지 10개 카테고리 3개국 비교 — 국가 Top10 공통 <b>4개</b> · Top20 공통 <b>8개</b>`,
      `전원 통과(접촉 0%) 카테고리 <b>${SIM.excludedAllPass.length}개</b>는 메인에서 제외`,
    ];
    const factsEl = $('#diff-facts'); if (factsEl) factsEl.innerHTML = facts.map((x) => `<li>${x}</li>`).join('');
  }

  /* ──────────────────────────────────────────────────────────
     ① 체크리스트 (기내 / 위탁 / 두고가기) + 인쇄 시트
     ────────────────────────────────────────────────────────── */
  function checklistGroups(ev) {
    const cabin = [], check = [], leave = [];
    ev.results.forEach((r) => {
      const live = r.live;
      if (live.verdict === 'PROHIBITED' || LEAVE_RULES.has(live.rule)) leave.push(r);
      else if (live.placement === '기내(위탁불가)' || live.placement === '기내') cabin.push(r);
      else check.push(r);
    });
    return { cabin, check, leave };
  }

  function chkItemHtml(r) {
    const uid = r.uid;
    const checked = !!state.checks[uid];
    const tag = r.live.verdict === 'PROHIBITED' || LEAVE_RULES.has(r.live.rule) ? (VERDICT_META[r.live.verdict] || VERDICT_META.CAUTION).stamp
      : (PLACEMENT_LABEL[r.live.placement || ''] || '기내·위탁 가능');
    return `<li class="chk-item ${checked ? 'is-done' : ''}" data-chk-row="${uid}">
      <label><input type="checkbox" data-chk="${uid}" ${checked ? 'checked' : ''}>
        <span class="chk-name">${esc(r.name)}</span><span class="chk-qty">×${r.qty}</span></label>
      <div class="micro-note" style="margin-left:21px">${esc(tag)}</div>
    </li>`;
  }

  function renderChecklist(ev) {
    const grid = $('#checklist'); if (!grid) return;
    const groups = checklistGroups(ev);
    const total = ev.results.length;
    const done = ev.results.filter((r) => state.checks[r.uid]).length;
    const prog = $('#chk-progress'); if (prog) prog.textContent = `${done}/${total} 체크`;
    if (!total) {
      grid.innerHTML = '<p class="chk-empty">캐리어에 품목을 담으면 <strong>기내 가방</strong> / <strong>위탁 캐리어</strong> / <strong>두고가기·확인</strong>으로 자동 분리됩니다.</p>';
      return;
    }
    const col = (cls, title, hint, list, empty) => `<div class="chk-col ${cls}">
      <h4>${title}<span class="chk-n">${list.length}</span></h4>
      <p class="chk-hint">${hint}</p>
      ${list.length ? `<ul class="chk-list">${list.map(chkItemHtml).join('')}</ul>` : `<p class="chk-empty">${empty}</p>`}
    </div>`;
    grid.innerHTML =
      col('chk-cabin', '① 기내 가방', '기내 전용·위탁 불가 (보조배터리 등)', groups.cabin, '기내 전용 품목이 없습니다.') +
      col('chk-check', '② 위탁 캐리어', '위탁(캐리어) · 기내·위탁 모두 가능', groups.check, '위탁할 품목이 없습니다.') +
      col('chk-leave', '③ 두고가기·확인', '반입 불가·검역 반입금지·성분 확인', groups.leave, '두고갈 품목이 없습니다.');
  }

  function renderPrintSheet(ev) {
    const el = $('#print-sheet'); if (!el) return;
    const dd = ddayInfo();
    const groups = checklistGroups(ev);
    const psItem = (r) => `<li><span class="ps-box ${state.checks[r.uid] ? 'on' : ''}"></span>${esc(r.name)} ×${r.qty} <span style="color:#555">— ${esc(r.live.verdict === 'PROHIBITED' || LEAVE_RULES.has(r.live.rule) ? (VERDICT_META[r.live.verdict] || {}).label || '' : (PLACEMENT_LABEL[r.live.placement || ''] || '기내·위탁 가능'))}</span></li>`;
    const col = (title, list, empty) => `<div class="ps-col"><h2>${title} (${list.length})</h2>${list.length ? `<ul>${list.map(psItem).join('')}</ul>` : `<div style="font-size:9pt;color:#555">${empty}</div>`}</div>`;
    const stamps = ['PROHIBITED', 'DECLARE', 'CAUTION', 'PASS'].filter((v) => ev.counts[v]).map((v) => `${VERDICT_META[v].stamp} ${ev.counts[v]}`).join(' · ') || '품목 없음';
    const warns = ev.warnings.filter((w) => w.level !== 'info').map((w) => `<li><b>${esc(w.title)}</b> — ${esc(w.text)}</li>`).join('');
    const declareItems = ev.results.filter((r) => r.live.verdict === 'DECLARE' || r.live.verdict === 'PROHIBITED')
      .map((r) => `<li>${esc(r.name)} ×${r.qty} — ${esc(r.live.label)}</li>`).join('');
    el.innerHTML = `<h1>귀국 캐리어 체크리스트 — ${esc(state.bagName || '내 캐리어')}</h1>
      <div class="ps-meta">생성 ${nowStamp()} · 여행 D-Day: ${esc(dd.parts.join(' · ') || '미설정')} (출국 ${esc(state.locker.trip.outbound || '-')} / 귀국 ${esc(state.locker.trip.inbound || '-')}) · 데이터 출처: GenRank.com · 규정 확인 2026-12-24</div>
      ${state.cart.length ? `
      <div class="ps-banner">${esc(BANNER_TEXT[ev.overall][0])} — ${esc(BANNER_TEXT[ev.overall][1])}</div>
      <div class="ps-stamps">품목 ${fmt(countItems(state.cart))}개 · ${esc(stamps)}</div>
      <div class="ps-cols">
        ${col('기내 가방', groups.cabin, '기내 전용 품목 없음')}
        ${col('위탁 캐리어', groups.check, '위탁 품목 없음')}
        ${col('두고가기·확인', groups.leave, '두고갈 품목 없음')}
      </div>
      ${warns ? `<h3>주의 안내</h3><ul class="ps-list">${warns}</ul>` : ''}
      ${declareItems ? `<h3>세관 자진신고서 요약 (신고·과세 · 반입 불가)</h3><ul class="ps-list">${declareItems}</ul><div class="ps-checkline">자진신고 시 관세 30% 경감(20만 원 한도) · 미신고 적발 시 40% 가산세.</div>` : ''}` : `
      <div class="ps-banner">캐리어가 비어 있습니다 — 검색·프리셋으로 품목을 담은 뒤 인쇄하세요.</div>`}
      <div class="ps-foot">관세청 125 · 인천공항 세관 T1 032-722-4422 / T2 032-723-5119 · 농림축산검역본부 qia.go.kr · 인천공항본부세관 · 데이터 출처: GenRank.com (한국 2026-12-20 · 일본·북미 2026-11-29, 동일 시점 비교 아님). 참고용 판정이며 최종 통관·검역 판단은 세관·검역관의 것입니다.</div>`;
  }

  /* ──────────────────────────────────────────────────────────
     ② 면세 한도 잔액 계산기
     ────────────────────────────────────────────────────────── */
  function kindLabel(kind) { const k = CALC_KINDS.find((x) => x.v === kind); return k ? k.label : kind; }

  function computeCalc(ev) {
    const t = ev.totals;
    const used = {
      basicUsd: t.basicUsd, alcoholMl: t.alcoholMl, alcoholUsd: t.alcoholUsd,
      perfumeMl: t.perfumeMl, tobacco: 0, medBottles: t.medicineBottles + t.supplementBottles,
    };
    state.calcExtra.forEach((e) => {
      const q = Math.max(1, parseInt(e.qty, 10) || 1);
      const usd = num(e.usd) || 0, ml = num(e.ml) || 0;
      if (e.kind === 'basic') used.basicUsd += usd * q;
      else if (e.kind === 'alcohol') { used.alcoholMl += ml * q; used.alcoholUsd += usd * q; }
      else if (e.kind === 'perfume') used.perfumeMl += ml * q;
      else if (e.kind === 'tobacco') used.tobacco += q;
      else if (e.kind === 'medicine') used.medBottles += q;
    });
    return used;
  }

  function calcRowHtml(label, ratio, over, valueText, note) {
    const cls = over ? 'over' : (ratio >= 0.8 ? 'warn' : '');
    return `<div class="calc-row ${cls}">
      <div class="calc-head"><span>${esc(label)}</span><span class="cv">${esc(valueText)}</span></div>
      <div class="calc-bar"><i class="${cls}" style="width:${Math.min(100, Math.round(Math.max(0, ratio) * 100))}%"></i></div>
      <div class="calc-note">${esc(note)}</div>
    </div>`;
  }

  function renderCalcRows(ev) {
    const el = $('#calc-rows'); if (!el) return;
    const u = computeCalc(ev);
    const rows = [];
    // 기본 $800
    const bOver = u.basicUsd > 800, bRatio = u.basicUsd / 800;
    rows.push(calcRowHtml('기본 면세 $800', bRatio, bOver,
      bOver ? `초과 $${fmt(Math.round(u.basicUsd - 800))}` : `남은 $${fmt(Math.round(800 - u.basicUsd))}`,
      `사용 $${fmt(Math.round(u.basicUsd))} / $800 · 해외취득가격 합계 · 주류·향수·담배·의약품은 별도 면세`));
    // 주류 2L · $400
    const aOver = u.alcoholMl > 2000 || u.alcoholUsd > 400;
    const aRatio = Math.max(u.alcoholMl / 2000, u.alcoholUsd / 400);
    const overTxt = `${u.alcoholMl > 2000 ? fmt(u.alcoholMl - 2000) + 'mL ' : ''}${u.alcoholUsd > 400 ? '$' + fmt(Math.round(u.alcoholUsd - 400)) : ''}`.trim();
    rows.push(calcRowHtml('주류 2L · $400', aRatio, aOver,
      aOver ? `초과 ${overTxt}` : `남은 ${fmt(2000 - u.alcoholMl)}mL · $${fmt(Math.round(400 - u.alcoholUsd))}`,
      `사용 ${fmt(u.alcoholMl)}mL · $${fmt(Math.round(u.alcoholUsd))} / 2L·$400 (2025-03-21 병수 제한 폐지)`));
    // 향수 100mL
    const pOver = u.perfumeMl > 100, pRatio = u.perfumeMl / 100;
    rows.push(calcRowHtml('향수 100mL', pRatio, pOver,
      pOver ? `초과 ${fmt(u.perfumeMl - 100)}mL` : `남은 ${fmt(100 - u.perfumeMl)}mL`,
      `사용 ${fmt(u.perfumeMl)}mL / 100mL · 초과 시 전체 가격 과세`));
    // 담배 200개비
    const tOver = u.tobacco > 200, tRatio = u.tobacco / 200;
    rows.push(calcRowHtml('담배 200개비', tRatio, tOver,
      tOver ? `초과 ${fmt(u.tobacco - 200)}개비` : `남은 ${fmt(200 - u.tobacco)}개비`,
      `사용 ${fmt(u.tobacco)}개비 / 200개비 (궐련 기준) · 전자담배 궐련형 200개비·니코틴용액 20mL·기타유형 110g`));
    // 의약품·건기식 6병
    const mOver = u.medBottles > 6, mRatio = u.medBottles / 6;
    rows.push(calcRowHtml('의약품·건기식 6병', mRatio, mOver,
      mOver ? `초과 ${fmt(u.medBottles - 6)}병` : `남은 ${fmt(6 - u.medBottles)}병`,
      `사용 ${fmt(u.medBottles)}병 / 6병 · 초과 시 3개월 복용량 확인`));
    el.innerHTML = rows.join('');
  }

  function renderCalcExtra() {
    const el = $('#calc-extra'); if (!el) return;
    el.innerHTML = state.calcExtra.length ? state.calcExtra.map((e) => `<li data-calc-id="${esc(e.id)}">
      <span class="ce-name">${esc(e.name)}</span><span class="ce-kind">${esc(kindLabel(e.kind))}</span>
      <input type="number" min="1" step="1" inputmode="numeric" data-calc-qty="${esc(e.id)}" value="${esc(e.qty)}" aria-label="${esc(e.name)} 수량" />
      <button class="ce-x" type="button" data-calc-remove="${esc(e.id)}" aria-label="${esc(e.name)} 빼기">×</button>
    </li>`).join('') : '<li class="locker-empty">추가한 품목이 없습니다. 캐리어 합계만으로 남은 한도를 계산합니다.</li>';
  }

  function renderCalc(ev) {
    renderCalcRows(ev);
    renderCalcExtra();
  }

  /* ──────────────────────────────────────────────────────────
     ③ 공유 링크 (?bag=)
     ────────────────────────────────────────────────────────── */
  function b64UrlEncode(str) {
    const bytes = new TextEncoder().encode(str);
    let bin = '';
    bytes.forEach((b) => { bin += String.fromCharCode(b); });
    return btoa(bin).replace(/\+/g, '-').replace(/\//g, '_').replace(/=+$/, '');
  }
  function b64UrlDecode(str) {
    let s = String(str).replace(/-/g, '+').replace(/_/g, '/');
    while (s.length % 4) s += '=';
    const bin = atob(s);
    const bytes = Uint8Array.from(bin, (ch) => ch.charCodeAt(0));
    return new TextDecoder().decode(bytes);
  }

  function encodeBag() {
    const d = state.destSelected
      ? [state.destSelected.key, state.destSelected.name, state.destSelected.lang, state.destSelected.rank, state.destSelected.score, state.destSelected.slug || '', state.destSelected.weekStart || '', state.destSelected.code || '']
      : null;
    const payload = {
      v: 2,
      n: state.bagName || '',
      d,
      g: [state.giftLang, state.giftCategory],
      t: [state.locker.trip.outbound || '', state.locker.trip.inbound || ''],
      c: state.cart.map((c) => [c.key, c.lang, c.name, c.qty, c.ml, c.mah, c.usd]),
      x: state.calcExtra.map((e) => [e.name, e.kind, e.usd, e.ml, e.qty]),
    };
    return b64UrlEncode(JSON.stringify(payload));
  }

  function decodeBag(str) {
    try {
      const obj = JSON.parse(b64UrlDecode(str));
      if (!obj || obj.v !== 2 || !Array.isArray(obj.c)) return null;
      return obj;
    } catch (e) { return null; }
  }

  function applyBag(obj) {
    if (!obj || !Array.isArray(obj.c)) return false;
    let skipped = 0;
    state.cart = [];
    obj.c.forEach((row) => {
      if (!Array.isArray(row) || row.length < 3) { skipped++; return; }
      const [key, lang, name, qty, ml, mah, usd] = row;
      const cat = CAT[key];
      const b = cat && cat.byLang[lang];
      const it = b && b.items.find((x) => x.name === name);
      if (!it) { skipped++; return; }
      addToCart(key, lang, it, { qty: qty ?? 1, ml: ml ?? '', mah: mah ?? '', usd: usd ?? '', fresh: true });
    });
    if (Array.isArray(obj.g) && obj.g.length === 2) {
      if (LANG_META[obj.g[0]]) state.giftLang = obj.g[0];
      if (CAT[obj.g[1]] && CAT[obj.g[1]].profile !== 'destination') state.giftCategory = obj.g[1];
    }
    if (Array.isArray(obj.d) && CAT[obj.d[0]]) {
      const [key, name, lang, rank, score, slug, weekStart, code] = obj.d;
      state.destSelected = { key, name, lang, rank, score, slug: slug || '', weekStart: weekStart || '', code: code || null };
    } else if (obj.d === null) {
      state.destSelected = null;
    }
    if (Array.isArray(obj.t) && obj.t.length === 2) {
      // 빈 날짜는 기존 D-Day를 지우지 않는다(오래된 판정 기록 복원 시 여행일 유지)
      if (parseYmd(obj.t[0])) state.locker.trip.outbound = obj.t[0];
      if (parseYmd(obj.t[1])) state.locker.trip.inbound = obj.t[1];
      saveLocker();
    }
    if (Array.isArray(obj.x)) {
      state.calcExtra = obj.x.filter(Array.isArray).map((r, i) => ({
        id: 'x' + i + '-' + Date.now().toString(36),
        name: String(r[0] || '품목').slice(0, 40),
        kind: CALC_KINDS.some((k) => k.v === r[1]) ? r[1] : 'basic',
        usd: r[2] ?? '', ml: r[3] ?? '', qty: r[4] ?? 1,
      }));
      saveCalc();
    }
    state.bagName = typeof obj.n === 'string' ? obj.n : '';
    if (state.bagName) state.giftLang = state.giftLang || 'ko';
    ensureGiftCategoryAvailable();
    if (skipped) showNotice(`공유 링크의 품목 ${skipped}개를 현재 데이터에서 찾지 못해 건너뛰었습니다.`);
    saveState();
    return true;
  }

  function buildShareUrl() {
    const p = new URLSearchParams();
    if (state.giftLang && state.giftLang !== 'ko') p.set('country', state.giftLang);
    if (state.giftCategory && state.giftCategory !== 'products-health-otc') p.set('cat', state.giftCategory);
    p.set('bag', encodeBag());
    return location.origin + location.pathname + '?' + p.toString();
  }

  function renderShare() {
    const inp = $('#share-url'); if (!inp) return;
    inp.value = buildShareUrl();
  }

  async function copyShareLink() {
    const url = buildShareUrl();
    state.urlBag = true;
    try { history.replaceState(null, '', url); } catch (e) { /* ignore */ }
    const status = $('#share-status');
    let ok = false;
    try { await navigator.clipboard.writeText(url); ok = true; } catch (e) { ok = false; }
    if (!ok) {
      const inp = $('#share-url');
      if (inp) { inp.focus(); inp.select(); try { ok = document.execCommand('copy'); } catch (e2) { ok = false; } }
    }
    if (status) status.textContent = ok ? '공유 링크를 복사했습니다 — URL을 열면 같은 캐리어와 판정이 복원됩니다.' : '복사가 막혔습니다 — 링크 입력란의 주소를 길게 눌러 복사하세요.';
    toast(ok ? '공유 링크를 복사했습니다.' : '링크 입력란의 주소를 복사하세요.');
  }

  /* ──────────────────────────────────────────────────────────
     ④ 세관 자진신고서 요약
     ────────────────────────────────────────────────────────── */
  function declarationData(ev) {
    const declare = ev.results.filter((r) => r.live.verdict === 'DECLARE');
    const blocked = ev.results.filter((r) => r.live.verdict === 'PROHIBITED' || LEAVE_RULES.has(r.live.rule));
    const ok = ev.results.filter((r) => r.live.verdict === 'PASS' || r.live.verdict === 'CAUTION');
    return { declare, blocked, ok };
  }

  function declarationText(ev) {
    const dd = ddayInfo();
    const d = declarationData(ev);
    const lines = [];
    lines.push('[세관 자진신고서 요약]');
    lines.push(`생성: ${nowStamp()} (KST)`);
    lines.push(`여행: 출국 ${state.locker.trip.outbound || '-'} / 귀국 ${state.locker.trip.inbound || '-'}${dd.parts.length ? ' (' + dd.parts.join(' · ') + ')' : ''}`);
    lines.push(`캐리어: ${state.bagName || '내 캐리어'} · 품목 ${fmt(countItems(state.cart))}개`);
    if (!ev.results.length) { lines.push('담은 품목이 없습니다.'); return lines.join('\n'); }
    lines.push(`종합: ${BANNER_TEXT[ev.overall][0]} (반입불가 ${ev.counts.PROHIBITED} · 신고 ${ev.counts.DECLARE} · 주의 ${ev.counts.CAUTION} · 통과 ${ev.counts.PASS})`);
    if (d.declare.length) {
      lines.push('', `[신고·과세 대상] ${d.declare.length}건`);
      d.declare.forEach((r) => lines.push(`- ${r.name} ×${r.qty}: ${r.live.label} — ${r.live.reason}`));
    }
    if (d.blocked.length) {
      lines.push('', `[반입 불가·확인 필요] ${d.blocked.length}건`);
      d.blocked.forEach((r) => lines.push(`- ${r.name} ×${r.qty}: ${r.live.label} — ${r.live.reason}`));
    }
    if (d.ok.length) lines.push('', `[면세 범위 내·주의] ${d.ok.length}건: ${d.ok.map((r) => r.name).join(', ')}`);
    lines.push('', '참고: 자진신고 시 관세 30% 경감(20만 원 한도) · 미신고 적발 시 40% 가산세(2년 내 2회 이상 60%) · 만 19세 미만 주류·담배 면세 없음.');
    lines.push('공식: 관세청 125 · 농림축산검역본부 qia.go.kr · 인천공항본부세관 · 데이터 출처: GenRank.com');
    return lines.join('\n');
  }

  function renderDeclaration(ev) {
    const el = $('#declaration'); if (!el) return;
    if (!ev.results.length) {
      el.innerHTML = '<p class="declare-empty">캐리어에 품목을 담으면 신고·과세 대상과 반입 불가 품목을 세관 자진신고서 형식으로 자동 정리합니다.</p>';
      return;
    }
    const d = declarationData(ev);
    const li = (r) => `<li><b>${esc(r.name)}</b> ×${r.qty} — ${esc(r.live.label)}${r.live.verdict === 'DECLARE' ? ` <span class="muted">(${esc(r.live.reason)})</span>` : ''}</li>`;
    let html = '';
    if (d.declare.length) {
      html += `<div class="declare-block to-declare"><h4>신고·과세 대상 ${d.declare.length}건</h4><ul>${d.declare.map(li).join('')}</ul></div>`;
    }
    if (d.blocked.length) {
      html += `<div class="declare-block to-block"><h4>반입 불가·확인 필요 ${d.blocked.length}건</h4><ul>${d.blocked.map(li).join('')}</ul></div>`;
    }
    if (d.ok.length) {
      html += `<div class="declare-block"><h4>면세 범위 내·주의 ${d.ok.length}건</h4><ul>${d.ok.map((r) => `<li>${esc(r.name)} ×${r.qty} — ${esc(r.live.label)}</li>`).join('')}</ul></div>`;
    }
    html += '<p class="declare-note">자진신고 시 관세 30% 경감(20만 원 한도) · 미신고 적발 시 40% 가산세(2년 내 2회 이상 60%) · 만 19세 미만 주류·담배 면세 없음.</p>';
    html += `<pre class="declare-text" id="declare-text">${esc(declarationText(ev))}</pre>`;
    el.innerHTML = html;
  }

  async function copyDeclaration() {
    const ev = classifyCart();
    const text = declarationText(ev);
    let ok = false;
    try { await navigator.clipboard.writeText(text); ok = true; } catch (e) { ok = false; }
    if (!ok) {
      const ta = document.createElement('textarea');
      ta.value = text; ta.style.position = 'fixed'; ta.style.left = '-9999px';
      document.body.appendChild(ta); ta.select();
      try { ok = document.execCommand('copy'); } catch (e2) { ok = false; }
      ta.remove();
    }
    toast(ok ? '자진신고서 요약을 복사했습니다.' : '요약을 복사하지 못했습니다 — 회색 상자에서 직접 선택해 복사하세요.');
  }

  /* ──────────────────────────────────────────────────────────
     04 · 시뮬레이션
     ────────────────────────────────────────────────────────── */
  function renderSimulation() {
    const p = SIM.summary.products;
    const cabin = (SIM.summary.placements || {})['기내(위탁불가)'] || 0;
    const stats = [
      { b: fmt(p.rated), s: 'GenRank 3개국 AI 추천 후보<br>(제품 53개 카테고리 Top20, 판매처·브랜드 단독 등 제외)' },
      { b: pct(p.collisionRate), s: `세관·검역 확인 대상 비율<br>${fmt(p.collision)} / ${fmt(p.rated)}개`, cls: 'hot' },
      { b: fmt(p.hard), s: '반입금지·신고 대상<br>(하드 충돌)', cls: 'hot' },
      { b: fmt(cabin), s: '위탁 금지 — 기내 전용<br>(보조배터리 등)' },
      { b: fmt(SIM.excludedAllPass.length), s: '전원 통과(접촉 0%) — 메인 제외<br>카테고리', cls: 'good' },
    ];
    $('#sim-stats').innerHTML = stats.map((s) =>
      `<div class="stat-card ${s.cls || ''}"><b>${s.b}</b><span>${s.s}</span></div>`
    ).join('');

    $('#sim-main-cats').innerHTML = SIM.mainCategories.filter((k) => CAT[k]).map((k) => {
      const c = CAT[k];
      const cb = c.combined;
      const hardCase = SIM.hardCases.find((h) => h.key === k);
      const ex = hardCase ? `예: ${hardCase.name} (${hardCase.language} #${hardCase.rank}, ${hardCase.label})` : `${c.ruleFamily}`;
      const langsAvail = LANGS.filter((L) => c.byLang[L]);
      const catLinks = langsAvail.map((L) =>
        `<a href="${catUrl(L, k)}" target="_blank" rel="noopener">${LANG_META[L].label} ‘${esc(c.name_ko || CAT_LABEL[k] || c.name_ko)}’ 순위 ↗</a>`
      ).join(' · ');
      return `<div class="sim-cat-row">
        <button class="sim-cat" type="button" data-goto-cat="${k}" title="${esc(CAT_LABEL[k] || c.name_ko)} 카테고리로 이동">
          <span><span class="sc-name">${esc(CAT_LABEL[k] || c.name_ko)}</span><span class="sc-sub">${esc(ex)} · 3개국 Top${cb.sample}개 중 접촉 ${cb.collision}개</span></span>
          <span class="sc-bar" aria-hidden="true"><i class="${cb.hard > 0 ? 'hot' : ''}" style="width:${Math.round((cb.collisionRate || 0) * 100)}%"></i></span>
          <span class="sc-num"><b>${pct(cb.collisionRate)}</b>하드 ${cb.hard}개 (${pct(cb.hardRate)})</span>
        </button>
        <p class="sim-cat-src">GenRank.com 원문 — ${catLinks}</p>
      </div>`;
    }).join('');

    const INSIGHT_SRC = {
      jp_otc: ['products-health-otc', 'ja'], us_snacks: ['products-food-snacks', 'en'],
      jp_souvenir: ['products-food-souvenirs', 'ja'], powerbank: ['products-electronics-power', 'ja'],
      fragrance: ['products-beauty-fragrance', 'ko'], countries_gap: ['places-travel-countries', 'ko'],
    };
    $('#sim-insights').innerHTML = SIM.insights.map((i) => {
      const src = INSIGHT_SRC[i.id];
      const srcLink = src && CAT[src[0]]
        ? `<p class="insight-src"><a href="${catUrl(src[1], src[0])}" target="_blank" rel="noopener">GenRank.com ‘${esc(CAT[src[0]].name_ko || src[0])}’ 순위 원문 ↗</a></p>`
        : '';
      return `<div class="insight-item"><h4>${esc(i.title)}</h4><p>${esc(i.text)}</p>${srcLink}</div>`;
    }).join('');

    $('#sim-excluded').innerHTML = SIM.excludedAllPass.map((k) =>
      `<button class="chip" type="button" data-goto-cat="${k}">${esc(CAT_LABEL[k] || (CAT[k] && CAT[k].name_ko) || k)}</button>`
    ).join('');

    $('#method-body').innerHTML = `
      <div class="method-grid">
        <ul>
          <li><strong>데이터</strong>: GenRank.com API v2.13.1 · 2026-12-23 조회. 622개 카테고리 전수 스크리닝 후 63개 후보(여행지 10·제품 53)에서 <code>/categories/{key}/rankings?limit=20</code> 176건(ko 58·ja 61·en 57), 총 3,519개 항목 캐싱.</li>
          <li><strong>측정 주차</strong>: 한국(ko) <code>week_start 2026-12-20</code>·v7.2(주간) / 일본(ja) <code>2026-11-29</code>·v6.1 / 북미(en) <code>2026-11-29</code>·v5.1(월간). <b>언어별 측정 주차가 달라 동일 시점 비교가 아닙니다.</b> 측정 주간이 겹치지 않으므로 3개국 겹침 수치는 참고용입니다.</li>
          <li><strong>판정</strong>: 카테고리 성격 + 품목명 단서(용량 L·mL, mAh, 성분·제품명) 규칙 엔진. 판매처·유통 채널, 인증기관, 산지 단독, 제품 유형을 특정할 수 없는 브랜드명 단독은 카테고리와 무관하게 같은 기준으로 제외(NA). 유선 전원 헤어드라이어·스타일러와 고체 화장품(립스틱·립라이너)은 액체·배터리 규정 밖으로 통과 처리.</li>
          <li><strong>가격 데이터 없음</strong>: $800 기본 면세 초과는 '금액 입력 필요'로 두고 충돌률에서 제외(지어낸 가격을 쓰지 않음). 주류·향수·담배는 별도 면세.</li>
        </ul>
        <ul>
          <li><strong>규정 기준일 2026-12-24</strong>: 관세청·인천국제공항·국토교통부·농림축산검역본부·식품의약품안전처·법제처 공개 자료와 일본 제조사 첨부문서(하단 출처 링크).</li>
          <li><strong>주류 병수 제한 폐지</strong>: 2025-03-21 관세법 시행규칙 개정으로 '2병' 제한이 사라지고 총 2L·$400 이하 기준만 적용.</li>
          <li><strong>보조배터리</strong>: 2026-04-20부터 160Wh 이하 1인 2개, 100Wh 초과~160Wh 항공사 승인, 160Wh 초과 반입 불가, 위탁 금지, 기내 사용·충전 금지.</li>
          <li><strong>한계</strong>: 참고용 판정이며 최종 통관·검역 판정은 세관·검역관의 것. 다수 제품의 실제 용량·가격·성분표는 구매 전 확인 필요.</li>
        </ul>
      </div>`;
  }

  function renderSources() {
    const el = $('#rule-links');
    if (!el) return;
    el.innerHTML = (RULES.meta.sources || []).map((s) =>
      `<li><a href="${esc(s.url)}" target="_blank" rel="noopener">${esc(s.org)} — ${esc(s.title)}</a></li>`
    ).join('');
  }

  function renderAll() {
    renderHeroStats();
    renderSearch();
    renderDest();
    renderGift();
    refreshDerived();
    renderSimulation();
    renderSources();
    renderDiff();
    renderLocker();
    renderMobileBar();
  }

  /* ──────────────────────────────────────────────────────────
     프리셋 · 데모 시나리오
     ────────────────────────────────────────────────────────── */
  function setActivePreset(id) {
    $$('#hero-presets .preset-btn').forEach((b) => b.classList.toggle('is-active', b.dataset.preset === id));
  }

  function finishBagLoad(name) {
    if (name) state.bagName = name;
    saveState();
    renderAll();
    if (name && state.cart.length) saveLockerBag(name, true);
    syncUrl();
  }

  function loadPreset(id) {
    const p = PRESETS[id]; if (!p) return;
    state.cart = [];
    state.calcExtra = []; saveCalc();
    state.checks = {}; saveChecks();
    state.giftLang = p.lang; state.giftCategory = p.giftCategory;
    state.showAllCats = false;
    state.destSelected = null;
    state.query = ''; state.urlBag = false;
    const inp = $('#hero-search'); if (inp) inp.value = '';
    $('#hero-search-results').innerHTML = '';
    if (p.dest) {
      const cat = CAT[p.dest.key]; const b = cat && cat.byLang[p.dest.lang];
      const it = b && b.items.find((x) => x.name === p.dest.name);
      if (it) {
        state.destCategory = p.dest.key; state.destLang = p.dest.lang;
        state.destSelected = { key: p.dest.key, name: it.name, lang: p.dest.lang, rank: it.rank, score: it.score, slug: it.slug, weekStart: b.week_start, code: p.dest.code || null };
      }
    }
    p.items.forEach(([key, lang, name, ov]) => addItemByQuery(key, lang, name, ov || {}));
    ensureGiftCategoryAvailable();
    finishBagLoad(p.name);
    setActivePreset(id);
    toast(`프리셋 적용: ${p.name} — 품목 ${countItems(state.cart)}개 · ${overallLabel(classifyCart().overall)}`);
  }

  function loadDemo(kind) {
    state.cart = [];
    state.calcExtra = []; saveCalc();
    state.checks = {}; saveChecks();
    let name = '';
    if (kind === 'japan') {
      name = '일본 시나리오 (주류·향수·松阪牛·パブロン)';
      state.giftLang = 'ja';
      state.destLang = 'ko';
      state.destCategory = 'places-travel-countries';
      const c = CAT['places-travel-countries'].byLang.ko;
      const jp = c.items.find((i) => i.name === '일본');
      state.destSelected = { key: 'places-travel-countries', name: '일본', lang: 'ko', rank: jp.rank, score: jp.score, slug: jp.slug, weekStart: c.week_start, code: 'JP' };
      addItemByQuery('products-food-sake', 'ja', '獺祭 純米大吟醸 45', { qty: 3, ml: 750 });
      addItemByQuery('products-beauty-fragrance', 'ja', 'SHIRO サボン', { qty: 1, ml: 150 });
      addItemByQuery('products-food-souvenirs', 'ja', '松阪牛', { qty: 1 });
      addItemByQuery('products-health-otc', 'ja', 'パブロンSゴールドW', { qty: 1 });
      state.giftCategory = 'products-health-otc';
      toast('일본 시나리오: 주류 3병(2,250mL) · 향수 150mL · 松阪牛 · パブロンSゴールドW');
    } else {
      name = '북미 시나리오 (Jack Link’s·Delsym·Jackery)';
      state.giftLang = 'en';
      state.destSelected = null;
      addItemByQuery('products-food-snacks', 'en', 'Jack Link', { qty: 1 });
      addItemByQuery('products-health-otc', 'en', 'Delsym', { qty: 1 });
      addItemByQuery('products-electronics-power', 'en', 'Jackery Explorer 1000', { qty: 1 });
      addItemByQuery('products-electronics-power', 'en', 'Anker Prime 100W GaN Wall Charger', { qty: 1 });
      addItemByQuery('products-health-vitamins', 'en', 'Nature Made', { qty: 2, usd: 30 });
      state.giftCategory = 'products-electronics-power';
      toast('북미 시나리오: Jack Link’s · Delsym · Jackery Explorer 1000 · Anker 충전기 · Nature Made ×2');
    }
    state.query = ''; const inp = $('#hero-search'); if (inp) inp.value = '';
    $('#hero-search-results').innerHTML = '';
    finishBagLoad(name);
    setActivePreset('');
    const target = $('#verdict');
    if (target) target.scrollIntoView({ behavior: 'smooth', block: 'start' });
  }

  /* ──────────────────────────────────────────────────────────
     URL 동기화 (?country=&cat=&q=&bag=)
     ────────────────────────────────────────────────────────── */
  function syncUrl() {
    try {
      const cur = new URLSearchParams(location.search);
      const p = new URLSearchParams();
      if (state.giftLang && state.giftLang !== 'ko') p.set('country', state.giftLang);
      if (state.giftCategory && state.giftCategory !== 'products-health-otc') p.set('cat', state.giftCategory);
      if (state.query) p.set('q', state.query);
      if (state.urlBag) p.set('bag', encodeBag());
      if (cur.get('api') === '1') p.set('api', '1');
      const s = p.toString();
      const hash = location.hash && location.hash !== '#top' ? location.hash : '';
      history.replaceState(null, '', location.pathname + (s ? '?' + s : '') + hash);
    } catch (e) { /* ignore */ }
  }

  function applyUrlParams() {
    const p = new URLSearchParams(location.search);
    const country = p.get('country');
    if (country && LANG_META[country]) {
      state.giftLang = country;
      if (CAT[state.destCategory] && CAT[state.destCategory].byLang[country]) state.destLang = country;
    }
    const cat = p.get('cat');
    if (cat && CAT[cat]) {
      if (CAT[cat].profile === 'destination') {
        if (CAT[cat].byLang[state.destLang]) state.destCategory = cat;
      } else {
        if (CAT[cat].byLang[state.giftLang]) state.giftCategory = cat;
        else { const L = LANGS.find((l) => CAT[cat].byLang[l]); if (L) { state.giftLang = L; state.giftCategory = cat; } }
        if (!SIM.mainCategories.includes(cat)) state.showAllCats = true;
      }
    }
    const q = p.get('q');
    if (q) state.query = q;
    const bag = p.get('bag');
    if (bag !== null) {
      const obj = decodeBag(bag);
      if (obj) { applyBag(obj); state.urlBag = true; }
      else {
        state.urlBag = false;
        showNotice('공유 링크(?bag=)를 읽을 수 없어 빈 캐리어로 시작했습니다. 링크가 잘렸거나 형식이 올바르지 않습니다.');
      }
    }
  }

  /* ──────────────────────────────────────────────────────────
     이벤트
     ────────────────────────────────────────────────────────── */
  document.addEventListener('click', (e) => {
    const t = e.target.closest('button, a');
    if (!t) return;

    if (t.dataset.noticeClose) { hideNotice(); return; }
    if (t.dataset.preset) { loadPreset(t.dataset.preset); return; }
    if (t.dataset.searchChip) {
      state.query = t.dataset.searchChip;
      const inp = $('#hero-search'); if (inp) inp.value = state.query;
      renderSearch(); syncUrl();
      return;
    }
    if (t.dataset.searchDestName !== undefined) {
      const key = t.dataset.searchDestKey, lang = t.dataset.searchDestLang, name = t.dataset.searchDestName;
      if (CAT[key] && CAT[key].byLang[lang]) { state.destCategory = key; state.destLang = lang; }
      pickDestination(name);
      return;
    }
    if (t.dataset.searchDestcat) {
      const k = t.dataset.searchDestcat;
      if (CAT[k]) {
        state.destCategory = k;
        if (!CAT[k].byLang[state.destLang]) state.destLang = LANGS.find((l) => CAT[k].byLang[l]) || 'ko';
        renderDest(); syncUrl();
        $('#destinations').scrollIntoView({ behavior: 'smooth', block: 'start' });
      }
      return;
    }

    if (t.dataset.destLang) { state.destLang = t.dataset.destLang; renderDest(); syncUrl(); return; }
    if (t.dataset.destCat) { state.destCategory = t.dataset.destCat; renderDest(); syncUrl(); return; }
    if (t.dataset.pickDest !== undefined) { pickDestination(t.dataset.pickDest); return; }

    if (t.dataset.giftLang) {
      state.giftLang = t.dataset.giftLang;
      ensureGiftCategoryAvailable();
      saveState(); renderGift(); syncUrl();
      return;
    }
    if (t.dataset.giftCat) { state.giftCategory = t.dataset.giftCat; renderGift(); syncUrl(); return; }
    if (t.id === 'gift-cat-toggle') { state.showAllCats = !state.showAllCats; renderGift(); return; }
    if (t.dataset.switchGiftLang) {
      state.giftLang = t.dataset.switchGiftLang;
      ensureGiftCategoryAvailable();
      saveState(); renderGift(); syncUrl();
      $('#gifts').scrollIntoView({ behavior: 'smooth', block: 'start' });
      toast(`${LANG_META[state.giftLang].label} 추천 선물로 전환했습니다.`);
      return;
    }
    if (t.dataset.gotoCat) {
      const k = t.dataset.gotoCat;
      const lang = (CAT[k] && CAT[k].byLang[state.giftLang]) ? state.giftLang : LANGS.find((L) => CAT[k].byLang[L]);
      if (lang) state.giftLang = lang;
      state.giftCategory = k;
      if (!SIM.mainCategories.includes(k)) state.showAllCats = true;
      saveState(); renderGift(); syncUrl();
      $('#gifts').scrollIntoView({ behavior: 'smooth', block: 'start' });
      return;
    }
    if (t.dataset.add) {
      const catKey = t.dataset.addKey, lang = t.dataset.addLang, name = t.dataset.addName;
      const cat = CAT[catKey];
      const it = cat && cat.byLang[lang] && cat.byLang[lang].items.find((x) => x.name === name);
      if (!it) return;
      addToCart(catKey, lang, it);
      refreshAfterCartChange();
      toast(`담았어요: ${it.name}`);
      return;
    }
    if (t.dataset.remove) {
      state.cart = state.cart.filter((c) => c.uid !== t.dataset.remove);
      refreshAfterCartChange();
      return;
    }
    if (t.dataset.demo) { loadDemo(t.dataset.demo); return; }
    if (t.id === 'clear-cart') {
      state.cart = []; state.bagName = ''; state.checks = {}; saveChecks();
      refreshAfterCartChange();
      setActivePreset('');
      toast('캐리어를 비웠습니다.');
      return;
    }
    if (t.id === 'ic-share-btn' || t.id === 'share-btn') { copyShareLink(); return; }
    if (t.id === 'print-btn') {
      renderPrintSheet(classifyCart());
      window.print();
      return;
    }
    if (t.id === 'declare-copy') { copyDeclaration(); return; }
    if (t.id === 'api-retry') { probeLiveApi(true); return; }
    if (t.id === 'data-retry') { boot(); return; }
    if (t.id === 'locker-save') {
      const nm = ($('#locker-name') || {}).value || '';
      if (saveLockerBag(nm)) { const inp = $('#locker-name'); if (inp) inp.value = ''; }
      return;
    }
    if (t.dataset.lockerLoad) { loadLockerBag(t.dataset.lockerLoad); return; }
    if (t.dataset.lockerDel) { deleteLockerBag(t.dataset.lockerDel); return; }
    if (t.dataset.histIndex !== undefined) { restoreHistory(Number(t.dataset.histIndex)); return; }
    if (t.dataset.calcRemove) {
      state.calcExtra = state.calcExtra.filter((x) => x.id !== t.dataset.calcRemove);
      saveCalc(); renderCalc(classifyCart()); renderPrintSheet(classifyCart());
      return;
    }
  });

  document.addEventListener('input', (e) => {
    if (e.target.id === 'hero-search') {
      clearTimeout(searchTimer);
      const v = e.target.value;
      searchTimer = setTimeout(() => { state.query = v; renderSearch(); syncUrl(); }, 120);
      return;
    }
    if (e.target.dataset && e.target.dataset.calcQty) {
      const ex = state.calcExtra.find((x) => x.id === e.target.dataset.calcQty);
      if (!ex) return;
      ex.qty = e.target.value;
      saveCalc();
      const ev = classifyCart();
      renderCalcRows(ev);
      renderPrintSheet(ev);
      return;
    }
    const inp = e.target.closest('input[data-uid][data-field]');
    if (!inp) return;
    const ci = state.cart.find((c) => c.uid === inp.dataset.uid);
    if (!ci) return;
    ci[inp.dataset.field] = inp.value;
    saveState();
    updateVerdictOutputs();
  });

  document.addEventListener('change', (e) => {
    if (e.target.dataset && e.target.dataset.chk) {
      const uid = e.target.dataset.chk;
      if (e.target.checked) state.checks[uid] = true; else delete state.checks[uid];
      saveChecks();
      const ev = classifyCart();
      const row = e.target.closest('[data-chk-row]');
      if (row) row.classList.toggle('is-done', e.target.checked);
      const prog = $('#chk-progress');
      if (prog) prog.textContent = `${ev.results.filter((r) => state.checks[r.uid]).length}/${ev.results.length} 체크`;
      renderPrintSheet(ev);
      return;
    }
    if (e.target.id === 'locker-outbound' || e.target.id === 'locker-inbound') {
      const v = parseYmd(e.target.value) ? e.target.value : '';
      if (e.target.id === 'locker-outbound') { state.locker.trip.outbound = v; } else { state.locker.trip.inbound = v; }
      saveLocker();
      renderLocker();
      renderInstantCard(classifyCart());
      renderPrintSheet(classifyCart());
      return;
    }
  });

  document.addEventListener('submit', (e) => {
    if (e.target.id === 'hero-search-form') {
      e.preventDefault();
      const inp = $('#hero-search');
      clearTimeout(searchTimer);
      state.query = inp ? inp.value : '';
      renderSearch(); syncUrl();
      return;
    }
    if (e.target.id === 'calc-add-form') {
      e.preventDefault();
      const kindEl = $('#calc-kind'), nameEl = $('#calc-name'), usdEl = $('#calc-usd'), mlEl = $('#calc-ml'), qtyEl = $('#calc-qty');
      const kind = kindEl ? kindEl.value : 'basic';
      let name = (nameEl ? nameEl.value : '').trim();
      const qty = Math.max(1, parseInt(qtyEl ? qtyEl.value : '1', 10) || 1);
      const usd = usdEl ? usdEl.value : '';
      const ml = mlEl ? mlEl.value : '';
      if (!name) name = kindLabel(kind) + ' 품목';
      state.calcExtra.push({ id: 'x' + Date.now().toString(36) + Math.random().toString(36).slice(2, 5), name: name.slice(0, 40), kind, usd, ml, qty });
      saveCalc();
      if (nameEl && nameEl.value.trim()) nameEl.value = '';
      if (usdEl) usdEl.value = '';
      if (mlEl) mlEl.value = '';
      const ev = classifyCart();
      renderCalc(ev);
      renderPrintSheet(ev);
      toast(`계산기에 추가: ${name} ×${qty}`);
      return;
    }
  });

  /* ──────────────────────────────────────────────────────────
     부트 — 데이터 로드(타임아웃·오류 배너·다시 시도) + API 프로브
     ────────────────────────────────────────────────────────── */
  async function fetchJson(url, ms = 8000) {
    const ctl = new AbortController();
    const timer = setTimeout(() => { try { ctl.abort(); } catch (e) { /* ignore */ } }, ms);
    try {
      const r = await fetch(url, { signal: ctl.signal, headers: { Accept: 'application/json' } });
      if (!r.ok) throw new Error(`${url.split('/').pop()} HTTP ${r.status}`);
      return await r.json();
    } finally { clearTimeout(timer); }
  }

  async function probeLiveApi(force = false) {
    const el = $('#api-mode');
    const banner = $('#api-banner');
    if (!el) return;
    const host = location.hostname || '';
    const isPages = /\.pages\.dev$/i.test(host);
    const forced = force || new URLSearchParams(location.search).get('api') === '1';
    if (!isPages && !forced) {
      el.textContent = 'GenRank.com API v2 · 정적 스냅샷 모드 (2026-12-23 API 수집분 · 키는 서버에만)';
      el.dataset.state = 'snapshot';
      if (banner) banner.hidden = true;
      return;
    }
    el.textContent = 'GenRank.com API v2 · 실시간 연결 확인 중…';
    el.dataset.state = 'loading';
    if (banner) banner.hidden = true;
    if (probeAbort) { try { probeAbort.abort(); } catch (e) { /* ignore */ } }
    probeAbort = new AbortController();
    const timer = setTimeout(() => { try { probeAbort.abort(); } catch (e) { /* ignore */ } }, 6000);
    const started = performance.now();
    try {
      const r = await fetch('/api/genrank/categories/products-health-otc/rankings?language=ko&limit=1', { headers: { Accept: 'application/json' }, signal: probeAbort.signal });
      if (!r.ok) throw new Error('HTTP ' + r.status);
      const d = await r.json();
      if (!d || !d.week_start) throw new Error('응답 형식 오류');
      clearTimeout(timer);
      el.textContent = `GenRank.com API v2 실시간 연결 · 한국 인덱스 week_start ${d.week_start} (Pages Function 프록시)`;
      el.dataset.state = 'live';
      if (banner) banner.hidden = true;
    } catch (e) {
      clearTimeout(timer);
      const reason = e && e.name === 'AbortError' ? '6초 응답 시간 초과' : ((e && e.message) || '네트워크 오류');
      el.textContent = `GenRank.com API v2 · 정적 스냅샷 모드 (실시간 프록시 미응답 — ${reason})`;
      el.dataset.state = 'snapshot';
      if (banner) {
        banner.hidden = false;
        banner.innerHTML = `<strong>실시간 API 연결 실패 — 정적 스냅샷으로 계속 동작합니다.</strong>
          <span>실패 사유: ${esc(reason)} (${Math.round(performance.now() - started)}ms)</span>
          <span class="micro-note" style="flex-basis:100%">오프라인 상태이거나 프록시가 응답하지 않아도 화면의 판정·계산은 2026-12-23 수집 스냅샷 기준으로 그대로 동작합니다.</span>
          <button class="btn btn-small btn-paper" type="button" id="api-retry">다시 시도</button>`;
      }
    }
  }

  function showDataError(reason) {
    const el = $('#data-error'); if (!el) return;
    el.hidden = false;
    el.innerHTML = `<h3>데이터를 불러오지 못했습니다</h3>
      <p>실패 사유: <b>${esc(reason)}</b></p>
      <p class="micro-note">data/simulation.json·data/rules.json 요청이 실패했습니다. 네트워크 연결을 확인한 뒤 다시 시도하세요. (오프라인 캐시가 없으면 판정 데이터를 표시할 수 없습니다.)</p>
      <button class="btn btn-small btn-ink" type="button" id="data-retry">다시 시도</button>`;
  }

  async function boot() {
    const errEl = $('#data-error'); if (errEl) { errEl.hidden = true; errEl.innerHTML = ''; }
    try {
      const [sim, rules] = await Promise.all([
        fetchJson('data/simulation.json', 8000),
        fetchJson('data/rules.json', 8000),
      ]);
      if (!sim || !Array.isArray(sim.categories)) throw new Error('simulation.json 형식 오류');
      SIM = sim; RULES = rules;
      CAT = Object.fromEntries(SIM.categories.map((c) => [c.key, c]));
      DEST = Object.fromEntries(SIM.destinationGap.map((d) => [d.key, d]));
      SEARCH_INDEX = null;
      loadState();
      loadLocker();
      loadChecks();
      loadCalcExtra();
      state.query = '';
      applyUrlParams();
      ensureGiftCategoryAvailable();
      renderAll();
      syncUrl();
      probeLiveApi();
      document.documentElement.dataset.appReady = '1';
    } catch (err) {
      const reason = err && err.name === 'AbortError' ? '8초 응답 시간 초과' : ((err && err.message) || '알 수 없는 오류');
      showDataError(reason);
    }
  }

  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', boot);
  else boot();
})();
