/* ──────────────────────────────────────────────────────────────
   귀국 캐리어 판독기 — app.js (의존성 없는 바닐라 JS)
   데이터: data/simulation.json (GenRank.com API v2 실응답 + 규정 판정)
           data/rules.json      (관세청·인천공항·국토부·검역본부·식약처 기준)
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

  let SIM = null, RULES = null, CAT = {}, DEST = {};
  let state = {
    destLang: 'ko', destCategory: 'places-travel-countries', destSelected: null,
    giftLang: 'ko', giftCategory: 'products-health-otc', showAllCats: false,
    cart: [],
  };

  const entityUrl = (lang, slug) => `https://www.genrank.com/${LANG_META[lang].prefix}/e/${encodeURIComponent(slug || '')}`;
  const catUrl = (lang, key) => `https://www.genrank.com/${LANG_META[lang].prefix}/c/${encodeURIComponent(key)}`;

  /* ── 상태 저장 ─────────────────────────────────────────── */
  function saveState() {
    try {
      localStorage.setItem('carrier-check-v1', JSON.stringify({
        destSelected: state.destSelected, giftLang: state.giftLang, giftCategory: state.giftCategory, cart: state.cart,
      }));
    } catch (e) { /* ignore */ }
  }
  function loadState() {
    try {
      const s = JSON.parse(localStorage.getItem('carrier-check-v1') || 'null');
      if (!s || typeof s !== 'object') return;
      if (Array.isArray(s.cart)) state.cart = s.cart.filter((c) => c && c.key && c.name);
      if (s.destSelected && s.destSelected.key) state.destSelected = s.destSelected;
      if (s.giftLang && LANG_META[s.giftLang]) state.giftLang = s.giftLang;
      if (s.giftCategory && CAT[s.giftCategory]) state.giftCategory = s.giftCategory;
    } catch (e) { /* ignore */ }
  }

  /* ── 공통 렌더 ─────────────────────────────────────────── */
  function toast(msg) {
    const t = $('#toast');
    t.textContent = msg;
    t.classList.add('show');
    clearTimeout(toast._t);
    toast._t = setTimeout(() => t.classList.remove('show'), 2200);
  }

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
     01 · 여행지
     ────────────────────────────────────────────────────────── */
  function normalizedNames(n, code) {
    const c = n.top10Common.find((x) => x.code === code) || n.top20Common.find((x) => x.code === code);
    return c ? c.names : {};
  }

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
    const b = cat.byLang[L];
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

    renderDestCompare(dg, cat, L);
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
    const dg = DEST[s.key];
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
    const b = cat.byLang[L];
    const it = b.items.find((x) => x.name === name);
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
    toast(`여행지 선택: ${it.name} (${LANG_META[L].label} ${it.rank}위)`);
  }

  /* ──────────────────────────────────────────────────────────
     02 · 선물
     ────────────────────────────────────────────────────────── */
  function availableCats(L) {
    const order = SIM.pickerOrder.filter((k) => CAT[k] && CAT[k].byLang[L]);
    return order;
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
    const b = cat.byLang[L];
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
  function defaultVolume(item) {
    return VOLUME_RULES.has(item.rule) ? parseVolumeMl(item.name) : '';
  }
  function defaultMah(item) {
    return POWER_RULES.has(item.rule) ? parseMah(item.name) : '';
  }

  function addToCart(catKey, lang, item, overrides = {}) {
    const exist = state.cart.find((c) => c.key === catKey && c.lang === lang && c.name === item.name);
    if (exist && !overrides.fresh) {
      exist.qty = String((parseInt(exist.qty, 10) || 1) + (overrides.qty ?? 1));
      if (overrides.ml !== undefined) exist.ml = String(overrides.ml);
      if (overrides.usd !== undefined) exist.usd = String(overrides.usd);
      if (overrides.mah !== undefined) exist.mah = String(overrides.mah);
    } else {
      state.cart.push({
        uid: 'c' + Date.now().toString(36) + Math.random().toString(36).slice(2, 6),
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
    const it = b.items.find((x) => x.name.includes(query));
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
      } else if (['medicine_6', 'restricted_ingredient', 'pseudoephedrine', 'dextromethorphan_check', 'cold_med_check'].includes(r)) {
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
      } else if (['medicine_6', 'pseudoephedrine', 'dextromethorphan_check', 'cold_med_check', 'restricted_ingredient'].includes(r)) {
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

  function renderVerdict() {
    const ev = classifyCart();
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

    const bannerText = {
      PROHIBITED: ['반입 불가 품목이 있습니다', '공항에서 압수·과태료 위험 — 지금 빼거나 성분을 확인하세요'],
      DECLARE: ['신고·과세 대상이 있습니다', '자진신고 시 관세 30% 경감(20만 원 한도) · 미신고 적발 시 40% 가산세'],
      CAUTION: ['주의·조건부', '배치(기내/위탁)·한도·성분을 확인하세요'],
      PASS: ['통과', '이대로 챙겨도 좋습니다 — 면세 $800 합산 금액을 확인하세요'],
    }[ev.overall];

    let sumHtml = `<div class="verdict-banner v-${ev.overall}"><span>${bannerText[0]}</span><small>${bannerText[1]}</small></div>`;
    ['PROHIBITED', 'DECLARE', 'CAUTION', 'PASS'].forEach((v) => {
      if (!ev.counts[v]) return;
      sumHtml += `<span class="sum-stamp v-${v}"><b>${ev.counts[v]}</b>${VERDICT_META[v].stamp}</span>`;
    });
    sum.innerHTML = sumHtml;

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
      </article>`;
    }).join('');

    renderGauges(ev);
    renderWarnings(ev);
    renderInsightCard(ev);
    renderMobileBar();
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
    if (state.cart.length) {
      const bannerText = {
        PROHIBITED: ['반입 불가 품목이 있습니다', '공항에서 압수·과태료 위험 — 지금 빼거나 성분을 확인하세요'],
        DECLARE: ['신고·과세 대상이 있습니다', '자진신고 시 관세 30% 경감(20만 원 한도) · 미신고 적발 시 40% 가산세'],
        CAUTION: ['주의·조건부', '배치(기내/위탁)·한도·성분을 확인하세요'],
        PASS: ['통과', '이대로 챙겨도 좋습니다 — 면세 $800 합산 금액을 확인하세요'],
      }[ev.overall];
      let sumHtml = `<div class="verdict-banner v-${ev.overall}"><span>${bannerText[0]}</span><small>${bannerText[1]}</small></div>`;
      ['PROHIBITED', 'DECLARE', 'CAUTION', 'PASS'].forEach((v) => {
        if (!ev.counts[v]) return;
        sumHtml += `<span class="sum-stamp v-${v}"><b>${ev.counts[v]}</b>${VERDICT_META[v].stamp}</span>`;
      });
      $('#verdict-summary').innerHTML = sumHtml;
    }
    renderGauges(ev);
    renderWarnings(ev);
    renderInsightCard(ev);
    renderMobileBar();
  }

  function renderMobileBar() {
    const count = state.cart.reduce((a, c) => a + Math.max(1, parseInt(c.qty, 10) || 1), 0);
    $('#mobile-count').textContent = String(count);
  }

  function refreshAfterCartChange() {
    saveState();
    renderGift();
    renderVerdict();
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
      return `<button class="sim-cat" type="button" data-goto-cat="${k}" title="${esc(CAT_LABEL[k] || c.name_ko)} 카테고리로 이동">
        <span><span class="sc-name">${esc(CAT_LABEL[k] || c.name_ko)}</span><span class="sc-sub">${esc(ex)} · 3개국 Top${cb.sample}개 중 접촉 ${cb.collision}개</span></span>
        <span class="sc-bar" aria-hidden="true"><i class="${cb.hard > 0 ? 'hot' : ''}" style="width:${Math.round((cb.collisionRate || 0) * 100)}%"></i></span>
        <span class="sc-num"><b>${pct(cb.collisionRate)}</b>하드 ${cb.hard}개 (${pct(cb.hardRate)})</span>
      </button>`;
    }).join('');

    $('#sim-insights').innerHTML = SIM.insights.map((i) =>
      `<div class="insight-item"><h4>${esc(i.title)}</h4><p>${esc(i.text)}</p></div>`
    ).join('');

    $('#sim-excluded').innerHTML = SIM.excludedAllPass.map((k) =>
      `<button class="chip" type="button" data-goto-cat="${k}">${esc(CAT_LABEL[k] || (CAT[k] && CAT[k].name_ko) || k)}</button>`
    ).join('');

    const week = SIM.dataWindow || {};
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
          <li><strong>한계</strong>: 참고용 판정이며 최종 통관·검역 판단은 세관·검역관의 것. 다수 제품의 실제 용량·가격·성분표는 구매 전 확인 필요.</li>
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
    renderDest();
    renderGift();
    renderVerdict();
    renderSimulation();
    renderSources();
    renderMobileBar();
  }

  /* ──────────────────────────────────────────────────────────
     데모 시나리오
     ────────────────────────────────────────────────────────── */
  function loadDemo(kind) {
    state.cart = [];
    if (kind === 'japan') {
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
    saveState();
    renderAll();
    const target = $('#verdict');
    if (target) target.scrollIntoView({ behavior: 'smooth', block: 'start' });
  }

  /* ──────────────────────────────────────────────────────────
     이벤트
     ────────────────────────────────────────────────────────── */
  document.addEventListener('click', (e) => {
    const t = e.target.closest('button, a');
    if (!t) return;

    if (t.dataset.destLang) { state.destLang = t.dataset.destLang; renderDest(); return; }
    if (t.dataset.destCat) { state.destCategory = t.dataset.destCat; renderDest(); return; }
    if (t.dataset.pickDest !== undefined) { pickDestination(t.dataset.pickDest); return; }

    if (t.dataset.giftLang) {
      state.giftLang = t.dataset.giftLang;
      ensureGiftCategoryAvailable();
      saveState();
      renderGift();
      return;
    }
    if (t.dataset.giftCat) { state.giftCategory = t.dataset.giftCat; renderGift(); return; }
    if (t.id === 'gift-cat-toggle') { state.showAllCats = !state.showAllCats; renderGift(); return; }
    if (t.dataset.switchGiftLang) {
      state.giftLang = t.dataset.switchGiftLang;
      ensureGiftCategoryAvailable();
      saveState();
      renderGift();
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
      saveState();
      renderGift();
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
      state.cart = [];
      refreshAfterCartChange();
      toast('캐리어를 비웠습니다.');
      return;
    }
  });

  document.addEventListener('input', (e) => {
    const inp = e.target.closest('input[data-uid][data-field]');
    if (!inp) return;
    const ci = state.cart.find((c) => c.uid === inp.dataset.uid);
    if (!ci) return;
    ci[inp.dataset.field] = inp.value;
    saveState();
    updateVerdictOutputs();
  });

  /* ──────────────────────────────────────────────────────────
     부트
     ────────────────────────────────────────────────────────── */
  /* GenRank.com API 실시간 사용 표시 — Cloudflare Pages Function 프록시가 배포된 *.pages.dev 에서만
     가벼운 단발 조회로 연결을 확인한다(로컬 정적 서버에서는 네트워크 호출 없음 → 콘솔 오류 0). */
  async function probeLiveApi() {
    const el = $('#api-mode');
    if (!el) return;
    const host = location.hostname || '';
    const isPages = /\.pages\.dev$/i.test(host);
    if (!isPages) {
      el.textContent = 'GenRank.com API v2 · 정적 스냅샷 모드 (2026-12-23 API 수집분 · 키는 서버에만)';
      el.dataset.state = 'snapshot';
      return;
    }
    try {
      const r = await fetch('/api/genrank/categories/products-health-otc/rankings?language=ko&limit=1', { headers: { Accept: 'application/json' } });
      if (!r.ok) throw new Error('status ' + r.status);
      const d = await r.json();
      if (!d || !d.week_start) throw new Error('payload');
      el.textContent = `GenRank.com API v2 실시간 연결 · 한국 인덱스 week_start ${d.week_start} (Pages Function 프록시)`;
      el.dataset.state = 'live';
    } catch (e) {
      el.textContent = 'GenRank.com API v2 · 정적 스냅샷 모드 (실시간 프록시 미응답)';
      el.dataset.state = 'snapshot';
    }
  }

  async function boot() {
    try {
      const [sim, rules] = await Promise.all([
        fetch('data/simulation.json').then((r) => { if (!r.ok) throw new Error('simulation.json ' + r.status); return r.json(); }),
        fetch('data/rules.json').then((r) => { if (!r.ok) throw new Error('rules.json ' + r.status); return r.json(); }),
      ]);
      SIM = sim; RULES = rules;
      CAT = Object.fromEntries(SIM.categories.map((c) => [c.key, c]));
      DEST = Object.fromEntries(SIM.destinationGap.map((d) => [d.key, d]));
      loadState();
      ensureGiftCategoryAvailable();
      renderAll();
      probeLiveApi();
      document.documentElement.dataset.appReady = '1';
    } catch (err) {
      console.error(err);
      const main = $('#main');
      if (main) {
        const div = document.createElement('div');
        div.className = 'wrap card';
        div.style.marginTop = '20px';
        div.innerHTML = `<h3>데이터를 불러오지 못했습니다</h3><p class="micro-note">${esc(err.message)}<br>로컬 서버(<code>python3 -m http.server 8000 -d dist</code>)로 열어주세요.</p>`;
        main.prepend(div);
      }
    }
  }

  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', boot);
  else boot();
})();
