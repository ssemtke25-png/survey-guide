// 실시간 눈·비 (지도 단추 「눈·비」) : 누르면 지도가 회색으로 가라앉고 경북 관측 지점이 동그라미로 떠요 (눈 파랑 · 비 초록)
//   자료 : data/wx/snow.json (적설관측) · data/wx/rain.json (AWS 매분 강수) — GitHub Actions 「실시간 눈·비」가 30분마다 받아 둠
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
      + '.snowl{background:#fff;border:0;border-radius:6px;box-shadow:0 1px 4px rgba(0,0,0,.3);font:700 12.5px "Malgun Gothic",sans-serif;color:#17203a;padding:2px 6px}.snowl:before{display:none}';
    document.head.appendChild(st);
  }
  function attach(map, btn, opt) {
    opt = opt || {};
    if (!btn || !window.L) return;
    css();
    const MODE = { sd: ['지금 쌓인 눈', 'cm', 'S'], sd24: ['24시간 새로 온 눈', 'cm', 'S'], r60: ['1시간 비', 'mm', 'R'], rday: ['오늘 내린 비', 'mm', 'R'] };
    const layer = L.layerGroup(); let on = false, D = null, RN = null, mode = 'sd', timer = 0, back = null, panel = null, sgg = null;
    const tiles = () => map.getPane('tilePane');
    function dim(x) { const p = tiles(); if (p) p.style.filter = x ? 'grayscale(1) brightness(1.06) contrast(.8)' : '' }
    function draw() {
      layer.clearLayers(); const X = cur(); if (!X) { side(); return }
      if (sgg) sgg.addTo(layer);
      const u = MODE[mode][1], col = MODE[mode][2] === 'S' ? '#1f4fbf' : '#0f8b6d';
      const v = s => s[mode] || 0, mx = Math.max(1, ...X.list.map(v));
      X.list.slice().sort((a, b) => v(a) - v(b)).forEach(s => {
        if (s.lat == null || s.lon == null) return; const x = v(s);
        if (MODE[mode][2] === 'R' && s.re === 1) L.circleMarker([s.lat, s.lon], { radius: 12 + (x > 0 ? 17 * Math.sqrt(x / mx) : 0), color: col, weight: 2, dashArray: '3 3', fill: false, interactive: false }).addTo(layer);   // 지금 강수 감지
        const m = L.circleMarker([s.lat, s.lon], x > 0 ? { radius: 7 + 17 * Math.sqrt(x / mx), color: '#fff', weight: 2, fillColor: col, fillOpacity: .45 + .5 * x / mx }
          : { radius: 4, color: '#fff', weight: 1, fillColor: '#9aa3b5', fillOpacity: .9 });
        m.bindTooltip(`${s.name} ${f1(x)}${u}`, x > 0 ? { permanent: true, direction: 'top', className: 'snowl', offset: [0, -6] } : { direction: 'top' });
        m.on('click', () => opt.tip && opt.tip(MODE[mode][2] === 'S' ? `${s.name}${sgOf(s) ? ' (' + sgOf(s) + ')' : ''} · 지금 ${f1(s.sd)}cm · 24시간 새로 온 눈 ${f1(s.sd24)}cm`
          : `${s.name}${sgOf(s) ? ' (' + sgOf(s) + ')' : ''} · 1시간 ${f1(s.r60)}mm · 12시간 ${f1(s.r12)}mm · 오늘 ${f1(s.rday)}mm${s.ta != null ? ' · 기온 ' + f1(s.ta) + '℃' : ''}${s.re === 1 ? ' · 지금 내리는 중' : ''}`));
        m.addTo(layer);
      });
      falling();
      side();
    }
    // 지금 비·눈이 감지된 지점(AWS 강수감지 RE=1) 위에 내리는 모양 : 24시간 새 눈이 있거나 기온 1℃ 이하면 눈, 아니면 비 (모양은 짐작)
    function falling() {
      if (!RN) return; const sn = {}; if (D) D.list.forEach(s => sn[s.stn] = s);
      RN.list.filter(s => s.re === 1 && s.lat != null).forEach(s => {
        const snow = (sn[s.stn] && sn[s.stn].sd24 > 0) || (s.ta != null && s.ta <= 1), n = snow ? 10 : 13;
        let h = ''; for (let i = 0; i < n; i++) h += `<i style="left:${4 + (i * 37) % 66}px;animation-delay:${(-(i * 0.47) % (snow ? 2.6 : 1.4)).toFixed(2)}s"></i>`;
        L.marker([s.lat, s.lon], { interactive: false, keyboard: false, icon: L.divIcon({ className: 'wxfall ' + (snow ? 's' : 'r'), html: h, iconSize: [74, 64], iconAnchor: [37, 62] }) }).addTo(layer);
      });
    }
    function cur() { return MODE[mode][2] === 'S' ? D : RN }
    function side() {
      if (!panel) { panel = document.createElement('div'); panel.className = 'snowp'; map.getContainer().appendChild(panel); L.DomEvent.disableClickPropagation(panel); L.DomEvent.disableScrollPropagation(panel) }
      const X = cur(), u = MODE[mode][1], S = MODE[mode][2] === 'S', v = s => s[mode] || 0, have = X ? X.list.filter(s => v(s) > 0).sort((a, b) => v(b) - v(a)) : [];
      const LB = { sd: '지금 쌓인 눈', sd24: '24시간 새 눈', r60: '1시간', rday: '오늘' }, b = m => `<button type="button" data-m="${m}" aria-pressed="${mode === m}">${LB[m]}</button>`;
      let h = `<h3>실시간 눈·비 <small>${X ? ymd(X.tm) + ' 관측' : '불러오는 중…'}</small><button type="button" aria-label="끄기">✕</button></h3>`
        + `<div class="sg"><span>눈</span>${b('sd')}${b('sd24')}<span>비</span>${b('r60')}${b('rday')}</div>`;
      if (X) {
        const old = (Date.now() - Date.UTC(+X.tm.slice(0, 4), X.tm.slice(4, 6) - 1, +X.tm.slice(6, 8), X.tm.slice(8, 10) - 9, +X.tm.slice(10, 12))) / 36e5;   // 몇 시간 전 값인지
        if (old > 2.5) h += `<div class="mt" style="color:#d7262b;font-weight:700">약 ${Math.round(old)}시간 전 값이에요 · 새 자료를 아직 못 받았어요</div>`;
        h += have.length ? `<div class="bg">${f1(v(have[0]))}<small>${u}</small></div><div class="mt">${MODE[mode][0]} · 가장 많은 곳 ${have[0].name} · ${have.length}곳 / 경북 ${X.list.length}곳</div>`
          + '<ol>' + have.slice(0, 5).map(s => `<li data-s="${s.stn}">${s.name}<span>${sgOf(s)}</span><b>${f1(v(s))}${u}</b></li>`).join('') + '</ol>'
          : `<div class="bg">0<small>${u}</small></div><div class="mt">${MODE[mode][0]} · 경북 관측 ${X.list.length}곳 모두 0${u}</div>`;
        if (RN) { const re = RN.list.filter(s => s.re === 1).length; h += `<div class="mt">지금 비·눈이 내리는 곳 ${re}곳 (최근 15분 강수 기준${re ? ' · 눈인지 비인지는 기온으로 짐작' : ''})</div>` }
      } else if (D || RN) h += `<div class="mt">${S ? '눈' : '비'} 자료를 아직 받지 못했어요</div>`;
      h += '<a href="wx.html">지점별 표 · 하루 흐름 보기 →</a><div class="nt">' + (S ? '기상청 적설관측 · 적설계 자리의 값' : '기상청 AWS 매분자료 · 관측소 자리의 값') + ' · 30분마다 받음</div>';
      panel.innerHTML = h;
      panel.querySelector('h3 button').onclick = () => toggle(false);
      panel.querySelectorAll('.sg button').forEach(b => b.onclick = () => { mode = b.dataset.m; draw() });
      panel.querySelectorAll('li').forEach(li => li.onclick = () => { const s = D.list.find(x => x.stn === li.dataset.s); if (s) map.setView([s.lat, s.lon], Math.max(map.getZoom(), 11)) });
    }
    async function load() {
      try {
        const g = u => fetch(u + '?t=' + Date.now(), { cache: 'no-store' }).then(r => r.ok ? r.json() : null).catch(() => null);
        const [a, b] = await Promise.all([g('data/wx/snow.json'), g('data/wx/rain.json')]);
        if (a) D = a; if (b) RN = b;
      } catch (e) { /* 아래에서 안내 */ }
      if (!D && !RN) opt.tip && opt.tip('실시간 눈·비 자료를 아직 받지 못했어요');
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
        window.__T && __T('실시간 눈·비 켬', {});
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
