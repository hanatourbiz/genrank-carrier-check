/**
 * (선택) Cloudflare Worker 프록시 — /api/genrank/* → https://www.genrank.com/api/v2/*
 * 배포: wrangler deploy worker/genrank-proxy.js --name genrank-proxy
 *       wrangler secret put GENRANK_API_KEY
 *       (선택) 환경변수 ALLOWED_ORIGINS="https://내-사이트.example" — 이 Worker 를 다른 출처에서 호출할 때만
 *
 * 키는 Worker 시크릿에만 두고 브라우저·응답·로그에 노출하지 않습니다.
 * Pages Function(functions/api/genrank/[[path]].js)과 같은 안전장치를 둡니다.
 */
const PREFIX = '/api/genrank/';
const UPSTREAM = 'https://www.genrank.com/api/v2/';
const CACHE_TTL = 300;

const ALLOW = [
  /^categories$/,
  /^categories\/[a-z0-9-]+$/,
  /^categories\/[a-z0-9-]+\/(rankings|history|graph|matrix)$/,
  /^questions$/,
  /^questions\/results$/,
  /^questions\/[a-z0-9-]+\/(results|history)$/,
  /^entities\/search$/,
  /^entities\/[A-Za-z0-9-]+$/,
  /^entities\/[A-Za-z0-9-]+\/overview$/,
  /^regions$/,
  /^openapi\.json$/,
];
const ALLOWED_PARAMS = new Set([
  'language', 'limit', 'offset', 'category', 'q', 'domain', 'region_id', 'level',
  'slugs', 'period', 'weeks', 'week', 'ids', 'sort', 'order',
]);

function json(body, status, extra = {}) {
  return new Response(JSON.stringify(body), {
    status,
    headers: {
      'Content-Type': 'application/json; charset=utf-8',
      'Cache-Control': 'no-store',
      'X-Content-Type-Options': 'nosniff',
      ...extra,
    },
  });
}

function corsOrigin(request, env) {
  const origin = request.headers.get('Origin');
  if (!origin) return { ok: true, headers: {} };
  let same = false;
  try { same = new URL(origin).origin === new URL(request.url).origin; } catch (e) { same = false; }
  const allowList = String(env.ALLOWED_ORIGINS || '').split(',').map((s) => s.trim()).filter(Boolean);
  if (same || allowList.includes(origin)) {
    return { ok: true, headers: { 'Access-Control-Allow-Origin': origin, 'Vary': 'Origin' } };
  }
  return { ok: false, headers: {} };
}

export default {
  async fetch(request, env) {
    const url = new URL(request.url);
    if (!url.pathname.startsWith(PREFIX)) return new Response('not found', { status: 404 });
    if (request.method !== 'GET' && request.method !== 'HEAD') {
      return json({ error: 'method not allowed', code: 'METHOD' }, 405, { Allow: 'GET, HEAD' });
    }
    const cors = corsOrigin(request, env);
    if (!cors.ok) return json({ error: 'origin not allowed', code: 'ORIGIN' }, 403);

    let raw;
    try { raw = decodeURIComponent(url.pathname.slice(PREFIX.length)); } catch (e) {
      return json({ error: 'path not allowed', code: 'PATH' }, 400);
    }
    const segs = raw.split('/').filter((s) => s.length > 0);
    if (!segs.length || segs.length > 5 || segs.some((s) => s.length > 80 || s === '.' || s === '..' || /[\\\0]/.test(s))) {
      return json({ error: 'path not allowed', code: 'PATH' }, 400);
    }
    const rel = segs.join('/');
    if (!ALLOW.some((re) => re.test(rel))) {
      return json({ error: 'endpoint not allowed', code: 'ENDPOINT' }, 403);
    }
    if (!env.GENRANK_API_KEY) {
      return json({ error: 'live API is not configured', code: 'NO_KEY' }, 503);
    }

    const target = new URL(UPSTREAM + segs.map(encodeURIComponent).join('/'));
    let n = 0;
    for (const [k, v] of url.searchParams.entries()) {
      if (!ALLOWED_PARAMS.has(k) || n >= 8) continue;
      target.searchParams.append(k, v.slice(0, 200));
      n += 1;
    }

    let upstream;
    try {
      upstream = await fetch(target.toString(), {
        method: 'GET',
        headers: { Authorization: 'Bearer ' + env.GENRANK_API_KEY, Accept: 'application/json' },
        cf: { cacheTtl: CACHE_TTL, cacheEverything: true },
      });
    } catch (e) {
      return json({ error: 'upstream unavailable', code: 'UPSTREAM' }, 502, cors.headers);
    }
    if (!upstream.ok) {
      return json({ error: 'upstream error', code: 'UPSTREAM_STATUS', upstreamStatus: upstream.status },
        upstream.status === 404 ? 404 : 502, cors.headers);
    }
    return new Response(await upstream.arrayBuffer(), {
      status: 200,
      headers: {
        'Content-Type': 'application/json; charset=utf-8',
        'Cache-Control': `public, max-age=${CACHE_TTL}, s-maxage=${CACHE_TTL}`,
        'X-GenRank-Source': 'GenRank.com',
        'X-Content-Type-Options': 'nosniff',
        ...cors.headers,
      },
    });
  },
};
