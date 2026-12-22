// 고속도로·국도 CCTV (ITS 국가교통정보센터 오픈API) : 지도에 📹 · 누르면 실시간 영상
//   키 : config.js 의 window.ITS_KEY · 넓은 네모 하나로 한 번에 물어봄 (고속도로·국도 1번씩 · 10분 기억 · 9초 안에 답이 없으면 그만)
//   영상 : HLS → 사파리(아이폰)는 그냥 재생, 그 밖은 hls.js 를 처음 누를 때만 불러옴
//   쓰는 법 : CCTV.attach(map, 버튼) · CCTV.warm([위도,경도]) 미리 받아 두기 · CCTV.go() 가까운 곳 찾아 영상까지 열기
(function () {
  const API = 'https://openapi.its.go.kr:9443/cctvInfo', C = {};
  let hlsLib = null;
  const loadHls = () => hlsLib || (hlsLib = new Promise((ok, no) => { const s = document.createElement('script'); s.src = 'https://cdn.jsdelivr.net/npm/hls.js@1.5.17/dist/hls.min.js'; s.onload = () => ok(window.Hls); s.onerror = no; document.head.appendChild(s) }));
  const esc = s => String(s == null ? '' : s).replace(/[&<>"]/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' })[c]);
  // 네모 [남,서,북,동] 안의 목록 : 이미 받은 네모 안이면 다시 묻지 않음 · 실패한 것은 기억하지 않음
  function area(type, b) {
    const now = Date.now(), L0 = C[type] = (C[type] || []).filter(c => now - c.t < 6e5);
    const old = L0.find(c => c.b[0] <= b[0] && c.b[1] <= b[1] && c.b[2] >= b[2] && c.b[3] >= b[3]); if (old) return old.p;
    const q = `apiKey=${encodeURIComponent(window.ITS_KEY || '')}&type=${type}&cctvType=4&minX=${b[1].toFixed(3)}&maxX=${b[3].toFixed(3)}&minY=${b[0].toFixed(3)}&maxY=${b[2].toFixed(3)}&getType=json`;
    const ac = new AbortController(), tm = setTimeout(() => ac.abort(), 9000), c = { t: now, b };
    c.p = fetch(API + '?' + q, { signal: ac.signal }).then(r => { if (!r.ok) throw new Error('HTTP ' + r.status); return r.json() })
      .then(d => [].concat((d && d.response && d.response.data) || []).map(x => ({ n: x.cctvname, x: +x.coordx, y: +x.coordy, u: x.cctvurl, t: type })).filter(x => isFinite(x.x) && isFinite(x.y)))
      .catch(e => { console.warn('CCTV 목록을 못 받음', e); C[type] = C[type].filter(z => z !== c); return null }).finally(() => clearTimeout(tm));
    L0.push(c); return c.p;
  }
  const box = (at, r) => [at[0] - r, at[1] - r * 1.25, at[0] + r, at[1] + r * 1.25], NEAR = .3;   // 약 33km
  // 고속도로·국도를 같이 물어보고, 하나가 먼저 오면 3초만 더 기다림 (한쪽이 느려도 붙잡히지 않게)
  function both(b) {
    return new Promise(ok => { const R = [null, null]; let n = 0, tm = 0;
      ['ex', 'its'].forEach((t, i) => area(t, b).then(v => { R[i] = v; if (++n === 2) { clearTimeout(tm); ok(R) } else if (v && v.length) tm = setTimeout(() => ok(R), 3000) })) });
  }
  const warm = at => { if (window.ITS_KEY && at) { both(box(at, NEAR)); window.Hls || loadHls().catch(() => { hlsLib = null }) } };
  function attach(map, btn, opt) {
    opt = opt || {};
    if (!btn) return;
    if (!window.ITS_KEY) { btn.hidden = true; return }
    const layer = L.layerGroup(); let on = false, seq = 0, find = 0, busy = false, warned = false;
    const icon = L.divIcon({ className: 'cctvi', html: '<span>📹</span>', iconSize: [26, 26], iconAnchor: [13, 13] });
    if (!document.getElementById('cctvcss')) { const st = document.createElement('style'); st.id = 'cctvcss';
      st.textContent = '.cctvi span{display:flex;align-items:center;justify-content:center;width:26px;height:26px;border-radius:50%;background:#1b2340;border:2px solid #fff;box-shadow:0 1px 5px rgba(0,0,0,.5);font-size:13px}'
        + '.cctvpop video{width:300px;max-width:72vw;aspect-ratio:4/3;background:#000;border-radius:6px;display:block}@media(max-height:520px){.cctvpop video{width:210px}.cctvpop .leaflet-popup-content{margin:8px 24px 8px 10px}}.cctvpop b{display:block;margin-bottom:4px}.cctvpop small{color:#666;display:block;margin-top:4px}';
      document.head.appendChild(st) }
    async function load() {
      if (!on || busy) return; const my = ++seq, z = map.getZoom();
      if (z < 10) { layer.clearLayers(); opt.tip && opt.tip('CCTV는 지도를 조금 더 확대하면 보여요'); return }
      const b = map.getBounds(), res = await both([b.getSouth(), b.getWest(), b.getNorth(), b.getEast()]);
      if (my !== seq || !on) return;
      if (res.every(r => r === null) && !warned) { warned = true; opt.tip && opt.tip('CCTV 정보를 지금 받을 수 없어요') }
      layer.clearLayers(); const seen = new Set();
      // 화면에서 30px 안에 겹치면 하나만 (확대하면 다 보임)
      for (const r of res.flat()) { if (!r || !b.contains([r.y, r.x])) continue; const pt = map.latLngToContainerPoint([r.y, r.x]), k = Math.round(pt.x / 30) + '_' + Math.round(pt.y / 30); if (seen.has(k)) continue; seen.add(k);
        L.marker([r.y, r.x], { icon, title: r.n, zIndexOffset: 20000, bubblingMouseEvents: false }).on('click', () => play(r)).addTo(layer) }
    }
    // 눈·비 안내 칸이 떠 있으면 그만큼 비켜서 (넓은 화면은 왼쪽, 폰은 아래)
    function pad() { const m = map.getContainer().getBoundingClientRect(), e = document.querySelector('.snowp'), q = e && e.getBoundingClientRect();
      return !q || !q.width ? m.height < 480 ? [[8, 46], [8, 4]] : [[20, 90], [20, 20]] : q.width < m.width * .6 ? [[q.right - m.left + 20, 90], [20, 20]] : [[10, 115], [10, Math.max(20, m.bottom - q.top + 10)]] }
    async function play(r) {
      const mini = x => { const e = document.querySelector('.snowp'); if (e) { e.classList.toggle('mini', x); if (x) e.scrollTop = 0 } }; mini(true);   // 폰은 영상을 보는 동안 눈·비 칸을 줄임
      const id = 'cv' + Math.random().toString(36).slice(2, 8);
      const pop = L.popup({ maxWidth: 330, className: 'cctvpop', autoPanPaddingTopLeft: pad()[0], autoPanPaddingBottomRight: pad()[1] }).setLatLng([r.y, r.x])
        .setContent(`<b>📹 ${esc(r.n)}</b><video id="${id}" muted autoplay playsinline controls></video><small>${r.t === 'ex' ? '고속도로' : '국도'} · 실시간 · ITS 국가교통정보센터</small>`).openOn(map);
      mini(true); pop.on('remove', () => mini(false));
      window.__T && __T('CCTV 보기', { 도로: r.t === 'ex' ? '고속도로' : '국도' });
      const v = document.getElementById(id); if (!v) return;
      if (v.canPlayType('application/vnd.apple.mpegurl')) { v.src = r.u }
      else { try { const Hls = await loadHls(); if (Hls && Hls.isSupported()) { const h = new Hls(); h.loadSource(r.u); h.attachMedia(v); pop.on('remove', () => h.destroy()) } else v.src = r.u }
        catch (e) { v.outerHTML = '<small>영상을 재생하지 못했어요</small>' } }
      pop.on('remove', () => { try { v.pause(); v.removeAttribute('src'); v.load() } catch (_) {} });
    }
    btn.onclick = () => { on = !on; btn.setAttribute('aria-pressed', on); window.__T && __T('CCTV', { 켬: on });
      if (on) { layer.addTo(map); nearest(); } else { seq++; find++; busy = false; layer.clearLayers(); map.removeLayer(layer) } };
    // 켜면 : 고른 땅(없으면 지도 가운데)에서 가장 가까운 CCTV를 찾아, 땅과 CCTV가 한 화면에 들어오게 조금 넓혀 보여 줌
    async function nearest(open) {
      const at = (opt.at && opt.at()) || null, c0 = at ? L.latLng(at[0], at[1]) : map.getCenter(), my = ++find, a = [c0.lat, c0.lng]; seq++; busy = true;
      opt.tip && opt.tip('가까운 CCTV를 찾는 중…');
      let best = null, got = false;
      for (const R of [NEAR, .9]) {   // 둘레 약 33km 를 한 번에, 없으면 약 100km 까지
        const res = await both(box(a, R)); if (my !== find || !on) return null;
        if (res.some(r => r)) got = true;
        for (const r of res.flat()) { if (!r) continue; const d = c0.distanceTo([r.y, r.x]); if (!best || d < best.d) best = { r, d } }
        if (best && best.d < R * 88000 || !got) break;
      }
      busy = false;
      if (!best) { const t = got ? '근처 100km 안에서 CCTV를 찾지 못했어요' : 'CCTV 서버가 답하지 않아요. 잠시 뒤에 다시 눌러 주세요'; opt.tip && opt.tip(t); return { t } }
      const p = L.latLng(best.r.y, best.r.x), P = pad();
      if (open) map.setView(p, Math.max(map.getZoom(), 12), { animate: false });
      else if (best.d < 300) map.setView(p, Math.max(map.getZoom(), 15)); else map.fitBounds(L.latLngBounds([c0, p]), { paddingTopLeft: [Math.max(90, P[0][0]), 90], paddingBottomRight: [90, Math.max(90, P[1][1])], maxZoom: 16 });
      const km = best.d < 1000 ? Math.round(best.d) + 'm' : (best.d / 1000).toFixed(1) + 'km', from = at ? window.__wxAt ? '이 관측소에서' : '이 땅에서' : '지도 가운데서';
      opt.tip && opt.tip(`가장 가까운 CCTV : ${best.r.n} (${from} 약 ${km})` + (open ? '' : ' · 📹를 누르면 실시간 영상'));
      if (open) play(best.r); setTimeout(load, 400);
      return { t: `${best.r.n} · ${from} 약 ${km}` };
    }
    // 눈·비 상세의 「가까운 CCTV」 : 꺼져 있으면 켜고, 가장 가까운 영상을 바로 엶
    window.CCTV.go = () => { if (!on) { on = true; btn.setAttribute('aria-pressed', true); layer.addTo(map); window.__T && __T('CCTV', { 켬: true }) } return nearest(true) };
    let tm = 0; map.on('moveend', () => { clearTimeout(tm); tm = setTimeout(load, 350) });
  }
  window.CCTV = { attach, warm };
})();
