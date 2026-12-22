// 고속도로·국도 CCTV (ITS 국가교통정보센터 오픈API) : 지도에 📹 · 누르면 실시간 영상
//   키 : config.js 의 window.ITS_KEY · 화면 범위 안만 물어봄 (0.25도 칸마다 10분 기억)
//   영상 : HLS → 사파리(아이폰)는 그냥 재생, 그 밖은 hls.js 를 처음 누를 때만 불러옴
//   쓰는 법 : CCTV.attach(map, 버튼)
(function () {
  const API = 'https://openapi.its.go.kr:9443/cctvInfo', C = {};
  let hlsLib = null;
  const loadHls = () => hlsLib || (hlsLib = new Promise((ok, no) => { const s = document.createElement('script'); s.src = 'https://cdn.jsdelivr.net/npm/hls.js@1.5.17/dist/hls.min.js'; s.onload = () => ok(window.Hls); s.onerror = no; document.head.appendChild(s) }));
  const esc = s => String(s == null ? '' : s).replace(/[&<>"]/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' })[c]);
  function cell(type, i, j) {
    const k = type + i + '_' + j, now = Date.now();
    if (C[k] && now - C[k].t < 6e5) return C[k].p;
    const q = `apiKey=${encodeURIComponent(window.ITS_KEY || '')}&type=${type}&cctvType=4&minX=${(j / 4).toFixed(2)}&maxX=${((j + 1) / 4).toFixed(2)}&minY=${(i / 4).toFixed(2)}&maxY=${((i + 1) / 4).toFixed(2)}&getType=json`;
    const p = fetch(API + '?' + q).then(r => r.ok ? r.json() : null).then(d => ((d && d.response && d.response.data) || []).map(x => ({ n: x.cctvname, x: +x.coordx, y: +x.coordy, u: x.cctvurl, t: type })))
      .catch(e => { console.warn('CCTV 목록을 못 받음', e); return null });
    C[k] = { t: now, p }; return p;
  }
  function attach(map, btn, opt) {
    opt = opt || {};
    if (!btn) return;
    if (!window.ITS_KEY) { btn.hidden = true; return }
    const layer = L.layerGroup(); let on = false, seq = 0, warned = false;
    const icon = L.divIcon({ className: 'cctvi', html: '<span>📹</span>', iconSize: [26, 26], iconAnchor: [13, 13] });
    if (!document.getElementById('cctvcss')) { const st = document.createElement('style'); st.id = 'cctvcss';
      st.textContent = '.cctvi span{display:flex;align-items:center;justify-content:center;width:26px;height:26px;border-radius:50%;background:#1b2340;border:2px solid #fff;box-shadow:0 1px 5px rgba(0,0,0,.5);font-size:13px}'
        + '.cctvpop video{width:300px;max-width:72vw;aspect-ratio:4/3;background:#000;border-radius:6px;display:block}.cctvpop b{display:block;margin-bottom:4px}.cctvpop small{color:#666;display:block;margin-top:4px}';
      document.head.appendChild(st) }
    async function load() {
      if (!on) return; const my = ++seq, z = map.getZoom();
      if (z < 10) { layer.clearLayers(); opt.tip && opt.tip('CCTV는 지도를 조금 더 확대하면 보여요'); return }
      const b = map.getBounds(), ks = [];
      for (let i = Math.floor(b.getSouth() * 4); i <= Math.floor(b.getNorth() * 4); i++) for (let j = Math.floor(b.getWest() * 4); j <= Math.floor(b.getEast() * 4); j++) ks.push([i, j]);
      if (ks.length > 12) { layer.clearLayers(); return }
      const res = await Promise.all(ks.flatMap(([i, j]) => [cell('ex', i, j), cell('its', i, j)]));
      if (my !== seq || !on) return;
      if (res.every(r => r === null) && !warned) { warned = true; opt.tip && opt.tip('CCTV 정보를 지금 받을 수 없어요') }
      layer.clearLayers(); const seen = new Set();
      // 화면에서 30px 안에 겹치면 하나만 (확대하면 다 보임)
      for (const r of res.flat()) { if (!r || !isFinite(r.x)) continue; const pt = map.latLngToContainerPoint([r.y, r.x]), k = Math.round(pt.x / 30) + '_' + Math.round(pt.y / 30); if (seen.has(k)) continue; seen.add(k);
        L.marker([r.y, r.x], { icon, title: r.n }).on('click', () => play(r)).addTo(layer) }
    }
    async function play(r) {
      const id = 'cv' + Math.random().toString(36).slice(2, 8);
      const pop = L.popup({ maxWidth: 330, className: 'cctvpop' }).setLatLng([r.y, r.x])
        .setContent(`<b>📹 ${esc(r.n)}</b><video id="${id}" muted autoplay playsinline controls></video><small>${r.t === 'ex' ? '고속도로' : '국도'} · 실시간 · ITS 국가교통정보센터</small>`).openOn(map);
      window.__T && __T('CCTV 보기', { 도로: r.t === 'ex' ? '고속도로' : '국도' });
      const v = document.getElementById(id); if (!v) return;
      if (v.canPlayType('application/vnd.apple.mpegurl')) { v.src = r.u }
      else { try { const Hls = await loadHls(); if (Hls && Hls.isSupported()) { const h = new Hls(); h.loadSource(r.u); h.attachMedia(v); pop.on('remove', () => h.destroy()) } else v.src = r.u }
        catch (e) { v.outerHTML = '<small>영상을 재생하지 못했어요</small>' } }
      pop.on('remove', () => { try { v.pause(); v.removeAttribute('src'); v.load() } catch (_) {} });
    }
    btn.onclick = () => { on = !on; btn.setAttribute('aria-pressed', on); window.__T && __T('CCTV', { 켬: on });
      if (on) { layer.addTo(map); nearest(); } else { seq++; layer.clearLayers(); map.removeLayer(layer) } };
    // 켜면 : 고른 땅(없으면 지도 가운데)에서 가장 가까운 CCTV를 찾아, 땅과 CCTV가 한 화면에 들어오게 조금 넓혀 보여 줌
    async function nearest() {
      const at = (opt.at && opt.at()) || null, c0 = at ? L.latLng(at[0], at[1]) : map.getCenter(), my = ++seq;
      opt.tip && opt.tip('가까운 CCTV를 찾는 중…');
      const ci = Math.floor(c0.lat * 4), cj = Math.floor(c0.lng * 4);
      let best = null;
      for (const R of [1, 2, 3]) {   // 0.25도 칸 : 둘레 1칸(약 25km) → 2칸 → 3칸까지 넓혀 찾음
        const ks = []; for (let i = ci - R; i <= ci + R; i++) for (let j = cj - R; j <= cj + R; j++) if (Math.max(Math.abs(i - ci), Math.abs(j - cj)) === R || R === 1) ks.push([i, j]);
        const res = await Promise.all(ks.flatMap(([i, j]) => [cell('ex', i, j), cell('its', i, j)]));
        if (my !== seq || !on) return;
        for (const r of res.flat()) { if (!r || !isFinite(r.x)) continue; const d = c0.distanceTo([r.y, r.x]); if (!best || d < best.d) best = { r, d } }
        if (best && best.d < R * 25000) break;
      }
      if (!best) { opt.tip && opt.tip('근처에서 CCTV를 찾지 못했어요'); load(); return }
      const p = L.latLng(best.r.y, best.r.x);
      if (best.d < 300) map.setView(p, Math.max(map.getZoom(), 15)); else map.fitBounds(L.latLngBounds([c0, p]), { padding: [90, 90], maxZoom: 16 });
      const km = best.d < 1000 ? Math.round(best.d) + 'm' : (best.d / 1000).toFixed(1) + 'km';
      opt.tip && opt.tip(`가장 가까운 CCTV : ${best.r.n} (${at ? window.__wxAt ? '이 관측소에서' : '이 땅에서' : '지도 가운데서'} 약 ${km}) · 📹를 누르면 실시간 영상`);
      setTimeout(load, 400);
    }
    let tm = 0; map.on('moveend', () => { clearTimeout(tm); tm = setTimeout(load, 350) });
  }
  window.CCTV = { attach };
})();
