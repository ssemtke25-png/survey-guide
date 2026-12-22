// 실시간 눈·비 (지도 단추 「눈·비」) : 누르면 지도가 회색으로 가라앉고 경북 관측 지점이 동그라미로 떠요 (눈 파랑 · 비 초록)
//   자료 : snow.json (적설관측) · rain.json (AWS 매분 강수) — 저장소 「wx」의 Actions 가 10분마다 받아 github.io/wx/ 에 둠 · 못 받으면 여기 data/wx/ 의 것
//   처음은 경북 · 「전국」을 누르면 data/wx/*_all.json 을 그때 받아 전국으로 바뀜
//   github.io 의 파일만 읽어서 행정망에서도 보임 · 켜 둔 동안 5분마다 새 값 확인 · 자세한 표·하루 흐름은 wx.html
//   아이콘을 누르면 왼쪽 칸이 그 지점 상세로 바뀜 (눈·비·기온·적설 흐름·가까운 CCTV) · 아이콘을 눌러도 밑의 땅은 안 잡힘
//   쓰는 법 : SNOWMAP.attach(map, 버튼, {tip})
(function () {
  const KR = [[33.1, 125.2], [38.6, 130.9]], GB = [[35.55, 127.78], [37.2, 129.62]];   // 경북 본토 (울릉은 오른쪽에)
  const f1 = v => v == null ? '-' : (Math.round(v * 10) / 10).toFixed(1);
  const ymd = t => t ? `${+t.slice(4, 6)}. ${+t.slice(6, 8)}. ${t.slice(8, 10)}:${t.slice(10, 12)}` : '';
  const C2N = { '47111': '포항시', '47113': '포항시', '47130': '경주시', '47150': '김천시', '47170': '안동시', '47190': '구미시', '47210': '영주시', '47230': '영천시', '47250': '상주시', '47280': '문경시', '47290': '경산시', '47730': '의성군', '47750': '청송군', '47760': '영양군', '47770': '영덕군', '47820': '청도군', '47830': '고령군', '47840': '성주군', '47850': '칠곡군', '47900': '예천군', '47920': '봉화군', '47930': '울진군', '47940': '울릉군' };
  // 자료 하나 받기 : 10분마다 새로 오는 ../wx/ 먼저 → 없거나 오래됐으면 data/wx/ 와 견주어 새것을 씀
  let deadTill = 0;
  const raw = u => fetch(u + '?t=' + Date.now(), { cache: 'no-store' }).then(r => r.ok ? r.json() : null).catch(() => null);
  const last = d => { const t = d && d.tm; return (Array.isArray(t) ? t[t.length - 1] : t) || '' };
  const mins = t => (Date.now() - Date.UTC(+t.slice(0, 4), t.slice(4, 6) - 1, +t.slice(6, 8), t.slice(8, 10) - 9, +t.slice(10, 12))) / 6e4;   // 몇 분 전 관측인지
  async function get(f) {
    const a = Date.now() < deadTill ? null : await raw('../wx/' + f + '.json'); if (!a) { if (Date.now() >= deadTill) deadTill = Date.now() + 6e5 }
    if (a && mins(last(a)) < 130) return a;
    const b = await raw('data/wx/' + f + '.json'); return !a || (b && last(b) > last(a)) ? b || a : a;
  }
  const NAT = {};   // 전국 시군구 이름 (data/sgg.geojson 에서) : 코드 → '강원 춘천시'
  const names = g => g.features.forEach(f => { const p = f.properties; NAT[p.c] = p.n === p.s || p.s === '세종' ? p.s : p.s + ' ' + p.n });
  const sgOf = s => { const c = (s.law || '').slice(0, 5); return C2N[c] || NAT[c] || NAT[c.slice(0, 4) + '0'] || '' };
  const hx = H => { if (H && H.zero) { H.zero.forEach(k => H.v[k] = H.tm.map(() => 0)); delete H.zero } return H };   // 내내 0 인 곳은 번호만 옴
  const dir = d => d == null ? '' : ['북', '북북동', '북동', '동북동', '동', '동남동', '남동', '남남동', '남', '남남서', '남서', '서남서', '서', '서북서', '북서', '북북서'][Math.round(d / 22.5) % 16] + '풍';
  const dl = v => v == null ? '<span style="font-weight:400;color:#8b93a7">자료 없음</span>' : Math.abs(v) < .05 ? '변화 없음' : (v > 0 ? '+' : '-') + f1(Math.abs(v)) + 'cm';
  // 한 지점의 순위·변화·시간별·가까운 관측소 (지도 상세 칸과 보고서가 같이 씀)
  function info(stn, D, RN, H, AH) {
    const o = { hours: [], near: [] }, g = z => `${+z.slice(6, 8)}일 ${+z.slice(8, 10)}시`, L0 = (D || RN).list, s = L0.find(q => q.stn === stn);
    if (D) { const w = D.list.filter(q => q.sd != null), me = w.find(q => q.stn === stn); o.nob = w.length; if (me && me.sd > 0) o.rank = 1 + w.filter(q => q.sd > me.sd).length }
    const ago = (t, h) => { const d = new Date(Date.UTC(+t.slice(0, 4), t.slice(4, 6) - 1, +t.slice(6, 8), +t.slice(8, 10) - h)); return d.toISOString().slice(0, 13).replace(/[-T]/g, '') + '00' };
    const v = H && H.v[stn], M = {};
    if (v && H.tm.length) {
      H.tm.forEach((t, i) => M[t] = v[i]); const z = H.tm[H.tm.length - 1], n = M[z], df = h => { const p = M[ago(z, h)]; return n == null || p == null ? null : n - p };
      o.d1 = df(1); o.d3 = df(3); o.d24 = df(24); o.span = v.filter(x => x != null).length; let k = -1; v.forEach((x, i) => { if (x > 0 && (k < 0 || x > v[k])) k = i }); if (k >= 0) o.max = { t: g(H.tm[k]), v: v[k] };
    }
    const A = {}; if (AH && AH.ta[stn]) { AH.tm.forEach((t, i) => A[t] = [AH.ta[stn][i], AH.r1[stn][i]]); const w = AH.ta[stn].filter(x => x != null); if (w.length) { o.lo = Math.min(...w); o.hi = Math.max(...w) } }
    o.hours = [...new Set([...Object.keys(M), ...Object.keys(A)])].sort().reverse().slice(0, 25).map(t => ({ t: g(t), sd: M[t], ta: A[t] && A[t][0], r1: A[t] && A[t][1] }));
    if (s && D) o.near = D.list.filter(q => q.stn !== stn && q.lat != null).map(q => ({ s: q, r: RN && RN.list.find(z => z.stn === q.stn), km: Math.hypot((q.lat - s.lat) * 111, (q.lon - s.lon) * 111 * Math.cos(s.lat * Math.PI / 180)) })).sort((a, b) => a.km - b.km);
    return o;
  }
  function css() {
    if (document.getElementById('snowcss')) return;
    const st = document.createElement('style'); st.id = 'snowcss';
    st.textContent = '.snowp{position:absolute;left:12px;bottom:calc(24px + env(safe-area-inset-bottom));z-index:900;width:290px;max-width:calc(100% - 24px);background:#fff;color:#17203a;border-radius:12px;box-shadow:0 4px 18px rgba(0,0,0,.25);padding:12px 14px;font-size:14px;line-height:1.45}'
      + '.snowp h3{margin:0 0 2px;font-size:16px;display:flex;align-items:center;gap:8px}.snowp h3 small{font-weight:400;color:#5b6580;font-size:12.5px}.snowp h3 button{margin-left:auto;border:0;background:none;font-size:18px;cursor:pointer;color:#5b6580;padding:2px 6px}'
      + '.snowp .sg{display:grid;grid-template-columns:auto 1fr 1fr;gap:4px 0;margin:8px 0;align-items:center}.snowp .sg span{font-size:12.5px;color:#5b6580;padding-right:8px}.snowp .sg button{border:1px solid #d9deea;background:#fff;padding:7px 4px;font:700 13px inherit;font-family:inherit;color:#5b6580;cursor:pointer}.snowp .sg button:nth-child(3n){border-left:0}.snowp .sg button[aria-pressed=true]{background:#17203a;color:#fff;border-color:#17203a}'
      + '.snowp .bg{font-size:30px;font-weight:900;letter-spacing:-.02em;line-height:1.1}.snowp .bg small{font-size:14px;font-weight:500;color:#5b6580;margin-left:3px}.snowp .mt{color:#5b6580;font-size:12.5px;margin-bottom:6px}'
      + '.snowp ol{margin:0;padding:0;list-style:none}.snowp li{display:flex;gap:8px;padding:4px 0;border-top:1px solid #eef0f4;cursor:pointer}.snowp li b{margin-left:auto}.snowp li span{color:#5b6580;font-size:12.5px}'
      + '.snowp a{display:block;margin-top:8px;font-weight:700;color:#1f4fbf;text-decoration:none;font-size:13.5px}.snowp .nt{font-size:11.5px;color:#8b93a7;margin-top:6px}'
      + '.wxfall{pointer-events:none}.wxfall i{position:absolute;top:0;font-style:normal;animation:wxf 1.4s linear infinite;opacity:0}'
      + '.wxfall.s i{width:8px;height:8px;border-radius:50%;background:#fff;box-shadow:0 0 0 2px #1f4fbf;animation-duration:2.6s}'
      + '.wxfall.r i{width:2.5px;height:15px;border-radius:2px;background:#0f8b6d}'
      + '@keyframes wxf{0%{transform:translate(0,0);opacity:0}15%{opacity:1}85%{opacity:1}100%{transform:translate(-8px,58px);opacity:0}}'
      + '.wxfall.s i{animation-name:wxs}@keyframes wxs{0%{transform:translate(0,0);opacity:0}15%{opacity:1}50%{transform:translate(7px,29px)}85%{opacity:1}100%{transform:translate(-4px,58px);opacity:0}}'
      + '@media (prefers-reduced-motion:reduce){.wxfall i{animation:none;opacity:1;top:16px}}'
      + '.wxi{cursor:pointer}.wxi .c{position:absolute;left:50%;top:0;transform:translateX(-50%);border-radius:50%;border:3px solid #fff;box-shadow:0 3px 10px rgba(0,0,0,.45);color:#fff;display:flex;flex-direction:column;align-items:center;justify-content:center;font:900 16px/1 "Malgun Gothic",sans-serif;transition:transform .15s}'
      + '.wxi:hover .c{transform:translateX(-50%) scale(1.1)}.wxi.sel .c{box-shadow:0 0 0 5px #ffd54a,0 3px 12px rgba(0,0,0,.5)}.wxi .c svg{display:block;margin-bottom:1px}.wxi.S .c svg{animation:wxr 14s linear infinite}@keyframes wxr{to{transform:rotate(360deg)}}'
      + '.wxi .n{position:absolute;left:50%;transform:translateX(-50%);white-space:nowrap;background:#fff;color:#17203a;border-radius:7px;padding:2px 7px;font:700 13px/1.35 "Malgun Gothic",sans-serif;box-shadow:0 1px 4px rgba(0,0,0,.35)}'
      + '.wxi .z{position:absolute;left:50%;top:50%;width:13px;height:13px;margin:-7px 0 0 -7px;border-radius:50%;background:#8f99ad;border:2px solid #fff;box-shadow:0 1px 3px rgba(0,0,0,.4)}.wxi:hover .z{background:#17203a}.wxi.sel .z{box-shadow:0 0 0 4px #ffd54a}.wxi .z.no{background:transparent}'
      + '.snowp{max-height:calc(100% - 190px);overflow:auto}.snowp .bt{position:sticky;top:-12px;z-index:2;display:block;width:calc(100% + 28px);margin:-12px -14px 10px;border:0;border-bottom:1px solid #d9deea;background:#eef3fc;color:#1f4fbf;font:700 14.5px inherit;font-family:inherit;padding:11px 14px;text-align:left;cursor:pointer}'
      + '.snowp.dt{width:370px}.snowp h4{margin:14px 0 2px;font-size:14px;border-left:4px solid #1f4fbf;padding-left:7px}.snowp .bs{display:grid;grid-template-columns:1fr 1fr;gap:6px;margin:8px 0 2px}.snowp .bs .cc{margin:0;padding:9px 4px;text-align:center}.snowp a.cc{color:#fff;box-sizing:border-box}.snowp a.cc.rp{background:#1f4fbf}.snowp table{width:100%;border-collapse:collapse;font-size:12.5px;margin-top:4px}.snowp th{font-weight:500;color:#5b6580;text-align:right;padding:4px 3px;border-bottom:1.5px solid #17203a}.snowp td{text-align:right;padding:4px 3px;border-bottom:1px solid #eef0f4}.snowp th:first-child,.snowp td:first-child{text-align:left}.snowp tr[data-s]{cursor:pointer}'
      + '.snowp dl{display:grid;grid-template-columns:1fr auto;margin:6px 0 10px}.snowp dt,.snowp dd{margin:0;padding:6px 0;border-top:1px solid #eef0f4}.snowp dt{color:#5b6580}.snowp dd{font-weight:700;text-align:right}'
      + '.snowp .cc{width:100%;border:0;border-radius:8px;background:#17203a;color:#fff;font:700 14px inherit;font-family:inherit;padding:10px;cursor:pointer;margin-top:8px}.snowp svg.h{width:100%;display:block}.snowp svg.h text{font-size:11px;fill:#5b6580}'
      + '.snowp .lg{display:flex;font-size:11px;color:#fff;margin:2px 0 6px;font-weight:700}.snowp .lg i{flex:1;font-style:normal;text-align:center;padding:2px 0}'
      + '@media (max-width:860px) and (orientation:portrait){.snowp,.snowp.dt{bottom:calc(178px + env(safe-area-inset-bottom));max-height:44%;width:calc(100% - 24px)}.snowp.mini{max-height:128px;overflow:hidden}}'
      + '@media (max-height:520px) and (orientation:landscape){.snowp,.snowp.dt{left:8px;bottom:8px;width:226px;max-height:calc(100% - 66px);padding:8px 10px}.snowp.dt{width:250px}.snowp .bt{width:calc(100% + 20px);margin:-8px -10px 8px;top:-8px;padding:8px 10px}.snowp .sg{margin:5px 0}.snowp .sg button{padding:5px 2px;font-size:12px}.snowp .sg span{font-size:11.5px;padding-right:5px}.snowp h3{font-size:14px;gap:5px;white-space:nowrap}.snowp h3 small{font-size:10.5px;overflow:hidden;text-overflow:ellipsis}.snowp h3 button{font-size:15px;padding:2px}.snowp .bg{font-size:24px}.snowp.mini{display:none}.wxon .tip{display:none!important}}'   // 눕힌 폰 : 칸을 좁게, 영상 볼 때는 잠깐 숨김
      + '@media (min-width:861px),(orientation:landscape){.wxon .tip{left:396px!important;max-width:calc(100% - 640px)}}'   // 안내 글이 눈·비 칸 뒤에 숨지 않게
      + '@media (prefers-reduced-motion:reduce){.wxi.S .c svg{animation:none}}';
    document.head.appendChild(st);
  }
  function attach(map, btn, opt) {
    opt = opt || {};
    if (!btn || !window.L) return;
    css();
    const MODE = { sd: ['지금 쌓인 눈', 'cm', 'S'], sd24: ['24시간 새로 온 눈', 'cm', 'S'], r60: ['1시간 비', 'mm', 'R'], rday: ['오늘 내린 비', 'mm', 'R'] };
    const layer = L.layerGroup(); let on = false, D = null, RN = null, tried = false, mode = 'sd', timer = 0, back = null, panel = null, sgg = null;
    const tiles = () => map.getPane('tilePane');
    function dim(x) { const p = tiles(); if (p) p.style.filter = x ? 'grayscale(1) brightness(1.06) contrast(.8)' : '' }
    // 양에 따라 다섯 색 (눈 cm · 비 mm : 1 미만 / 1~5 / 5~10 / 10~20 / 20 이상)
    const STEP = [1, 5, 10, 20], COL = { S: ['#5b98dc', '#2f74d0', '#1f4fbf', '#5b2fb5', '#a81f73'], R: ['#2f9f82', '#0f7f63', '#0a6b8f', '#1f4fbf', '#6d2fb5'] };
    const lv = x => STEP.filter(t => x >= t).length;
    const FLK = z => `<svg width="${z}" height="${z}" viewBox="0 0 24 24" fill="none" stroke="#fff" stroke-width="2.2" stroke-linecap="round"><path d="M12 2v20M3.3 7l17.4 10M20.7 7L3.3 17M9.5 3.5L12 6l2.5-2.5M9.5 20.5L12 18l2.5 2.5M3 10.3l3.4-.9-.9-3.4M21 13.7l-3.4.9.9 3.4M21 10.3l-3.4-.9.9-3.4M3 13.7l3.4.9-.9 3.4"/></svg>`;
    const DRP = z => `<svg width="${z}" height="${z}" viewBox="0 0 24 24" fill="#fff"><path d="M12 2.5S5 11 5 15.5a7 7 0 0 0 14 0C19 11 12 2.5 12 2.5z"/></svg>`;
    let sel = null, cvt = '', H = null, AH = null, reg = 'gb', geo = null;
    let part = { S: false, R: false };   // 전국 자료가 아직 없으면 경북 것이라도 대신 보여 줌
    const sfx = () => reg === 'all' && !part.S ? '_all' : '', RNM = () => reg === 'all' && !part[MODE[mode][2]] ? '전국' : '경북';
    function draw() {
      layer.clearLayers(); const X = cur(); if (sgg) sgg.addTo(layer); if (!X) { side(); return }
      const u = MODE[mode][1], K = MODE[mode][2], v = s => s[mode] || 0, far = map.getZoom() <= 8, put = [], dots = new Set();
      X.list.filter(s => s.lat != null && s.lon != null).sort((a, b) => (b.stn === sel) - (a.stn === sel) || v(b) - v(a)).forEach((s, k) => {
        const x = v(s), p = map.latLngToLayerPoint([s.lat, s.lon]); let ic;
        const nat = far && reg === 'all', d = nat ? 38 + lv(x) * 3 : (far ? 46 : 58) + lv(x) * (far ? 4 : 6);
        const hit = put.some(q => Math.hypot(q.x - p.x, q.y - p.y) < (q.d + d) * .42);   // 겹치면 많은 곳만 크게, 나머지는 점 (확대하면 다 커짐)
        if (x > 0 && !hit) { put.push({ x: p.x, y: p.y, d });
          ic = L.divIcon({ className: 'wxi ' + K + (s.stn === sel ? ' sel' : ''), iconSize: [d, d + 24], iconAnchor: [d / 2, d / 2], html: `<div class="c" style="width:${d}px;height:${d}px;background:${COL[K][lv(x)]};font-size:${nat ? 12 : far ? 14 : 17}px">${K === 'S' ? FLK(d * .34) : DRP(d * .32)}${f1(x)}</div><div class="n" style="top:${d + 3}px">${s.name}</div>` });
        } else if (x > 0 && !put.some(q => Math.hypot(q.x - p.x, q.y - p.y) < (q.d + 24) * .4)) {   // 이름까지 넣을 자리는 없어도 작은 아이콘은 남김 (어디를 확대할지 보이게)
          put.push({ x: p.x, y: p.y, d: 24 });
          ic = L.divIcon({ className: 'wxi ' + K + (s.stn === sel ? ' sel' : ''), iconSize: [24, 24], iconAnchor: [12, 12], html: `<div class="c" style="width:24px;height:24px;border-width:2px;box-sizing:border-box;background:${COL[K][lv(x)]}">${K === 'S' ? FLK(13) : DRP(12)}</div>` });
        } else {
          if (reg === 'all' && s.stn !== sel) { const g = map.getZoom() <= 8 ? 20 : 12, q = Math.round(p.x / g) + '_' + Math.round(p.y / g); if (dots.has(q)) return; dots.add(q) }   // 전국은 점이 빽빽해서 겹치는 점은 빼고 확대하면 보임
          ic = L.divIcon({ className: 'wxi' + (s.stn === sel ? ' sel' : ''), iconSize: [28, 28], iconAnchor: [14, 14], html: `<div class="z${s[mode] == null ? ' no' : ''}"${x > 0 ? ` style="background:${COL[K][lv(x)]}"` : ''}></div>` }) }
        L.marker([s.lat, s.lon], { icon: ic, title: `${s.name} ${s[mode] == null ? '관측값 없음' : f1(x) + u} · 누르면 자세히`, zIndexOffset: { 28: x > 0 ? 3000 : 1000, 24: 5000 }[ic.options.iconSize[0]] || 9000 - k, bubblingMouseEvents: false })
          .on('click', e => { L.DomEvent.stop(e.originalEvent || e); open(s.stn) }).addTo(layer);
      });
      falling();
      side();
    }
    map.on('zoomend', () => { if (on) draw() });
    function open(stn) {   // 지점 상세
      sel = stn; const s = [D, RN].map(X => X && X.list.find(q => q.stn === stn)).find(Boolean); if (!s) { sel = null; return }
      window.__wxAt = [s.lat, s.lon]; cvt = ''; if (window.CCTV && CCTV.warm) CCTV.warm(window.__wxAt); draw(); if (panel) panel.scrollTop = 0;
      window.__T && __T('눈·비 지점', { 지점: s.name });
      const rq = reg; if (!H) Promise.all([get('snow_hist' + sfx()), get('aws_hist' + sfx())]).then(([a, b]) => { if (rq !== reg) return; H = hx(a); AH = b; if (on && sel) side() });
    }
    function shut() { sel = null; window.__wxAt = null; if (on) draw() }
    function graph(stn) {   // 적설 흐름 (한 시간마다)
      const v = H && H.v[stn], n = v ? v.filter(x => x != null).length : 0; if (n < 2) return '<div class="mt">적설 흐름은 자료가 조금 더 쌓이면 보여요</div>';
      const t = H.tm, W = 262, h = 108, l = 26, b = 20, N = v.length, mx = Math.max(1, ...v.map(x => x || 0)), X = i => l + (W - l - 6) * i / (N - 1), Y = x => 8 + (h - b - 8) * (1 - x / mx); let d = '';
      v.forEach((x, i) => { if (x != null) d += (d ? 'L' : 'M') + X(i).toFixed(1) + ',' + Y(x).toFixed(1) });
      const g = z => `${+z.slice(6, 8)}일 ${+z.slice(8, 10)}시`, top = v.indexOf(Math.max(...v.map(x => x == null ? -1 : x)));
      return `<svg class="h" viewBox="0 0 ${W} ${h}"><line x1="${l}" x2="${W - 6}" y1="${Y(0)}" y2="${Y(0)}" stroke="#d9deea"/><text x="${l - 4}" y="${Y(mx) + 4}" text-anchor="end">${f1(mx)}</text><text x="${l - 4}" y="${Y(0) + 4}" text-anchor="end">0</text><path d="${d}" fill="none" stroke="#1f4fbf" stroke-width="2.5" stroke-linejoin="round"/><text x="${l}" y="${h - 4}">${g(t[0])}</text><text x="${W - 6}" y="${h - 4}" text-anchor="end">${g(t[N - 1])}</text></svg>`
        + `<div class="mt">${v[top] > 0 ? `이 기간 가장 많이 쌓인 때 ${g(t[top])} · ${f1(v[top])}cm` : '이 기간에는 쌓인 눈이 없어요'}</div>`;
    }
    function detail() {
      const a = D && D.list.find(q => q.stn === sel), r = RN && RN.list.find(q => q.stn === sel), s = a || r, I = info(sel, D, RN, H, AH), no = '<span style="font-weight:400;color:#8b93a7">관측 없음</span>';
      const c = (v, u) => v == null ? no : f1(v) + u, row = (k, v) => `<dt>${k}</dt><dd>${v}</dd>`, cb = document.getElementById('bCctv'), cct = cb && window.ITS_KEY;
      panel.classList.add('dt');
      panel.innerHTML = `<button type="button" class="bt">← 실시간 눈·비 (${RNM()} 전체)</button><h3>${s.name} <small>${sgOf(s)}${s.ht != null ? ' · 해발 ' + Math.round(s.ht) + 'm' : ''}</small><button type="button" aria-label="상세 닫기">✕</button></h3>`
        + `<div class="bg">${a && a.sd != null ? f1(a.sd) : '-'}<small>cm 쌓여 있음</small></div><div class="mt">${a ? ymd(D.tm) + ' 관측' : ''}${I.rank ? ` · ${RNM()} ${I.nob}곳 중 ${I.rank}번째로 많음` : ''}</div>`
        + `<div class="bs"${cct ? '' : ' style="grid-template-columns:1fr"'}><a class="cc rp" target="_blank" rel="noopener" href="wx_report.html${reg === 'all' && !part.S ? '?r=all' : ''}#${s.stn}">🖨 보고서 출력</a>${cct ? `<button type="button" class="cc cv">${cvt === '…' ? 'CCTV 찾는 중…' : '가까운 CCTV'}</button>` : ''}</div><div class="mt cvm">${cvt && cvt !== '…' ? '📹 ' + cvt.replace(/</g, '&lt;') : ''}</div>`
        + (a ? `<h4>눈 <span style="font-weight:400;font-size:12px;color:#5b6580">${ymd(D.tm)} 관측 · 1시간마다</span></h4><dl>` + row('최근 3시간 새 눈', c(a.sd3, 'cm')) + row('24시간 새 눈', c(a.sd24, 'cm')) + row('오늘 새 눈', c(a.sdday, 'cm')) + row('쌓인 눈 변화 · 1시간 전보다', dl(I.d1)) + row('3시간 전보다', dl(I.d3)) + row('24시간 전보다', dl(I.d24)) + row(I.span > 1 ? `최근 ${I.span}시간 가장 많이 쌓인 때` : '가장 많이 쌓인 때', I.span > 1 ? (I.max ? `${I.max.t} · ${f1(I.max.v)}cm` : '쌓인 눈 없음') : dl(null)) + '</dl>' : '')
        + graph(sel)
        + (r ? `<h4>비 <span style="font-weight:400;font-size:12px;color:#5b6580">${ymd(RN.tm)} 관측 · 10분마다</span></h4><dl>` + row('지금', r.re === 1 ? '내리는 중' : r.r15 == null ? no : '안 내림') + row('15분', c(r.r15, 'mm')) + row('1시간', c(r.r60, 'mm')) + row('12시간', c(r.r12, 'mm')) + row('오늘', c(r.rday, 'mm')) + '</dl>'
          + '<h4>기온 · 지면 · 바람</h4><dl>' + row('기온', c(r.ta, '℃')) + row('지면온도', c(r.ts, '℃') + (r.ts != null && r.ts <= 0 ? ' <span style="color:#d7262b">영하</span>' : '')) + row('풀밭 위 온도(초상온도)', c(r.tg, '℃')) + row('최근 24시간 최저 · 최고', I.lo == null ? no : `${f1(I.lo)} · ${f1(I.hi)}℃`) + row('습도', r.hm == null ? no : Math.round(r.hm) + '%') + row('이슬점', c(r.td, '℃')) + row('바람(10분 평균)', r.ws == null ? no : `${dir(r.wd)} ${f1(r.ws)}m/s`) + row('순간 최대 바람', c(r.wss, 'm/s')) + row('해면기압', c(r.ps, 'hPa')) + '</dl>' : '<div class="mt">이 지점은 비·기온 자료가 없어요</div>')
        + (I.hours.length ? '<h4>시간별</h4><table><tr><th>시각</th><th>쌓인 눈</th><th>1시간 비</th><th>기온</th></tr>' + I.hours.slice(0, 12).map(q => `<tr><td>${q.t}</td><td>${q.sd == null ? '-' : f1(q.sd) + 'cm'}</td><td>${q.r1 == null ? '-' : f1(q.r1) + 'mm'}</td><td>${q.ta == null ? '-' : f1(q.ta) + '℃'}</td></tr>`).join('') + '</table><div class="nt">24시간 전체는 보고서에 있어요</div>' : '')
        + '<h4>가까운 관측소</h4><table><tr><th>지점</th><th>거리</th><th>쌓인 눈</th><th>1시간 비</th></tr>' + I.near.slice(0, 5).map(q => `<tr data-s="${q.s.stn}"><td>${q.s.name} <span style="color:#5b6580">${sgOf(q.s)}</span></td><td>${q.km.toFixed(0)}km</td><td>${f1(q.s.sd)}cm</td><td>${q.r ? f1(q.r.r60) + 'mm' : '-'}</td></tr>`).join('') + '</table>'
        + `<h4>관측소</h4><dl>${row('지점번호', s.stn)}${row('위치', s.lat.toFixed(4) + ', ' + s.lon.toFixed(4))}${s.ht != null ? row('해발고도', f1(s.ht) + 'm') : ''}</dl>`
        + `<div class="nt">기상청 API허브 적설관측 ${a ? ymd(D.tm) : ''}${r ? ' · AWS ' + ymd(RN.tm) : ''} · 관측소 자리의 값이라 주변 도로·마을과 다를 수 있어요</div>`;
      panel.querySelector('h3 button').onclick = shut; panel.querySelector('.bt').onclick = () => { shut(); fly() };
      panel.querySelectorAll('tr[data-s]').forEach(t => t.onclick = () => { const q = D.list.find(x => x.stn === t.dataset.s); if (q) { map.panTo([q.lat, q.lon]); open(q.stn) } });
      const cc = panel.querySelector('.cv'); if (cc) cc.onclick = async () => {
        if (cvt === '…') return; if (!(window.CCTV && CCTV.go)) { cb.click(); return }
        const me = sel, say = t => { cvt = t; if (on && sel === me) side() }; say('…'); const r = await CCTV.go().catch(() => null); if (sel === me) say(r ? r.t : '');
      };
    }
    // 지금 비·눈이 감지된 지점(AWS 강수감지 RE=1) 위에 내리는 모양 : 24시간 새 눈이 있거나 기온 1℃ 이하면 눈, 아니면 비 (모양은 짐작)
    function falling() {
      if (!RN) return; const sn = {}; if (D) D.list.forEach(s => sn[s.stn] = s);
      const near = [];   // 많이 오는 곳부터 · 가까이 붙은 곳은 하나만 · 40곳까지 (느려지지 않게)
      RN.list.filter(s => s.re === 1 && s.lat != null).sort((a, b) => (b.r15 || 0) - (a.r15 || 0)).forEach(s => {
        const p = map.latLngToLayerPoint([s.lat, s.lon]); if (near.length >= 40 || near.some(q => Math.hypot(q.x - p.x, q.y - p.y) < 42)) return; near.push(p);
        const snow = (sn[s.stn] && sn[s.stn].sd24 > 0) || (s.ta != null && s.ta <= 1), n = snow ? 10 : 13;
        let h = ''; for (let i = 0; i < n; i++) h += `<i style="left:${4 + (i * 37) % 66}px;animation-delay:${(-(i * 0.47) % (snow ? 2.6 : 1.4)).toFixed(2)}s"></i>`;
        L.marker([s.lat, s.lon], { interactive: false, keyboard: false, icon: L.divIcon({ className: 'wxfall ' + (snow ? 's' : 'r'), html: h, iconSize: [74, 64], iconAnchor: [37, 62] }) }).addTo(layer);
      });
    }
    function cur() { return MODE[mode][2] === 'S' ? D : RN }
    function side() {
      if (!panel) { panel = document.createElement('div'); panel.className = 'snowp'; map.getContainer().appendChild(panel); L.DomEvent.disableClickPropagation(panel); L.DomEvent.disableScrollPropagation(panel);
        panel.addEventListener('click', e => e.stopPropagation()) }   // 누르면 칸 내용이 새로 그려져서, 이게 없으면 클릭이 밑의 지도로 새어 땅이 잡힘
      if (sel) return detail();
      panel.classList.remove('dt');
      const X = cur(), u = MODE[mode][1], S = MODE[mode][2] === 'S', v = s => s[mode] || 0, have = X ? X.list.filter(s => v(s) > 0).sort((a, b) => v(b) - v(a)) : [];
      const LB = { sd: '지금 쌓인 눈', sd24: '24시간 새 눈', r60: '1시간', rday: '오늘' }, b = m => `<button type="button" data-m="${m}" aria-pressed="${mode === m}">${LB[m]}</button>`;
      let h = `<h3>실시간 눈·비 <small>${X ? ymd(X.tm) + ' 관측' : tried ? '자료 없음' : '불러오는 중…'}</small><button type="button" aria-label="끄기">✕</button></h3>`
        + `<div class="sg rg"><span>지역</span><button type="button" data-r="gb" aria-pressed="${reg === 'gb'}">경북</button><button type="button" data-r="all" aria-pressed="${reg === 'all'}">전국</button></div>`
        + `<div class="sg"><span>눈</span>${b('sd')}${b('sd24')}<span>비</span>${b('r60')}${b('rday')}</div>`;
      if (X && reg === 'all' && part[MODE[mode][2]]) h += '<div class="mt" style="color:#d7262b;font-weight:700">전국 자료가 아직 없어 경북만 보여 드려요. 들어오면 저절로 바뀌어요.</div>';
      if (X) {
        const m = Math.max(0, Math.round(mins(X.tm))), late = m > (S ? 150 : 50), ago = m < 60 ? m + '분 전' : `${Math.floor(m / 60)}시간 ${m % 60 ? m % 60 + '분 ' : ''}전`;   // 쌓인 눈은 한 시간마다, 비는 매분 관측
        h += `<div class="mt"${late ? ' style="color:#d7262b;font-weight:700"' : ''}>${ago} 관측${late ? ' · 새 자료를 아직 못 받았어요' : S ? ' · 쌓인 눈은 한 시간마다 관측' : ''}</div>`;
        h += have.length ? `<div class="bg">${f1(v(have[0]))}<small>${u}</small></div><div class="mt">${MODE[mode][0]} · 가장 많은 곳 ${have[0].name} · ${have.length}곳 / ${RNM()} ${X.list.length}곳</div>`
          + '<ol>' + have.slice(0, reg === 'all' ? 10 : 5).map(s => `<li data-s="${s.stn}">${s.name}<span>${sgOf(s)}</span><b>${f1(v(s))}${u}</b></li>`).join('') + '</ol>'
          : X.list.some(s => s[mode] != null) ? `<div class="bg">0<small>${u}</small></div><div class="mt">${MODE[mode][0]} · ${RNM()} 관측 ${X.list.filter(s => s[mode] != null).length}곳 모두 0${u}</div>`
          : '<div class="mt" style="color:#d7262b;font-weight:700">관측값이 비어 있어요 (0이라는 뜻이 아니에요)</div>';
        const K = MODE[mode][2]; h += '<div class="lg">' + ['1 미만', '1~5', '5~10', '10~20', '20 이상'].map((t, i) => `<i style="background:${COL[K][i]}">${t}</i>`).join('') + '</div>';
        if (RN) { const re = RN.list.filter(s => s.re === 1).length; h += `<div class="mt">지금 비·눈이 내리는 곳 ${re}곳 (최근 15분 강수 기준${re ? ' · 눈인지 비인지는 기온으로 짐작' : ''})</div>` }
      } else if (tried) h += `<div class="mt" style="color:#d7262b;font-weight:700">${RNM()} ${S ? '눈' : '비'} 자료를 아직 받지 못했어요. 조금 뒤에 다시 눌러 주세요.</div>`;
      h += '<a class="cc rp" style="color:#fff;text-align:center;font-size:14px" target="_blank" rel="noopener" href="wx_report.html' + (reg === 'all' && !part.S ? '?r=all' : '') + '">🖨 ' + RNM() + ' 눈·비 보고서 출력</a>' + (reg === 'all' ? '' : '<a href="wx.html">지점별 표 · 하루 흐름 보기 →</a>') + '<div class="nt">' + (S ? '기상청 적설관측 · 적설계 자리의 값' : '기상청 AWS 매분자료 · 관측소 자리의 값') + ' · 10분마다 받음 · 참고용이니 재난 상황은 기상청 특보·재난문자를 먼저 보세요</div>';
      panel.innerHTML = h;
      panel.querySelector('h3 button').onclick = () => toggle(false);
      panel.querySelectorAll('.sg button[data-m]').forEach(b => b.onclick = () => { mode = b.dataset.m; draw() });
      panel.querySelectorAll('.rg button').forEach(b => b.onclick = () => region(b.dataset.r));
      panel.querySelectorAll('li').forEach(li => li.onclick = () => { const s = cur().list.find(x => x.stn === li.dataset.s); if (s) { map.setView([s.lat, s.lon], Math.max(map.getZoom(), 11)); open(s.stn) } });
    }
    function fly() {
      const c = map.getContainer(), low = c.clientHeight < 480, wide = low || c.clientWidth > 700;   // 넓은 화면은 왼쪽 안내 칸만큼, 세운 폰은 아래만큼 비켜서 · 눕힌 폰(low)은 낮아서 왼쪽으로
      map.flyToBounds(reg === 'all' ? KR : GB, { duration: .8, paddingTopLeft: low ? [Math.min(240, c.clientWidth * .5), 8] : wide ? [300, 10] : [10, 10], paddingBottomRight: wide ? [10, 10] : [10, 370] });
    }
    function region(r) {   // 경북 ↔ 전국
      if (r === reg) return; reg = r; part = { S: false, R: false }; tried = false; D = RN = H = AH = null; sel = null; window.__wxAt = null; sgg = null;
      draw(); fly(); outline(); load(); window.__T && __T('눈·비 지역', { 지역: RNM() });
    }
    async function load() {
      const rq = reg;
      try {
        const one = async f => { if (rq !== 'all') return [await get(f), false]; const z = await get(f + '_all'); return z ? [z, false] : [await get(f), true] };
        const [[a, pa], [b, pb]] = await Promise.all([one('snow'), one('rain')]);
        if (rq !== reg) return;   // 받는 사이 지역을 바꿨으면 버림
        if (a && !(pa && D && !part.S)) { D = a; part.S = pa } if (b && !(pb && RN && !part.R)) { RN = b; part.R = pb } H = null; tried = true;   // 전국을 보던 중에 한 번 끊겨도 보던 것을 그대로 둠
      } catch (e) { /* 아래에서 안내 */ }
      if (!D && !RN) opt.tip && opt.tip(RNM() + ' 눈·비 자료를 아직 받지 못했어요');
      if (on) sel ? open(sel) : draw();
    }
    async function outline() {   // 경북 시군 경계를 하얀 선으로
      if (sgg) return;
      try {
        if (!geo) { geo = await (await fetch('data/sgg.geojson')).json(); names(geo) }
        const all = reg === 'all', g = { type: 'FeatureCollection', features: all ? geo.features : geo.features.filter(f => C2N[f.properties.c]) };
        sgg = L.geoJSON(g, { interactive: false, renderer: L.canvas({ padding: .3 }), style: { color: '#fff', weight: all ? .7 : 1.6, fillColor: '#c9d6ee', fillOpacity: .35 } });
        if (on) draw();
      } catch (e) { /* 경계 없이도 됨 */ }
    }
    function toggle(x) {
      on = x == null ? !on : x; btn.setAttribute('aria-pressed', on);
      if (on) {
        back = { c: map.getCenter(), z: map.getZoom() }; dim(true); layer.addTo(map); document.body.classList.add('wxon');
        if (reg !== 'gb') { reg = 'gb'; part = { S: false, R: false }; D = RN = H = AH = null; sgg = null }   // 켤 때는 늘 경북부터
        fly(); side(); outline(); load(); clearInterval(timer); timer = setInterval(() => { if (!document.hidden) load() }, 3 * 60 * 1000);
        window.__T && __T('실시간 눈·비 켬', {});
      } else {
        sel = null; window.__wxAt = null; clearInterval(timer); layer.clearLayers(); map.removeLayer(layer); dim(false); document.body.classList.remove('wxon');
        if (panel) { panel.remove(); panel = null }
        if (back) map.flyTo(back.c, back.z, { duration: .6 });
      }
    }
    btn.addEventListener('click', () => toggle());
    return { toggle };
  }
  window.SNOWMAP = { get, names, hx, attach, info, sgOf, f1, ymd, dir, dl };
})();
