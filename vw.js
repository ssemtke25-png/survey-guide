// 브이월드 지킴이 : 브이월드(국토부 지도)가 멈추면 빨리 알아채서 헛되이 기다리지 않고, 1분마다 확인해서 돌아오면 저절로 다시 켬
//   · 'tile' 지도 그림 · 'api' 땅 정보·주소 찾기를 따로 봄 (하나만 고장 날 때도 있어서)
//   · 수상하면(그림 오류 3장 · 2.5초 넘게 답 없음) 가벼운 요청 하나를 직접 보내 확인하고, 그것도 안 되면 멈춘 것으로 판단 (한 장 실패로 섣불리 끄지 않음)
//   · 멈춘 동안 : 기다리던 요청은 바로 끝내고 새 요청은 보내지 않음 · 바탕은 오픈스트리트맵 · 브이월드 층은 투명 그림으로 바꿔 둠(켜고 끈 것은 그대로)
//   · 내 땅 창 안의 탭(아파트·관광·생활)은 창과 상태를 함께 씀
//   쓰는 법 : VWS.ok('api') · const end=VWS.wait(그만두기); … end(true|false) · VWS.on((종류,됨)=>…) · VWS.map(지도,{what:'…'})
(function () {
  const KEY = (window.VWORLD_KEY || '').trim(), DOM = (window.VWORLD_DOMAIN || '').trim() || (location.protocol === 'file:' ? 'http://localhost' : location.origin);
  const MSG = '지금 브이월드에서 답이 없어요', SK = 'sg_vw', FIRST = 20000, EVERY = 60000;
  let core = null; try { if (window.parent !== window && window.parent.VWS) core = window.parent.VWS.core } catch (e) { }
  if (!core) core = make();

  function make() {
    const st = { tile: true, api: true }, subs = [], pend = new Set(), busy = {}, good = {}; let timer = 0, n = 0;
    const c = { st, subs, pend, why: '', since: 0, seen: 0, ned: { n: 0, until: 0 } };
    // 확인용 지도 그림 : 경북 안쪽의 아무 데나 한 장 (저장된 그림에 속지 않게 매번 다른 자리)
    const tile = ms => new Promise(res => {
      const z = 16, N = 2 ** z, la = (36 + Math.random() * .7) * Math.PI / 180, lo = 128.2 + Math.random() * .8, x = Math.floor((lo + 180) / 360 * N), y = Math.floor((1 - Math.log(Math.tan(la) + 1 / Math.cos(la)) / Math.PI) / 2 * N);
      const im = new Image(), t = setTimeout(() => { im.onload = im.onerror = null; im.src = ''; res({ ok: false, slow: true }) }, ms);
      im.referrerPolicy = 'no-referrer'; im.onload = () => { clearTimeout(t); res({ ok: true }) }; im.onerror = () => { clearTimeout(t); res({ ok: false }) };
      im.src = `https://api.vworld.kr/req/wmts/1.0.0/${KEY}/Base/${z}/${y}/${x}.png`;
    });
    const api = ms => new Promise(res => {
      const cb = '__vwp' + (++n), s = document.createElement('script'); let done = false;
      const fin = r => { if (done) return; done = true; clearTimeout(t); window[cb] = () => delete window[cb]; s.remove(); res(r) }, t = setTimeout(() => fin({ ok: false, slow: true }), ms);
      window[cb] = d => { const r = d && d.response, e = r && r.error; if (r && r.status === 'ERROR') { c.why = `브이월드 답 : ${(e && e.code) || ''} ${(e && e.text) || ''}`.trim(); fin({ ok: false, told: true }) } else fin({ ok: true }) };
      s.onerror = () => fin({ ok: false }); s.onload = () => setTimeout(() => fin({ ok: false }), 50);   // 오류 화면(502 등)이 스크립트 대신 온 경우
      s.src = 'https://api.vworld.kr/req/address?' + new URLSearchParams({ service: 'address', request: 'getcoord', version: '2.0', crs: 'epsg:4326', type: 'road', address: '경상북도 안동시 풍천면 도청대로 455', key: KEY, domain: DOM, format: 'json', errorformat: 'json', callback: cb });
      document.head.appendChild(s);
    });
    const keep = () => { try { sessionStorage.setItem(SK, JSON.stringify({ tile: st.tile, api: st.api, since: c.since, t: Date.now() })) } catch (e) { } };
    const tick = () => { clearTimeout(timer); if (st.tile && st.api) return; if (document.hidden) { timer = setTimeout(tick, EVERY); return } Promise.all(['tile', 'api'].filter(k => !st[k]).map(k => c.check(k))).then(() => { clearTimeout(timer); if (!(st.tile && st.api)) timer = setTimeout(tick, EVERY) }) };
    c.set = (k, up) => {
      c.seen = Date.now(); if (st[k] === up) { if (!up) keep(); return }
      if (!up && st.tile && st.api) c.since = Date.now();
      st[k] = up; if (st.tile && st.api) { c.since = 0; c.why = '' } keep();
      if (!up) { console.warn('브이월드 멈춤 :', k); if (k === 'api') [...pend].forEach(f => f()); clearTimeout(timer); timer = setTimeout(tick, FIRST); c.check(k === 'tile' ? 'api' : 'tile') } else { console.info('브이월드 돌아옴 :', k); if (k === 'api') c.ned = { n: 0, until: 0 } }
      subs.slice().forEach(f => { try { f(k, up) } catch (e) { console.warn(e) } });
    };
    c.check = (k, ms = 5000) => {
      if (!KEY || navigator.onLine === false) return Promise.resolve(null);   // 이 기기의 인터넷이 끊긴 것은 브이월드 탓이 아님
      if (busy[k]) return busy[k]; if (st[k] && good[k] && Date.now() - good[k] < 15000) return Promise.resolve(true);
      const f = k === 'tile' ? tile : api;
      return busy[k] = f(ms).then(r => r.ok || r.slow || r.told ? r : new Promise(z => setTimeout(z, 800)).then(() => f(ms))).then(r => { busy[k] = null; good[k] = r.ok ? Date.now() : 0; if (navigator.onLine !== false) c.set(k, r.ok); return r.ok });
    };
    // 방금 전까지 멈춰 있었으면(다른 화면에서 넘어온 경우) 처음부터 멈춘 것으로 시작하고 바로 확인
    try { const o = JSON.parse(sessionStorage.getItem(SK) || 'null'); if (KEY && o && Date.now() - o.t < 180000 && !(o.tile && o.api)) { st.tile = o.tile; st.api = o.api; c.since = o.since; setTimeout(tick, 0) } } catch (e) { }
    document.addEventListener('visibilitychange', () => { if (!document.hidden && Date.now() - c.seen > FIRST) tick() });
    c.tick = tick; return c;
  }

  const st = core.st, ok = k => st[k];
  // 요청 하나를 지켜봄 : 2.5초가 지나도 답이 없으면 확인 · 멈춘 것으로 밝혀지면 kill() 로 바로 끝냄
  const wait = kill => { const t = setTimeout(() => core.check('api'), 2500); let live = true; const k = () => { if (live) { end(); kill() } }; const end = r => { if (!live) return; live = false; clearTimeout(t); core.pend.delete(k); if (r === false) core.check('api') }; core.pend.add(k); return end };
  // 대장 자료(NED)만 자꾸 실패할 때 : 네 번 줄줄이 안 되면 1분 쉬었다가 다시
  const nedOK = () => st.api && Date.now() >= core.ned.until, nedHit = () => { core.ned.n = 0 }, nedMiss = () => { if (++core.ned.n >= 4) { core.ned.until = Date.now() + EVERY; core.ned.n = 2 } };
  const hm = t => { const d = new Date(t); return `${d.getHours()}:${String(d.getMinutes()).padStart(2, '0')}` };
  const wants = []; const need = msg => wants.forEach(f => f(msg));   // msg : 안내 줄에 덧붙일 말 (닫아 두었어도 다시 보임)

  const CSS = '.vwbar{position:absolute;z-index:650;left:50%;transform:translateX(-50%);bottom:var(--vwbot,24px);width:max-content;max-width:calc(100% - 24px);box-sizing:border-box;background:#17203a;color:#fff;border-radius:12px;padding:9px 12px;font-size:13.5px;line-height:1.5;box-shadow:0 4px 16px rgba(0,0,0,.3);word-break:keep-all}'
    + '.vwbar .r{display:flex;align-items:center;gap:10px}.vwbar .r>span{flex:1}.vwbar b{display:block}.vwbar button{flex:none;border:0;background:none;color:#ffd54a;font:inherit;font-weight:700;cursor:pointer;padding:4px 2px}.vwbar .x{color:#c8cfdf;font-size:16px;padding:4px 6px}'
    + '.vwbar .d{margin-top:8px;padding-top:8px;border-top:1px solid rgba(255,255,255,.2);font-size:12.5px;color:#d5dbe8;max-width:420px}.vwbar .d p{margin:0 0 6px}.vwbar .d a{color:#ffd54a}.vwbar.up{background:#0e7a4a}'
    + '@media(max-width:860px) and (orientation:portrait){.vwbar{bottom:auto;top:calc(var(--vwtop,112px) + env(safe-area-inset-top));left:10px;right:10px;transform:none;width:auto;max-width:none;font-size:13px}}@media(max-height:520px){.vwbar{bottom:auto;top:76px;left:8px;transform:none;max-width:min(400px,calc(100% - 80px));font-size:12.5px;padding:6px 10px}}';
  // 지도 하나를 맡김 : 비상 바탕 지도와 안내 줄 · what = 이 화면에서 잠시 안 되는 것 · quiet = 브이월드가 꼭 필요할 때만 안내
  function map(m, o) {
    o = o || {}; if (!KEY) return;
    if (!document.getElementById('vwcss')) { const s = document.createElement('style'); s.id = 'vwcss'; s.textContent = CSS; document.head.appendChild(s) }
    const BL = 'data:image/gif;base64,R0lGODlhAQABAIAAAAAAAP///yH5BAEAAAAALAAAAAABAAEAAAIBRAA7', all = []; let osm = null, bar = null, shut = false, asked = false, note = '';
    const is = l => l && l.getTileUrl && /api\.vworld\.kr/.test(l._url || '');
    const mute = l => { if (!l.__mu) { l.__mu = true; l.getTileUrl = () => BL; l.redraw() } }, back = l => { if (l.__mu) { l.__mu = false; delete l.getTileUrl; l.redraw() } };
    const base = () => { const w = !st.tile && all.some(l => l._map); if (w && !osm) osm = L.tileLayer('https://tile.openstreetmap.org/{z}/{x}/{y}.png', { maxZoom: 21, maxNativeZoom: 19, zIndex: 0, attribution: '© OpenStreetMap' }).addTo(m); else if (!w && osm) { m.removeLayer(osm); osm = null } };
    function hook(l) {
      if (!is(l)) return; if (!st.tile) mute(l);
      if (!l.__hk) {
        l.__hk = true; all.push(l); let bad = 0, h = 0;
        const arm = () => { clearTimeout(h); if (!l.__mu) h = setTimeout(() => { if (!l.__mu && l._map && Object.values(l._tiles || {}).some(t => t.current && !t.loaded)) { core.check('tile'); core.check('api') } }, 2500) };
        l.on('tileload', () => { bad = 0 }).on('tileerror', () => { if (!l.__mu && ++bad >= 3) { bad = 0; core.check('tile') } }).on('loading', arm).on('load', () => clearTimeout(h)); if (l._loading) arm();
      }
      base(); draw();
    }
    function draw(done) {
      const down = !st.tile || !st.api, show = down && !shut && (!o.quiet || asked || all.some(l => l._map));
      if (!show && !(done && bar)) { if (bar) { bar.remove(); bar = null } return }
      const open = bar && bar.dataset.o === '1';
      if (!bar) { bar = document.createElement('div'); bar.setAttribute('role', 'status'); (m.getContainer().parentNode).appendChild(bar); if (window.L) { L.DomEvent.disableClickPropagation(bar) } }
      bar.className = 'vwbar' + (done ? ' up' : '');
      if (done) { bar.innerHTML = '<div class="r"><span><b>브이월드가 돌아왔어요</b></span></div>'; const b = bar; setTimeout(() => { if (bar === b && st.tile && st.api) { b.remove(); bar = null } }, 4000); return }
      const t = !st.tile && !st.api ? ['지금 브이월드(국토부 지도)에서 답이 없어요', o.what || '지도와 땅 정보가 잠시 안 돼요'] : !st.api ? ['지금 브이월드 땅 정보 서버에서 답이 없어요', o.api || '땅 정보와 주소 찾기가 잠시 안 돼요'] : ['지금 브이월드 지도 그림이 안 와요', '바탕을 다른 지도로 바꿔 두었어요'];
      bar.innerHTML = `<div class="r"><span><b>${t[0]}</b>${note || t[1] + ' · 돌아오면 저절로 켜져요'}</span><button type="button" class="m">${open ? '접기' : '자세히'}</button><button type="button" class="x" aria-label="안내 닫기">✕</button></div><div class="d"${open ? '' : ' hidden'}></div>`;
      bar.dataset.o = open ? '1' : ''; const d = bar.querySelector('.d'), esc = s => String(s).replace(/[&<>"]/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]));
      d.innerHTML = `<p>${core.since ? hm(core.since) + '부터 · ' : ''}1분마다 확인하고 있어요${core.seen ? ` (마지막 확인 ${hm(core.seen)})` : ''}</p>${core.why ? `<p>${esc(core.why)}</p>` : ''}<p>브이월드 홈페이지도 안 열리면 브이월드 쪽 장애예요. <a href="https://www.vworld.kr/" target="_blank" rel="noopener">홈페이지 열어 보기 ↗</a> · 고객센터 1661-0115</p><p>다른 기기는 되는데 이 기기만 안 되면 Ctrl+F5, 다른 브라우저, 날짜·시간을 확인하고, 회사망이면 api.vworld.kr 이 막혔는지 전산 담당에게 물어보세요.</p>`;
      bar.querySelector('.m').onclick = () => { bar.dataset.o = open ? '' : '1'; draw() }; bar.querySelector('.x').onclick = () => { shut = true; draw() };
    }
    m.eachLayer(hook); m.on('layeradd', e => hook(e.layer)); m.on('layerremove', e => { if (is(e.layer)) { base(); draw() } });
    wants.push(msg => { asked = true; if (msg) { note = msg; shut = false } if (!st.tile || !st.api) draw() });
    core.subs.push((k, up) => { if (k === 'tile') { all.forEach(up ? back : mute); base() } if (st.tile && st.api) { const was = !!bar; shut = asked = false; note = ''; draw(was) } else draw() });
    draw();
  }
  window.VWS = { core, ok, wait, on: f => core.subs.push(f), check: core.check, nedOK, nedHit, nedMiss, need, map, hm, MSG };
})();
