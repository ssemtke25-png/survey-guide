// 학교 : 교육부 학교기본정보 → 지도에 초·중·고를 크게 표시 · 지금 보는 동네 칸만 받음(near.js), 안 되면 전국 파일(data/life/school.json)
//   SCHOOL.layer(지도, 버튼 또는 null, {on:켜둠}) · 13부터 보이고 15부터 이름 · 초 초록 · 중 파랑 · 고 보라
(function () {
  let P = null;
  const esc = s => String(s == null ? '' : s).replace(/[&<>"]/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' })[c]);
  const row = r => ({ n: r[0], g: r[1], x: r[2], y: r[3], f: r[4] });
  const all = () => P || (P = fetch('data/life/school.json').then(r => r.ok ? r.json() : null).then(d => ((d && d.rows) || []).map(row)).catch(() => []));
  const seen = async b => { const R = window.NEAR ? await NEAR.box('s', b.getSouth(), b.getWest(), b.getNorth(), b.getEast()) : null; return R ? R.map(row) : all() };
  const COL = { '초': '#1e8a5a', '중': '#1d63d8', '고': '#7c3aed' };
  const NM = { '초': '초등학교', '중': '중학교', '고': '고등학교' };
  const CSS = '.sci{position:relative}.sci i{display:flex;align-items:center;justify-content:center;width:30px;height:30px;border-radius:9px;border:2.5px solid #fff;box-shadow:0 1px 5px rgba(0,0,0,.45);color:#fff;font:900 15px/1 sans-serif;font-style:normal}'
    + '.sci span{position:absolute;left:50%;top:33px;transform:translateX(-50%);white-space:nowrap;font-size:12.5px;font-weight:800;color:#13213f;text-shadow:0 0 2px #fff,0 0 2px #fff,0 0 3px #fff,0 0 4px #fff;pointer-events:none}'
    + '.scpop b{font-size:15px}.scpop small{display:block;color:#5d6576;margin:2px 0 6px}.scpop a{font-weight:700}';
  function layer(map, btn, opt) {
    opt = opt || {};
    if (!document.getElementById('sccss')) { const st = document.createElement('style'); st.id = 'sccss'; st.textContent = CSS; document.head.appendChild(st) }
    const lg = L.layerGroup(), MK = {}; let on = !!opt.on, seq = 0;
    const set = v => { on = v; if (btn) btn.setAttribute('aria-pressed', v); if (v) { lg.addTo(map); draw() } else lg.remove() };
    async function draw() {
      if (!on) return; const my = ++seq, z = map.getZoom();
      // 동네 배율(13) 전에는 자료도 받지 않음 → 처음 화면이 가벼움
      if (z < 13) { lg.clearLayers(); for (const k in MK) delete MK[k]; return }
      const b = map.getBounds().pad(.3), A = await seen(b); if (my !== seq || !on) return;
      const name = z >= 15, dup = new Set(), want = new Map();
      // 겹치면 초 > 중 > 고 순으로 하나 (15부터는 다)
      const pr = s => ({ '초': 3, '중': 2, '고': 1 })[s.g[0]] || 0;
      for (const s of A.filter(s => b.contains([s.y, s.x])).sort((a, c) => pr(c) - pr(a))) {
        const p = map.project([s.y, s.x], z), k = Math.round(p.x / 32) + '_' + Math.round(p.y / 32);
        if (z < 15 && dup.has(k)) continue; dup.add(k); want.set(s.n + s.x, { s, key: name ? 'n' : 'p' });
      }
      for (const id in MK) { const w = want.get(id); if (!w || MK[id]._k !== w.key) { lg.removeLayer(MK[id]); delete MK[id] } }
      for (const [id, { s, key }] of want) { if (MK[id]) continue; const g = s.g[0];
        const icon = L.divIcon({ className: 'sci', iconSize: [30, 30], iconAnchor: [15, 15], popupAnchor: [0, -14], html: `<i style="background:${COL[g] || '#555'}">${esc(g)}</i>${key === 'n' ? `<span>${esc(s.n)}</span>` : ''}` });
        const m = L.marker([s.y, s.x], { icon, zIndexOffset: 1200, riseOnHover: true, title: s.n })
          .bindPopup(`<div class="scpop"><b>🏫 ${esc(s.n)}</b><small>${esc(NM[g] || '')}${s.g.includes('분교') ? ' 분교' : ''}${s.f ? ' · ' + esc(s.f) : ''}</small><a href="https://map.kakao.com/link/to/${encodeURIComponent(s.n)},${s.y},${s.x}" target="_blank" rel="noopener">카카오맵 길찾기 →</a></div>`);
        m._k = key; m.addTo(lg); MK[id] = m }
    }
    map.on('moveend', () => on && draw());
    if (btn) btn.addEventListener('click', () => set(!on));
    set(on);
    return { set, get on() { return on } };
  }
  window.SCHOOL = { layer, all };
})();
