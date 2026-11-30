// 한국 중계소 (Supabase Edge Function · 서울에서 실행)
// GitHub(해외)에서는 국토부·소상공인·브이월드가 막혀서, 이 함수가 서울에서 대신 받아 그대로 돌려줘요.
// 정해진 비밀번호(RELAY_SECRET)를 아는 요청만, 정부 사이트(*.go.kr)와 브이월드만 받아 줘요.
const OK = /(^|\.)go\.kr$|(^|\.)vworld\.kr$/;

Deno.serve(async (req) => {
  const q = new URL(req.url).searchParams;
  const secret = req.headers.get('x-relay-secret') ?? q.get('s') ?? '';
  if (!secret || secret !== Deno.env.get('RELAY_SECRET')) return new Response('비밀번호가 달라요', { status: 403 });

  // 시험용 : ?s=비밀번호&test=1&key=인증키(Encoding) → 어느 나라 IP로 나가는지 + 국토부(안동 2026.10) 응답 앞부분
  if (q.get('test')) {
    const ip = await fetch('https://ipinfo.io/json').then((r) => r.json()).catch((e) => ({ error: String(e) }));
    let rtms = '(key 없음)';
    const key = q.get('key');
    if (key) {
      const p = new URLSearchParams({ serviceKey: key, LAWD_CD: '47170', DEAL_YMD: '202610', numOfRows: '1', pageNo: '1' });
      rtms = await fetch('https://apis.data.go.kr/1613000/RTMSDataSvcAptTrade/getRTMSDataSvcAptTrade?' + p)
        .then((r) => r.text()).then((t) => t.slice(0, 400)).catch((e) => String(e));
    }
    return Response.json({ 나가는IP: ip.ip, 나라: ip.country, 도시: ip.city, 회사: ip.org, 국토부응답: rtms });
  }

  const u = q.get('u') ?? '';
  let t: URL;
  try { t = new URL(u); } catch { return new Response('주소가 없어요', { status: 400 }); }
  if (!OK.test(t.hostname)) return new Response('허용되지 않은 주소', { status: 400 });
  try {
    const r = await fetch(t, { headers: { 'User-Agent': 'Mozilla/5.0 (survey-guide relay)' } });
    return new Response(await r.arrayBuffer(), {
      status: r.status,
      headers: { 'content-type': r.headers.get('content-type') ?? 'text/plain; charset=utf-8' },
    });
  } catch (e) {
    return new Response('중계 실패: ' + String(e), { status: 502 });
  }
});
