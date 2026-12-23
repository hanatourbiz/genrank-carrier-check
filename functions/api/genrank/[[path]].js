/**
 * Cloudflare Pages Functions — 선택적 GenRank 프록시 (/api/genrank/* → https://www.genrank.com/api/v2/*)
 *
 * 배포 시 환경변수(암호화) GENRANK_API_KEY 에 볼트의 키를 넣으면 브라우저가 키를 보지 않고
 * 실시간 GenRank API 를 읽을 수 있습니다. 키는 코드·응답·로그 어디에도 넣지 않습니다.
 *
 * 예: GET /api/genrank/categories/places-travel-countries/rankings?language=ko&limit=20
 *   → https://www.genrank.com/api/v2/categories/places-travel-countries/rankings?language=ko&limit=20
 *
 * 안전장치
 *  - GET 만 허용(그 외 405)
 *  - 엔드포인트 허용 목록(ALLOW)에 맞는 경로만 전달 — 임의 경로·키 탈취 경로 차단
 *  - 쿼리 파라미터 허용 목록(ALLOWED_PARAMS)만 전달
 *  - CORS: 요청 Origin 이 같은 출처가 아니면 env.ALLOWED_ORIGINS 에 명시된 출처만 허용, 나머지 403
 *  - 응답은 엣지 캐시 300초, 200 응답만 public 캐시. 오류는 일반 메시지 + upstream 상태코드만
 *  - 예외 시 스택·키를 응답에 담지 않음
 */
const UPSTREAM = 'https://www.genrank.com/api/v2/';
const CACHE_TTL = 300;

// GenRank API v2 중 이 앱이 쓰는 읽기 전용 엔드포인트만 허용한다.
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

function json(body, status, extraHeaders = {}) {
  return new Response(JSON.stringify(body), {
    status,
    headers: {
      'Content-Type': 'application/json; charset=utf-8',
      'Cache-Control': 'no-store',
      'X-Content-Type-Options': 'nosniff',
      ...extraHeaders,
    },
  });
}

function corsOrigin(request, env) {
  const origin = request.headers.get('Origin');
  if (!origin) return { ok: true, headers: {} };
  let same = false;
  try { same = new URL(origin).origin === new URL(request.url).origin; } catch (e) { same = false; }
  const allowList = String(env.ALLOWED_ORIGINS || '')
    .split(',').map((s) => s.trim()).filter(Boolean);
  if (same || allowList.includes(origin)) {
    return { ok: true, headers: { 'Access-Control-Allow-Origin': origin, 'Vary': 'Origin' } };
  }
  return { ok: false, headers: {} };
}

export async function onRequest({ request, env, params }) {
  if (request.method !== 'GET' && request.method !== 'HEAD') {
    return json({ error: 'method not allowed', code: 'METHOD' }, 405, { Allow: 'GET, HEAD' });
  }
  const cors = corsOrigin(request, env);
  if (!cors.ok) return json({ error: 'origin not allowed', code: 'ORIGIN' }, 403);

  const rawSegs = Array.isArray(params.path) ? params.path : [params.path].filter(Boolean);
  const segs = rawSegs.map((s) => String(s));
  // allowlist 검사 전에 세그먼트 형식을 좁힌다(빈 세그먼트·점·역슬래시·과도한 길이 거부).
  if (!segs.length || segs.length > 5 || segs.some((s) => s.length > 80 || s === '.' || s === '..')) {
    return json({ error: 'path not allowed', code: 'PATH' }, 400);
  }
  const rel = segs.join('/');
  if (!ALLOW.some((re) => re.test(rel))) {
    return json({ error: 'endpoint not allowed', code: 'ENDPOINT' }, 403);
  }

  const key = env.GENRANK_API_KEY;
  if (!key) {
    return json({ error: 'live API is not configured', code: 'NO_KEY' }, 503);
  }

  const src = new URL(request.url);
  const target = new URL(UPSTREAM + segs.map(encodeURIComponent).join('/'));
  let n = 0;
  for (const [k, v] of src.searchParams.entries()) {
    if (!ALLOWED_PARAMS.has(k) || n >= 8) continue;
    target.searchParams.append(k, v.slice(0, 200));
    n += 1;
  }

  let upstream;
  try {
    upstream = await fetch(target.toString(), {
      method: 'GET',
      headers: { Authorization: 'Bearer ' + key, Accept: 'application/json' },
      cf: { cacheTtl: CACHE_TTL, cacheEverything: true },
    });
  } catch (e) {
    return json({ error: 'upstream unavailable', code: 'UPSTREAM' }, 502, cors.headers);
  }

  if (!upstream.ok) {
    // 오류 본문은 그대로 전달하지 않고 상태 코드만 알린다(키·내부 정보 노출 방지).
    return json({ error: 'upstream error', code: 'UPSTREAM_STATUS', upstreamStatus: upstream.status }, upstream.status === 404 ? 404 : 502, cors.headers);
  }

  const body = await upstream.arrayBuffer();
  return new Response(body, {
    status: 200,
    headers: {
      'Content-Type': 'application/json; charset=utf-8',
      'Cache-Control': `public, max-age=${CACHE_TTL}, s-maxage=${CACHE_TTL}`,
      'X-GenRank-Source': 'GenRank.com',
      'X-Content-Type-Options': 'nosniff',
      ...cors.headers,
    },
  });
}
