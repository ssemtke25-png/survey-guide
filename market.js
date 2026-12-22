// 전통시장 : 소상공인시장진흥공단 「전국전통시장표준데이터」 → data/market.json · 가까운 곳은 동네 칸만 받음(near.js), 이름 찾기·넓은 지도는 전국 파일
//   장날 : 시장개설주기 "2일+7일" → 날짜 끝자리가 2·7인 날 (31일은 시장마다 달라 장날로 치지 않음)
//   MARKET.all() · MARKET.near(위도, 경도, km, 개수) · MARKET.state(시장) · MARKET.popup(시장) · MARKET.layer(지도, 버튼, {켜둠})
(function () {
  let P = null, META = {};
  const esc = s => String(s == null ? '' : s).replace(/[&<>"]/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' })[c]);
  function all() {
    return P || (P = fetch('data/market.json').then(r => r.ok ? r.json() : null).then(d => {
      if (!d) return []; META = { d: d.d, src: d.src };
      return d.m.map(row);
    }).catch(() => []));
  }
  const row = (m, i) => ({ id: 'mk' + (m.length > 13 ? m[13] : i), n: m[0], ty: m[1], y: m[2], x: m[3], cyc: m[4], st: m[5], it: m[6], gift: m[7], hp: m[8], wc: m[9], pk: m[10], tel: m[11], a: m[12] });
  // 동네 칸에서 받은 줄 → 시장 목록 (전국 파일을 이미 받았거나 칸을 못 받으면 전국 목록)
  const part = async f => { const R = !P && window.NEAR ? await f().catch(() => null) : null; if (!R) return all(); if (!META.src) META = Object.assign({}, NEAR.info); return R.map(row) };
  const WD = '일월화수목금토';
  const isDay = (cyc, t) => t.getDate() !== 31 && cyc.includes(String(t.getDate() % 10));
  // 오늘 장날인지, 다음 장은 언제인지
  function state(m, now) {
    now = now || new Date();
    if (!m.cyc) return { daily: true, today: true };
    const t = new Date(now.getFullYear(), now.getMonth(), now.getDate());
    if (isDay(m.cyc, t)) return { today: true };
    for (let k = 1; k <= 12; k++) { const d = new Date(t); d.setDate(t.getDate() + k); if (isDay(m.cyc, d)) return { next: d, tomorrow: k === 1 } }
    return {};
  }
  const cycTxt = m => m.cyc ? (m.cyc === '05' ? '5·10일장' : m.cyc.split('').map(c => c === '0' ? '10' : c).join('·') + '일장') : '상설시장';
  const md = d => `${d.getMonth() + 1}월 ${d.getDate()}일(${WD[d.getDay()]})`;
  function badge(m) {
    const s = state(m);
    if (s.daily) return `<span class="mkb d">매일</span>`;
    if (s.today) return `<span class="mkb t">오늘 장날!</span>`;
    if (s.tomorrow) return `<span class="mkb n">내일 장날</span>`;
    return s.next ? `<span class="mkb">다음 장 ${md(s.next)}</span>` : '';
  }
  function near(la, lo, km, n) {
    const R = 6371, rad = Math.PI / 180;
    return part(() => NEAR.around('m', la, lo, km)).then(A => A.map(m => { const dy = (m.y - la) * rad, dx = (m.x - lo) * rad * Math.cos(la * rad); return Object.assign({ d: R * Math.hypot(dx, dy) }, m) })
      .filter(m => m.d <= km).sort((a, b) => a.d - b.d).slice(0, n || 3));
  }
  function popup(m) {
    const tel = m.tel ? `<a href="tel:${esc(m.tel.replace(/[^\d-]/g, ''))}">📞 ${esc(m.tel)}</a>` : '';
    const fac = [m.pk ? '🅿️ 주차장' : '', m.wc ? '🚻 화장실' : ''].filter(Boolean).join(' · ');
    return `<div class="mkpop"><b>🏮 ${esc(m.n)}</b>`
      + `<div class="mkl">${esc(cycTxt(m))}${m.cyc && m.ty ? ' · ' + esc(m.ty) : ''} ${badge(m)}</div>`
      + `<small>${m.st ? '점포 ' + m.st.toLocaleString() + '곳 · ' : ''}${esc(m.a)}</small>`
      + (m.it ? `<p>${esc(m.it)}</p>` : '')
      + (fac ? `<small>${fac}</small>` : '')
      + `<div class="lk">${tel}<a href="https://map.kakao.com/link/to/${encodeURIComponent(m.n)},${m.y},${m.x}" target="_blank" rel="noopener">카카오맵 길찾기 →</a></div>`
      + `<small class="src">장날은 날짜 끝자리 기준이에요. 명절·시장 사정으로 바뀔 수 있어요 · ${esc(META.src || '')}${META.d ? ' (' + esc(META.d) + ')' : ''}</small></div>`;
  }
  const CSS = '.mkb{display:inline-block;font-size:11.5px;font-weight:800;padding:1px 7px;border-radius:99px;background:#eef1f6;color:#3b4660;vertical-align:1px}.mkb.t{background:#d7262b;color:#fff}.mkb.n{background:#ffe3c2;color:#8a3d00}.mkb.d{background:#e6f4ea;color:#1f7a3a}'
    + '.mkpop{min-width:220px;max-width:290px}.mkpop b{font-size:15px}.mkpop .mkl{margin:3px 0 4px;font-size:13px;font-weight:700}.mkpop small{display:block;color:#5d6576;font-size:12px;margin-top:2px}.mkpop p{margin:4px 0;font-size:12.5px;color:#2b3245}.mkpop .lk{display:flex;gap:10px;flex-wrap:wrap;margin-top:6px;font-size:13px;font-weight:700}.mkpop .src{color:#8a91a0;font-size:11px;margin-top:6px}'
    + '@media (max-width:860px),(max-height:520px){.mkpop{min-width:0;max-width:240px}.mkpop b{font-size:14px}.mkpop .mkl{margin:2px 0;font-size:12.5px}.mkpop small{font-size:11.5px;margin-top:1px}.mkpop p{margin:2px 0;font-size:12px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}.mkpop .lk{margin-top:4px}.mkpop .src{display:none}}'
    + '.leaflet-container a.leaflet-popup-close-button{width:34px;height:34px;font:28px/32px Tahoma,Verdana,sans-serif;color:#555}.leaflet-container a.leaflet-popup-close-button:hover{color:#111;background:#f1f3f8;border-radius:0 12px 0 10px}.leaflet-popup-content{margin-right:36px}.leaflet-popup-content:has(.mkpop){margin:9px 10px 9px 12px}.mkpop>b:first-child{display:block;padding-right:28px}'
    + '.mki{position:relative}.mki svg{width:30px;height:30px;display:block;filter:drop-shadow(0 1px 2px rgba(0,0,0,.45))}.mki span{position:absolute;left:50%;top:31px;transform:translateX(-50%);white-space:nowrap;font-size:12px;font-weight:800;color:#7a1d10;text-shadow:0 0 2px #fff,0 0 2px #fff,0 0 3px #fff,0 0 4px #fff;pointer-events:none}'
    + '.mki em{position:absolute;left:50%;top:-14px;transform:translateX(-50%);white-space:nowrap;font-style:normal;font-size:10.5px;font-weight:900;color:#fff;background:#d7262b;border-radius:99px;padding:0 6px;line-height:16px;box-shadow:0 1px 3px rgba(0,0,0,.35)}'
    + '.mki.t svg{animation:mkp 1.6s ease-in-out infinite}@keyframes mkp{0%,100%{transform:scale(1)}50%{transform:scale(1.15)}}@media (prefers-reduced-motion:reduce){.mki.t svg{animation:none}}';
  function css() { if (document.getElementById('mkcss')) return; const st = document.createElement('style'); st.id = 'mkcss'; st.textContent = CSS; document.head.appendChild(st) }
  // 차양 달린 가게 모양
  const SHOP = '<svg viewBox="0 0 30 30"><circle cx="15" cy="15" r="14" fill="#fff8ec" stroke="#b23a1e" stroke-width="2"/><path d="M8 14h14v8H8z" fill="#f6d7a8" stroke="#6b2a12" stroke-width="1.3"/><path d="M13 22v-4.5h4V22" fill="#8a5a3b"/>'
    + '<path d="M6.5 9h17l-1.5 5h-14z" fill="#d7262b" stroke="#6b2a12" stroke-width="1.3" stroke-linejoin="round"/><path d="M11 9l-.6 5M15 9v5M19 9l.6 5" stroke="#fff" stroke-width="2"/></svg>';
  function icon(m, name) {
    const s = state(m), t = s.today && !s.daily;
    return L.divIcon({ className: 'mki' + (t ? ' t' : ''), iconSize: [30, 30], iconAnchor: [15, 15], popupAnchor: [0, -14],
      html: SHOP + (t ? '<em>장날</em>' : '') + (name ? `<span>${esc(m.n)}</span>` : '') });
  }
  // 지도에 시장 표시 (버튼으로 켜고 끔) · 9 이상에서 보임, 13부터 이름 · 겹치면 오늘 장날 > 점포 많은 곳 순으로 하나
  function layer(map, btn, opt) {
    opt = opt || {}; css();
    const lg = L.layerGroup(); let on = !!opt.on, seq = 0; const MK = {};
    const set = v => { on = v; if (btn) btn.setAttribute('aria-pressed', v); if (v) { lg.addTo(map); draw() } else { lg.remove() } };
    async function draw() {
      if (!on) return; const my = ++seq, z = map.getZoom();
      if (z < 9) { lg.clearLayers(); for (const k in MK) delete MK[k]; opt.tip && opt.tip('전통시장은 지도를 조금 더 확대하면 보여요'); return }
      const b = map.getBounds().pad(.3), A = await (z >= 11 ? part(() => NEAR.box('m', b.getSouth(), b.getWest(), b.getNorth(), b.getEast())) : all()); if (my !== seq || !on) return;
      const name = z >= 13, seen = new Set(), want = new Map();
      const pr = m => (state(m).today && m.cyc ? 1e6 : 0) + m.st;
      for (const m of A.filter(m => b.contains([m.y, m.x])).sort((a, c) => pr(c) - pr(a))) {
        const p = map.project([m.y, m.x], z), k = Math.round(p.x / 34) + '_' + Math.round(p.y / 34);
        if (z < 14 && seen.has(k)) continue; seen.add(k); want.set(m.id, { m, key: name ? 'n' : 'p' });
      }
      for (const id in MK) { const w = want.get(id); if (!w || MK[id]._k !== w.key) { lg.removeLayer(MK[id]); delete MK[id] } }
      for (const [id, { m, key }] of want) { if (MK[id]) continue;
        const mk = L.marker([m.y, m.x], { icon: icon(m, key === 'n'), zIndexOffset: 1500, riseOnHover: true, title: m.n }).bindPopup(() => popup(m), { maxWidth: 300, autoPanPaddingTopLeft: [10, 100] });
        mk._k = key; mk.addTo(lg); MK[id] = mk }
    }
    map.on('moveend', () => on && draw());
    if (btn) btn.addEventListener('click', () => set(!on));
    set(on);
    return { set, get on() { return on } };
  }
  window.MARKET = { all, near, state, badge, cycTxt, popup, layer, css, md };
})();
