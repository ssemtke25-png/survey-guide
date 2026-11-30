// 독도 : 어느 지도에서나 늘 보이는 표시 + 독도리 땅 안내 (공식 자료에 있는 사실만)
//   DOKDO.layer(map)   지도에 「독도」 표시 (누르면 독도로 이동)
//   DOKDO.is(주소)     울릉읍 독도리 땅인지
//   DOKDO.card()       땅 정보에 덧붙이는 안내 (HTML)
//   DOKDO.hit(검색어)  검색어가 독도를 찾는지
(function () {
  const LL = [37.2413, 131.8674];   // 동도·서도 가운데
  const LIVE = [['해양수산부 독도종합정보시스템', 'https://www.dokdo.re.kr/'], ['울릉군 독도 실시간 영상', 'https://www.ulleung.go.kr/live/index.do']];
  const css = () => {
    if (document.getElementById('dkcss')) return;
    const st = document.createElement('style'); st.id = 'dkcss';
    st.textContent = `.dkm{background:none;border:0}.dkm b{display:inline-flex;align-items:center;gap:4px;transform:translate(-50%,-50%);white-space:nowrap;padding:3px 9px 3px 7px;border-radius:999px;background:#fff;border:2px solid #0047a0;color:#0047a0;font:800 13px/1.2 sans-serif;box-shadow:0 1px 4px rgba(0,0,0,.25);cursor:pointer}.dkm b i{width:9px;height:9px;border-radius:50%;background:#0047a0}`
      + `.dkp .dk{margin:0;padding:0;border:0}.dk{margin-top:10px;padding-top:10px;border-top:1px solid var(--line,#e3e6ee)}.dk h3{margin:0 0 6px;font-size:15px}.dk dl{display:grid;grid-template-columns:auto 1fr;gap:4px 10px;margin:0;font-size:14px}.dk dt{color:var(--mut,#667)}.dk dd{margin:0}.dk .lv{display:flex;flex-wrap:wrap;gap:6px 14px;margin-top:8px;font-size:14px}.dk .lv a{color:var(--blue,#1a62d6)}.dk small{display:block;margin-top:6px;color:var(--mut,#667);font-size:12px}`;
    document.head.appendChild(st);
  };
  function layer(map, opt) {
    if (!window.L || !map) return null; css();
    opt = opt || {};
    const icon = L.divIcon({ className: 'dkm', html: '<b><i></i>독도</b>', iconSize: [0, 0] });
    const m = L.marker(LL, { icon, zIndexOffset: 1500, keyboard: false, title: '독도 (경상북도 울릉군 울릉읍 독도리)' }).addTo(map);
    m.on('click', () => { const z = Math.min(map.getMaxZoom(), opt.zoom || 16); map.setView(LL, opt.card ? z : Math.max(map.getZoom(), z)); if (opt.onGo) opt.onGo(LL);
      // 바탕지도가 없는 화면(아파트 지도)에서는 독도가 그려지지 않으므로 안내 카드를 바로 띄움
      if (opt.card) setTimeout(() => L.popup({ maxWidth: 340, className: 'dkp' }).setLatLng(LL).setContent(card()).openOn(map), 300) });
    // 독도가 지도에 크게 보일 만큼 확대하면 바탕지도 글자와 겹치지 않게 숨김
    const tg = () => { const big = map.getZoom() >= (opt.hideAt || 15); const el = m.getElement(); if (el) el.style.display = big ? 'none' : '' };
    map.on('zoomend', tg); tg();
    return m;
  }
  const is = a => /울릉읍\s*독도리/.test(String(a || ''));
  const hit = q => /^\s*독도/.test(String(q || '')) && !/로|길\s*\d/.test(String(q || ''));
  function card() {
    css();
    return `<div class="dk"><h3>🏝️ 독도</h3><dl>`
      + `<dt>지번</dt><dd>경상북도 울릉군 울릉읍 독도리 1~96번지 (분번 포함 101필지)</dd>`
      + `<dt>도로명</dt><dd>동도 독도이사부길 55 (독도경비대) · 독도이사부길 63 (독도등대)<br>서도 독도안용복길 3 (주민숙소)</dd>`
      + `<dt>면적</dt><dd>총 187,554㎡ (동도 73,297㎡ · 서도 88,740㎡ · 부속도서 25,517㎡)</dd>`
      + `<dt>거리</dt><dd>울릉도에서 동남쪽으로 87.4㎞</dd>`
      + `<dt>행정구역</dt><dd>2000년 4월 7일 울릉읍 도동리에서 독도리로 바뀜</dd>`
      + `</dl><div class="lv">📹 실시간 영상 ${LIVE.map(([n, u]) => `<a href="${u}" target="_blank" rel="noopener">${n}</a>`).join('')}</div>`
      + `<small>출처 : 동북아역사재단 「누구나 쉽게 활용할 수 있는 독도 안내서」, 한국민족문화대백과사전 · 영상은 각 기관 누리집에서 열려요</small></div>`;
  }
  window.DOKDO = { LL, layer, is, hit, card };
})();
