// 버스 실시간 도착 (Supabase Edge Function · 서울에서 실행 · 누구나 부를 수 있는 읽기 전용)
// 사이트(생활 탭)에서 ?city=도시코드&node=정류장ID 로 부르면, 국토교통부 TAGO 버스도착정보를 받아 짧게 정리해 돌려줘요.
// 인증키는 이 함수의 비밀값(DATA_GO_KR_KEY, 공공데이터포털 Encoding 키)에만 있고 사이트에는 드러나지 않아요.
// 같은 정류장은 20초 동안 한 번만 물어봐요 (호출 수 아끼기).
const KEY = Deno.env.get('DATA_GO_KR_KEY') ?? '';
const H = {
  'access-control-allow-origin': '*',
  'access-control-allow-headers': 'authorization, apikey, content-type, x-client-info',
  'content-type': 'application/json; charset=utf-8',
  'cache-control': 'public, max-age=15',
};
const cache = new Map<string, { t: number; b: string }>();
const out = (o: unknown, status = 200) => new Response(JSON.stringify(o), { status, headers: H });

Deno.serve(async (req) => {
  if (req.method === 'OPTIONS') return new Response('ok', { headers: H });
  const q = new URL(req.url).searchParams;
  const city = q.get('city') ?? '', node = q.get('node') ?? '';
  if (!/^\d{2,6}$/.test(city) || !/^[A-Za-z0-9_]{3,24}$/.test(node)) return out({ error: '정류장 정보가 이상해요' }, 400);
  if (!KEY) return out({ error: '인증키가 설정되지 않았어요' }, 500);
  const k = city + ':' + node, c = cache.get(k);
  if (c && Date.now() - c.t < 20000) return new Response(c.b, { headers: H });
  const p = new URLSearchParams({ cityCode: city, nodeId: node, _type: 'json', numOfRows: '60', pageNo: '1' });
  const bases = ['http://apis.data.go.kr', 'https://apis.data.go.kr'];
  let txt = '';
  for (const b of bases) {
    try {
      const r = await fetch(`${b}/1613000/ArvlInfoInqireService/getSttnAcctoArvlPrearngeInfoList?serviceKey=${KEY}&${p}`, { signal: AbortSignal.timeout(8000) });
      txt = await r.text(); if (txt) break;
    } catch (_) { /* 다음 주소로 */ }
  }
  let d: any;
  try { d = JSON.parse(txt); } catch { return out({ error: '버스 정보를 받지 못했어요', raw: txt.slice(0, 120) }, 502); }
  const h = d?.response?.header ?? {};
  if (h.resultCode && !['00', '0000'].includes(String(h.resultCode))) return out({ error: '버스 정보 오류 ' + h.resultCode + ' ' + (h.resultMsg ?? '') }, 502);
  let it = d?.response?.body?.items?.item ?? [];
  if (!Array.isArray(it)) it = [it];
  const list = it.map((x: any) => ({ no: String(x.routeno ?? ''), t: +x.arrtime || 0, n: +x.arrprevstationcnt || 0, tp: String(x.routetp ?? '') }))
    .filter((x: any) => x.no).sort((a: any, b: any) => a.t - b.t);
  const body = JSON.stringify({ at: Date.now(), list });
  if (cache.size > 3000) cache.clear();
  cache.set(k, { t: Date.now(), b: body });
  return new Response(body, { headers: H });
});
