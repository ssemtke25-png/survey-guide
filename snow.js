// 실시간 눈 (지도 단추 「눈·비」) : 누르면 지도가 회색으로 가라앉고 경북 적설 관측 지점이 파란 동그라미로 떠요
//   자료 : data/wx/snow.json (GitHub Actions 「실시간 눈·비」가 30분마다 기상청 API허브 적설관측을 받아 둠)
//   github.io 의 파일만 읽어서 행정망에서도 보임 · 켜 둔 동안 5분마다 새 값 확인 · 자세한 표·하루 흐름은 wx.html
//   쓰는 법 : SNOWMAP.attach(map, 버튼, {tip})
(function () {
  const GB = [[35.55, 127.78], [37.2, 129.62]];   // 경북 본토 (울릉은 오른쪽에)
  const f1 = v => v == null ? '-' : (Math.round(v * 10) / 10).toFixed(1);
  const ymd = t => t ? `${+t.slice(4, 6)}. ${+t.slice(6, 8)}. ${t.slice(8, 10)}:${t.slice(10, 12)}` : '';
  const C2N = { '47111': '포항시', '47113': '포항시', '47130': '경주시', '47150': '김천시', '47170': '안동시', '47190': '구미시', '47210': '영주시', '47230': '영천시', '47250': '상주시', '47280': '문경시', '47290': '경산시', '47730': '의성군', '47750': '청송군', '47760': '영양군', '47770': '영덕군', '47820': '청도군', '47830': '고령군', '47840': '성주군', '47850': '칠곡군', '47900': '예천군', '47920': '봉화군', '47930': '울진군', '47940': '울릉군' };
  const sgOf = s => C2N[(s.law || '').slice(0, 5)] || '';
  function css() {
    if (document.getElementById('snowcss')) return;
    const st = document.createElement('style'); st.id = 'snowcss';
    st.textContent = '.snowp{position:absolute;left:12px;bottom:calc(24px + env(safe-area-inset-bottom));z-index:900;width:290px;max-width:calc(100% - 24px);background:#fff;color:#17203a;border-radius:12px;box-shadow:0 4px 18px rgba(0,0,0,.25);padding:12px 14px;font-size:14px;line-height:1.45}'
      + '.snowp h3{margin:0 0 2px;font-size:16px;display:flex;align-items:center;gap:8px}.snowp h3 small{font-weight:400;color:#5b6580;font-size:12.5px}.snowp h3 button{margin-left:auto;border:0;background:none;font-size:18px;cursor:pointer;color:#5b6580;padding:2px 6px}'
      + '.snowp .sg{display:flex;margin:8px 0}.snowp .sg button{flex:1;border:1px solid #d9deea;background:#fff;padding:7px 4px;font:700 13px inherit;font-family:inherit;color:#5b6580;cursor:pointer}.snowp .sg button+button{border-left:0}.snowp .sg button[aria-pressed=true]{background:#17203a;color:#fff;border-color:#17203a}'
      + '.snowp .bg{font-size:30px;font-weight:900;letter-spacing:-.02em;line-height:1.1}.snowp .bg small{font-size:14px;font-weight:500;color:#5b6580;margin-left:3px}.snowp .mt{color:#5b6580;font-size:12.5px;margin-bottom:6px}'
      + '.snowp ol{margin:0;padding:0;list-style:none}.snowp li{display:flex;gap:8px;padding:4px 0;border-top:1px solid #eef0f4;cursor:pointer}.snowp li b{margin-left:auto}.snowp li span{color:#5b6580;font-size:12.5px}'
      + '.snowp a{display:block;margin-top:8px;font-weight:700;color:#1f4fbf;text-decoration:none;font-size:13.5px}.snowp .nt{font-size:11.5px;color:#8b93a7;margin-top:6px}'
      + '.snowl{background:#fff;border:0;border-radius:6px;box-shadow:0 1px 4px rgba(0,0,0,.3);font:700 12.5px "Malgun Gothic",sans-serif;color:#17203a;padding:2px 6px}.snowl:before{display:none}';
    document.head.appendChild(st);
  }
  function attach(map, btn, opt) {
    opt = opt || {};
    if (!btn || !window.L) return;
    css();
    const layer = L.layerGroup(); let on = false, D = null, mode = 'sd', timer = 0, back = null, panel = null, sgg = null;
    const tiles = () => map.getPane('tilePane');
    function dim(x) { const p = tiles(); if (p) p.style.filter = x ? 'grayscale(1) brightness(1.06) contrast(.8)' : '' }
    function draw() {
      layer.clearLayers(); if (!D) return;
      if (sgg) sgg.addTo(layer);
      const v = s => s[mode] || 0, mx = Math.max(1, ...D.list.map(v));
      D.list.slice().sort((a, b) => v(a) - v(b)).forEach(s => {
        if (s.lat == null || s.lon == null) return; const x = v(s);
        const m = L.circleMarker([s.lat, s.lon], x > 0 ? { radius: 7 + 17 * Math.sqrt(x / mx), color: '#fff', weight: 2, fillColor: '#1f4fbf', fillOpacity: .45 + .5 * x / mx }
          : { radius: 4, color: '#fff', weight: 1, fillColor: '#9aa3b5', fillOpacity: .9 });
        m.bindTooltip(`${s.name} ${f1(x)}cm`, x > 0 ? { permanent: true, direction: 'top', className: 'snowl', offset: [0, -6] } : { direction: 'top' });
        m.on('click', () => opt.tip && opt.tip(`${s.name}${sgOf(s) ? ' (' + sgOf(s) + ')' : ''} · 지금 ${f1(s.sd)}cm · 24시간 새로 온 눈 ${f1(s.sd24)}cm`));
        m.addTo(layer);
      });
      side();
    }
    function side() {
      if (!panel) { panel = document.createElement('div'); panel.className = 'snowp'; map.getContainer().appendChild(panel); L.DomEvent.disableClickPropagation(panel); L.DomEvent.disableScrollPropagation(panel) }
      const v = s => s[mode] || 0, have = D ? D.list.filter(s => v(s) > 0).sort((a, b) => v(b) - v(a)) : [];
      let h = `<h3>실시간 눈 <small>${D ? ymd(D.tm) + ' 관측' : '불러오는 중…'}</small><button type="button" aria-label="끄기">✕</button></h3>`
        + `<div class="sg"><button type="button" data-m="sd" aria-pressed="${mode === 'sd'}">지금 쌓인 눈</button><button type="button" data-m="sd24" aria-pressed="${mode === 'sd24'}">24시간 새로 온 눈</button></div>`;
      if (D) h += have.length ? `<div class="bg">${f1(v(have[0]))}<small>cm</small></div><div class="mt">가장 많은 곳 ${have[0].name} · 눈 관측 ${have.length}곳 / 경북 ${D.list.length}곳</div>`
        + '<ol>' + have.slice(0, 5).map(s => `<li data-s="${s.stn}">${s.name}<span>${sgOf(s)}</span><b>${f1(v(s))}cm</b></li>`).join('') + '</ol>'
        : `<div class="bg">0<small>cm</small></div><div class="mt">경북 적설 관측 ${D.list.length}곳 모두 눈 없음</div>`;
      h += '<a href="wx.html">지점별 표 · 하루 흐름 보기 →</a><div class="nt">기상청 적설관측 · 30분마다 받음 · 적설계 자리의 값</div>';
      panel.innerHTML = h;
      panel.querySelector('h3 button').onclick = () => toggle(false);
      panel.querySelectorAll('.sg button').forEach(b => b.onclick = () => { mode = b.dataset.m; draw() });
      panel.querySelectorAll('li').forEach(li => li.onclick = () => { const s = D.list.find(x => x.stn === li.dataset.s); if (s) map.setView([s.lat, s.lon], Math.max(map.getZoom(), 11)) });
    }
    async function load() {
      try {
        const r = await fetch('data/wx/snow.json?t=' + Date.now(), { cache: 'no-store' }); if (!r.ok) throw r.status;
        D = await r.json();
      } catch (e) { if (!D) { opt.tip && opt.tip('실시간 눈 자료를 아직 받지 못했어요'); } }
      if (on) draw();
    }
    async function outline() {   // 경북 시군 경계를 하얀 선으로
      if (sgg) return;
      try {
        const g = await (await fetch('data/sgg.geojson')).json();
        g.features = g.features.filter(f => C2N[f.properties.c]);
        sgg = L.geoJSON(g, { interactive: false, style: { color: '#fff', weight: 1.6, fillColor: '#c9d6ee', fillOpacity: .35 } });
        if (on) draw();
      } catch (e) { /* 경계 없이도 됨 */ }
    }
    function toggle(x) {
      on = x == null ? !on : x; btn.setAttribute('aria-pressed', on);
      if (on) {
        back = { c: map.getCenter(), z: map.getZoom() }; dim(true); layer.addTo(map);
        const wide = map.getContainer().clientWidth > 700;   // 넓은 화면은 왼쪽 아래 안내 칸만큼 비켜서
        map.flyToBounds(GB, { duration: .8, paddingTopLeft: wide ? [300, 10] : [10, 10], paddingBottomRight: wide ? [10, 10] : [10, 180] });
        side(); outline(); load(); clearInterval(timer); timer = setInterval(() => { if (!document.hidden) load() }, 5 * 60 * 1000);
        window.__T && __T('실시간 눈 켬', {});
      } else {
        clearInterval(timer); layer.clearLayers(); map.removeLayer(layer); dim(false);
        if (panel) { panel.remove(); panel = null }
        if (back) map.flyTo(back.c, back.z, { duration: .6 });
      }
    }
    btn.addEventListener('click', () => toggle());
    return { toggle };
  }
  window.SNOWMAP = { attach };
})();
