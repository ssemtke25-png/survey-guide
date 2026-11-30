// 땅값 변동률 (한국부동산원 전국지가변동률조사 · 월별) : data/reb/land/{시도}.json 에서 동네·시군구·시도·전국을 꺼내 꺾은선으로
//   REB.forAddr('경상북도 안동시 태화동 920')  → {months, list:[{n,k,v[]}]} (없으면 null)
//   REB.forArea({s:'경북', n:'포항시남구', c:'47111'})  → 시군구·시도·전국
//   REB.html(r, 제목)  → 꺾은선 + 범례 (값은 부동산원 발표값 그대로)
(function () {
  const SHORT = { '서울특별시': '서울', '부산광역시': '부산', '대구광역시': '대구', '인천광역시': '인천', '광주광역시': '전남광주', '대전광역시': '대전', '울산광역시': '울산', '세종특별자치시': '세종',
    '경기도': '경기', '강원특별자치도': '강원', '강원도': '강원', '충청북도': '충북', '충청남도': '충남', '전북특별자치도': '전북', '전라북도': '전북', '전라남도': '전남광주', '전남광주통합특별시': '전남광주',
    '경상북도': '경북', '경상남도': '경남', '제주특별자치도': '제주' };
  const GJ = ['동구', '서구', '남구', '북구', '광산구'];   // 전남광주 안의 옛 광주 자치구
  const C = {}, get = u => C[u] || (C[u] = fetch(u).then(r => r.ok ? r.json() : null).catch(() => null));
  const file = s => get('data/reb/land/' + encodeURIComponent(s) + '.json'), top = () => get('data/reb/land_rate.json');
  const idx = F => F._by || (F._by = Object.fromEntries(Object.values(F.regions).map(r => [r.full, r])));
  async function build(s, sub, city, gu, umd) {
    const [F, T] = await Promise.all([file(s), top()]); if (!F) return null;
    const by = idx(F), base = [s].concat(sub ? [sub] : []), out = [];
    const sggP = base.concat(city ? [city] : []).concat(gu ? [gu] : []);
    if (umd) { const r = by[sggP.concat([umd]).join('>')] || (gu && by[base.concat([city, umd]).join('>')]); if (r) out.push({ k: 'umd', n: umd, v: r.v }) }
    const sg = city ? (by[sggP.join('>')] || (gu && by[base.concat([city]).join('>')])) : null;
    if (sg) out.push({ k: 'sgg', n: sg === by[sggP.join('>')] ? [city, gu].filter(Boolean).join(' ') : city, v: sg.v });
    const sd = by[base.join('>')]; if (sd) out.push({ k: 'sido', n: sd.nm || s, v: sd.v });
    const nat = T && Object.values(T.regions).find(r => r.full === '전국'); if (nat) out.push({ k: 'nat', n: '전국', v: nat.v });
    return out.length >= 2 ? { months: F.months, list: out, upd: F.updated } : null;
  }
  function forAddr(addr) {
    const t = String(addr || '').trim().split(/\s+/); const s = SHORT[t[0]]; if (!s) return Promise.resolve(null);
    let i = 1, city = '', gu = '', umd = '';
    if (s !== '세종') { city = t[i++] || ''; if (/시$/.test(city) && /구$/.test(t[i] || '')) gu = t[i++] }
    if (/(동|읍|면|가)$/.test(t[i] || '')) umd = t[i];
    const sub = s === '전남광주' ? (t[0] === '광주광역시' || GJ.includes(city) ? '광주' : '전남') : '';
    if (s === '세종') return build(s, '', '', '', umd);
    return build(s, sub, city, gu, umd);
  }
  function forArea(p) {
    const m = String(p.n || '').match(/^(.+?시)(.+구)$/), city = m ? m[1] : p.n, gu = m ? m[2] : '';
    const sub = p.s === '전남광주' ? (/^122|^123/.test(p.c || '') ? '광주' : '전남') : '';
    return build(p.s, sub, p.s === '세종' ? '' : city, gu, '');
  }
  const COL = { umd: '#d7262b', sgg: '#1f4fbf', sido: '#0f8a5f', nat: '#8a94a6' };
  const ym = s => `${s.slice(2, 4)}.${s.slice(4)}`, f3 = v => v == null ? '-' : (v > 0 ? '+' : '') + v.toFixed(3) + '%';
  function html(r, title) {
    if (!r) return '';
    const M = r.months, N = M.length, W = 360, H = 150, pl = 34, pr = 6, pt = 10, pb = 20;
    let lo = 0, hi = 0; for (const s of r.list) for (const v of s.v) if (v != null) { lo = Math.min(lo, v); hi = Math.max(hi, v) }
    const pad = (hi - lo) * .08 || .05; lo -= pad; hi += pad;
    const x = i => pl + (W - pl - pr) * i / Math.max(1, N - 1), y = v => pt + (H - pt - pb) * (hi - v) / (hi - lo);
    let g = `<line x1="${pl}" x2="${W - pr}" y1="${y(0)}" y2="${y(0)}" stroke="#c9ced8" stroke-width="1"/><text x="${pl - 4}" y="${y(0) + 3}" text-anchor="end">0</text>`
      + `<text x="${pl - 4}" y="${y(hi - pad) + 3}" text-anchor="end">${(hi - pad).toFixed(2)}</text>`;
    M.forEach((m, i) => { if (m.endsWith('01')) g += `<text x="${x(i)}" y="${H - 5}" text-anchor="middle">${m.slice(0, 4)}</text>` });
    r.list.slice().reverse().forEach(s => { let d = '', pen = false; s.v.forEach((v, i) => { if (v == null) { pen = false; return } d += (pen ? 'L' : 'M') + x(i).toFixed(1) + ' ' + y(v).toFixed(1); pen = true });
      g += `<path d="${d}" fill="none" stroke="${COL[s.k]}" stroke-width="${s.k === 'nat' ? 1.6 : 2}"${s.k === 'nat' ? ' stroke-dasharray="4 3"' : ''} stroke-linejoin="round"/>` });
    g += `<line class="rbx" x1="0" x2="0" y1="${pt}" y2="${H - pb}" stroke="#17203a" stroke-width="1" opacity="0"/><rect class="rbh" x="${pl}" y="0" width="${W - pl - pr}" height="${H - pb}" fill="transparent"/>`;
    const last = N - 1, leg = r.list.map(s => `<span><i style="background:${COL[s.k]}"></i>${s.n} <b data-k="${s.k}">${f3(s.v[last])}</b></span>`).join('');
    return `<div class="reb" data-n="${N}"><div class="rbt"><b>${title || '땅값 변동률'}</b><small class="rbm">${ym(M[last])} (월간)</small></div>`
      + `<svg class="rbs" viewBox="0 0 ${W} ${H}" preserveAspectRatio="none" role="img" aria-label="월별 땅값 변동률 꺾은선">${g}</svg><div class="rbl">${leg}</div>`
      + `<div class="hint">한국부동산원 전국지가변동률조사 · 그 달의 땅값이 지난달보다 몇 % 바뀌었는지예요 · 그래프를 짚으면 그 달 값이 나와요</div>`
      + `<script type="application/json" class="rbd">${JSON.stringify({ M, L: r.list.map(s => [s.k, s.v]) })}</script></div>`;
  }
  // 그래프를 짚으면 그 달 값으로 바꿔 보여 줌 (떼면 최근 달로)
  function hover(e) {
    const box = e.target.closest && e.target.closest('.reb'); if (!box) return;
    const sv = box.querySelector('.rbs'), d = JSON.parse(box.querySelector('.rbd').textContent), N = d.M.length;
    let i = N - 1;
    if (e.type !== 'mouseleave' && e.type !== 'touchend') { const rc = sv.getBoundingClientRect(), cx = (e.touches ? e.touches[0].clientX : e.clientX) - rc.left, W = 360, pl = 34, pr = 6;
      i = Math.max(0, Math.min(N - 1, Math.round(((cx / rc.width) * W - pl) / (W - pl - pr) * (N - 1)))) }
    const ln = sv.querySelector('.rbx'), X = 34 + (360 - 40) * i / Math.max(1, N - 1);
    ln.setAttribute('x1', X); ln.setAttribute('x2', X); ln.setAttribute('opacity', i === N - 1 && (e.type === 'mouseleave' || e.type === 'touchend') ? 0 : .5);
    box.querySelector('.rbm').textContent = ym(d.M[i]) + ' (월간)';
    for (const [k, v] of d.L) { const b = box.querySelector(`b[data-k="${k}"]`); if (b) b.textContent = f3(v[i]) }
  }
  for (const ev of ['mousemove', 'touchmove', 'touchstart']) document.addEventListener(ev, e => { if (e.target.closest && e.target.closest('.rbs')) hover(e) }, { passive: true });
  document.addEventListener('mouseleave', e => { if (e.target.classList && e.target.classList.contains('rbs')) hover(e) }, true);
  document.addEventListener('touchend', e => { if (e.target.closest && e.target.closest('.rbs')) hover(e) }, { passive: true });
  if (!document.getElementById('rebcss')) { const st = document.createElement('style'); st.id = 'rebcss';
    st.textContent = `.reb{margin-top:14px}.reb .rbt{display:flex;justify-content:space-between;align-items:baseline;margin-bottom:4px}.reb .rbt small{color:var(--mut,#667);font-size:12px}`
      + `.reb .rbs{width:100%;height:150px;display:block;touch-action:pan-y}.reb .rbs text{font-size:10px;fill:#8a94a6}`
      + `.reb .rbl{display:flex;flex-wrap:wrap;gap:4px 12px;font-size:13px;margin:4px 0 2px}.reb .rbl i{display:inline-block;width:12px;height:3px;border-radius:2px;margin-right:4px;vertical-align:middle}.reb .rbl b{font-variant-numeric:tabular-nums}.reb .hint{font-size:12px;line-height:1.5;color:var(--mut,#667);margin-top:2px}`;
    document.head.appendChild(st) }
  const forSido = sd => build(sd, '', '', '', '');
  window.REB = { forAddr, forArea, forSido, html };
})();
