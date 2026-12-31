// 날씨 : 기상청 예보 모델(KMA)을 Open-Meteo로 받음 · 키 없음 · 보는 자리 한 곳만 물어봄 (0.1도 칸마다 30분 기억)
//   지도 위 날씨 칩 + 날씨 그림 (비·눈·구름·햇살) (켜기·끄기 가능 · '움직임 줄이기' 설정이면 꺼진 채로 시작)
//   쓰는 법 : WX.attach(map, {top:'150px', left:'12px'})  · 결과는 window 이벤트 'wx' (e.detail = 날씨) 로도 알려 줌
(function () {
  const CODE = c => c == null ? ['', '날씨'] : c === 0 ? ['☀️', '맑음'] : c <= 2 ? ['🌤️', '구름 조금'] : c === 3 ? ['☁️', '흐림'] : c <= 48 ? ['🌫️', '안개']
    : c <= 57 ? ['🌦️', '이슬비'] : c <= 67 ? ['🌧️', '비'] : c <= 77 ? ['🌨️', '눈'] : c <= 82 ? ['🌧️', '소나기'] : c <= 86 ? ['🌨️', '눈'] : ['⛈️', '뇌우'];
  // 그림 종류 : 비·눈 / 흐림·안개는 구름이 흐릿하게 떠다님 / 맑은 낮엔 왼쪽 위에서 햇살이 은은하게 (밤에 맑으면 그림 없음)
  const kind = c => { if (c == null) return ''; if ((c >= 71 && c <= 77) || c === 85 || c === 86) return 'snow'; if ((c >= 51 && c <= 67) || (c >= 80 && c <= 82) || c >= 95) return 'rain';
    if (c >= 2) return 'cloud'; const h = new Date().getHours(); return h >= 7 && h < 18 ? 'sun' : '' };
  const C = {}, DAY = ['일', '월', '화', '수', '목', '금', '토'];
  // 컴퓨터가 '애니메이션 효과 끄기'(움직임 줄이기)면 처음엔 꺼진 채로 시작 · 단추는 늘 보이고, 직접 켜면 그 선택을 따름 ('1' 끔 · '0' 켬)
  const RM = window.matchMedia && matchMedia('(prefers-reduced-motion: reduce)').matches;
  let OFF = !!RM, HIDE = false; try { const v = localStorage.getItem('sg_wxoff'); OFF = v === '1' || (v !== '0' && !!RM); HIDE = localStorage.getItem('sg_wxhide') === '1' } catch (e) {}
  function get(la, lo) {
    const k = la.toFixed(1) + ',' + lo.toFixed(1), now = Date.now();
    if (C[k] && now - C[k].t < 18e5) return C[k].p;
    const q = `latitude=${la.toFixed(2)}&longitude=${lo.toFixed(2)}&timezone=Asia%2FSeoul&forecast_days=3`
      + '&current=weather_code,temperature_2m,precipitation,snowfall&daily=weather_code,temperature_2m_max,temperature_2m_min,precipitation_sum,snowfall_sum';
    const one = m => fetch('https://api.open-meteo.com/v1/forecast?' + q + (m ? '&models=' + m : '')).then(r => r.ok ? r.json() : null).catch(() => null);
    // 기상청 모델 먼저 · 비어 있으면 기본 모델로
    const p = one('kma_seamless').then(d => d && d.current && d.current.weather_code != null ? Object.assign(d, { src: 'kma' }) : one('').then(x => x && Object.assign(x, { src: 'om' })));
    C[k] = { t: now, p }; return p;
  }
  function attach(map, opt) {
    opt = opt || {}; const box = map.getContainer();
    const cv = document.createElement('canvas'); cv.className = 'wxfx'; cv.setAttribute('aria-hidden', 'true');
    cv.style.cssText = 'position:absolute;inset:0;width:100%;height:100%;pointer-events:none;z-index:450';
    const POS = `position:absolute;z-index:800;${opt.top ? 'top:' + opt.top + ';' : ''}${opt.bottom ? 'bottom:' + opt.bottom + ';' : ''}left:${opt.left || '12px'}`;
    const wrap = document.createElement('div'); wrap.className = 'wxwrap'; wrap.style.cssText = POS + ';max-width:calc(100% - 100px);display:flex;flex-direction:column;align-items:flex-start;gap:4px';
    const chip = document.createElement('div'); chip.className = 'wxchip'; chip.hidden = true;
    // 칩 아래 한 칸 : 비·눈 그림 켜기/끄기 (그릴 날씨가 있을 때만 보임)
    const fxb = document.createElement('button'); fxb.type = 'button'; fxb.className = 'wxfxb'; fxb.hidden = true;
    const mini = document.createElement('button'); mini.type = 'button'; mini.className = 'wxmini'; mini.hidden = true; mini.title = '날씨 다시 보기'; mini.setAttribute('aria-label', '날씨 다시 보기');
    mini.style.cssText = POS;
    wrap.appendChild(chip); wrap.appendChild(fxb); box.appendChild(cv); box.appendChild(wrap); box.appendChild(mini);
    const setHide = h => { HIDE = h; try { localStorage.setItem('sg_wxhide', h ? '1' : '') } catch (_) {} chip.classList.remove('open'); chip.hidden = h || !last; mini.hidden = !h || !last; fxb.hidden = h || !last || !fx; start() };
    mini.onclick = e => { e.stopPropagation(); setHide(false) };
    if (!document.getElementById('wxcss')) { const st = document.createElement('style'); st.id = 'wxcss';
      st.textContent = '.wxchip{background:rgba(255,255,255,.95);border:1.5px solid #1b2340;border-radius:10px;padding:5px 10px;font:600 13px/1.45 inherit;color:#1b2340;box-shadow:0 2px 8px rgba(0,0,0,.25);cursor:pointer;user-select:none}'
        + '.wxchip b{font-size:14px}.wxchip small{font-weight:400;color:#555}.wxchip .wd{display:none;margin-top:4px;border-top:1px dashed #bbb;padding-top:4px;font-weight:500}.wxchip.open .wd{display:block}'
        + '.wxchip .wxx{border:0;background:none;color:#666;font-size:15px;line-height:1;padding:0 0 0 8px;cursor:pointer;vertical-align:-1px}.wxmini{background:rgba(255,255,255,.95);border:1.5px solid #1b2340;border-radius:50%;width:34px;height:34px;font-size:17px;cursor:pointer;box-shadow:0 2px 8px rgba(0,0,0,.25);padding:0}'
        + '.wxchip.open+.wxfxb{display:none}.wxfxb{background:rgba(255,255,255,.95);border:1.5px solid #1b2340;border-radius:8px;padding:3px 9px;font:600 12px/1.4 inherit;color:#1b2340;box-shadow:0 2px 8px rgba(0,0,0,.25);cursor:pointer}.wxfxb.off{color:#666;border-color:#888}'
        + '.wxchip .wd .wxmsc{display:flex;justify-content:center;align-items:flex-end;gap:2px;margin:2px 0 4px}.wxchip .wd .wxmsc .msc{width:64px;height:auto}.wxchip .wd .wxmsc .msc:last-child{width:52px}'
        + '.wxchip .wd div:not(.wxmsc){display:flex;gap:8px;justify-content:space-between}.wxchip .wx0{border:0;background:none;color:#666;font-size:12px;padding:2px 0 0;cursor:pointer;text-decoration:underline}';
      document.head.appendChild(st); }
    L.DomEvent && (L.DomEvent.disableClickPropagation(wrap), L.DomEvent.disableClickPropagation(mini), L.DomEvent.disableScrollPropagation(wrap));
    let fx = '', amt = 0, parts = [], raf = 0, seq = 0, MOV = false;
    chip.onclick = e => { if (e.target.closest('.wxx')) { e.stopPropagation(); setHide(true); return } if (e.target.closest('.wx0')) { e.stopPropagation(); fxb.onclick(e); return } chip.classList.toggle('open') };
    fxb.onclick = e => { e.stopPropagation(); OFF = !OFF; try { localStorage.setItem('sg_wxoff', OFF ? '1' : '0') } catch (_) {} start(); show() };
    // 지도를 끌거나 확대하는 동안에는 비·눈을 멈춤 (손을 떼면 다시 내림) : 느린 PC에서 지도가 버벅이지 않게
    map.on('movestart zoomstart', () => { if (MOV) return; MOV = true; cancelAnimationFrame(raf); const c = cv.getContext('2d'); c.clearRect(0, 0, cv.width, cv.height) });
    map.on('moveend', () => { if (!MOV) return; MOV = false; start() });
    // 날씨 그림은 지도를 움직인 뒤 15초 동안만 움직이고 멈춤 : 계속 돌면 느린 PC에서 사이트 전체가 무거워짐
    let stopT = 0;
    function start() {
      cancelAnimationFrame(raf); clearTimeout(stopT); const ctx = cv.getContext('2d');
      stopT = setTimeout(() => { cancelAnimationFrame(raf); let a = 1; const f = () => { a -= .08; cv.style.opacity = Math.max(0, a); if (a > 0) requestAnimationFrame(f); else { ctx.clearRect(0, 0, cv.width, cv.height); cv.style.opacity = '' } }; f() }, 15000);
      cv.style.opacity = '';
      if (!fx || OFF || HIDE || MOV) { ctx.clearRect(0, 0, cv.width, cv.height); return }
      const W = cv.width = box.clientWidth, H = cv.height = box.clientHeight;
      if (fx === 'cloud') {   // 구름 : 미리 그려 둔 흐린 구름 몇 장이 천천히 오른쪽으로 흘러감
        const n = Math.max(3, Math.round([0, 3, 5, 7][amt] * W / 1200)), fog = amt >= 3;
        const mk = () => { const w = 260 + Math.random() * 240, h = w * .45, o = document.createElement('canvas'); o.width = w + 60; o.height = h + 60; const g = o.getContext('2d');
          g.filter = 'blur(14px)'; g.fillStyle = '#fff';
          for (let i = 0; i < 6; i++) { g.beginPath(); g.arc(30 + w * (.15 + i * .14), 30 + h * (.55 + Math.sin(i * 1.7) * .15), h * (.28 + Math.random() * .22), 0, 6.28); g.fill() }
          return { o, x: Math.random() * (W + 400) - 400, y: Math.random() * H * .85 - 40, v: .12 + Math.random() * .22, a: (fog ? .5 : .3) + Math.random() * .12 } };
        parts = Array.from({ length: n }, mk);
        let last = 0;
        const tick = t => { raf = requestAnimationFrame(tick); if (t - last < 33) return; last = t; ctx.clearRect(0, 0, W, H);
          for (const p of parts) { ctx.globalAlpha = p.a; ctx.drawImage(p.o, p.x, p.y); p.x += p.v; if (p.x > W) { Object.assign(p, mk()); p.x = -p.o.width } }
          ctx.globalAlpha = 1 };
        raf = requestAnimationFrame(tick); return }
      if (fx === 'sun') {     // 햇살 : 왼쪽 위 모서리에서 은은한 빛 번짐만 (빛줄기·방사선 무늬는 넣지 않음) · 아주 천천히 숨쉬듯
        let last = 0;
        const tick = t => { raf = requestAnimationFrame(tick); if (t - last < 50) return; last = t; ctx.clearRect(0, 0, W, H);
          const k = .5 + .5 * Math.sin(t / 2600), R = Math.max(W, H) * .55, cx = W * .05, cy = -H * .05;
          const g = ctx.createRadialGradient(cx, cy, 0, cx, cy, R); g.addColorStop(0, `rgba(255,210,110,${.42 + .08 * k})`); g.addColorStop(.4, `rgba(255,222,140,${.14 + .04 * k})`); g.addColorStop(1, 'rgba(255,230,160,0)');
          ctx.fillStyle = g; ctx.fillRect(0, 0, W, H);
          };
        raf = requestAnimationFrame(tick); return }
      const n = Math.min(260, Math.round(Math.min(1, .35 + amt / 6) * (fx === 'snow' ? 120 : 180) * W * H / 1.2e6));
      parts = Array.from({ length: n }, () => ({ x: Math.random() * W, y: Math.random() * H, v: fx === 'snow' ? .6 + Math.random() * 1.2 : 9 + Math.random() * 7, r: 1 + Math.random() * 2.2, d: Math.random() * 6.28 }));
      let last = 0;
      const tick = t => { raf = requestAnimationFrame(tick); if (t - last < 33) return; last = t; ctx.clearRect(0, 0, W, H);   // 초당 30번만 그림
        if (fx === 'rain') { ctx.strokeStyle = 'rgba(170,200,255,.55)'; ctx.lineWidth = 1.2; ctx.beginPath();
          for (const p of parts) { ctx.moveTo(p.x, p.y); ctx.lineTo(p.x - 2, p.y + 12); p.y += p.v * 2; p.x -= 2.4; if (p.y > H) { p.y = -14; p.x = Math.random() * (W + 40) } } ctx.stroke() }
        else { ctx.fillStyle = 'rgba(255,255,255,.9)';
          for (const p of parts) { ctx.beginPath(); ctx.arc(p.x, p.y, p.r, 0, 6.28); ctx.fill(); p.d += .04; p.y += p.v * 2; p.x += Math.sin(p.d) * 1.2; if (p.y > H) { p.y = -4; p.x = Math.random() * W } } } };
      raf = requestAnimationFrame(tick);
    }
    let last = null;
    function show() { const d = last; if (!d) return; const c = d.current, D = d.daily, h = new Date().getHours(), [ic0, nm] = CODE(c.weather_code), ic = (h >= 18 || h < 6) && c.weather_code <= 2 ? '🌙' : ic0;
      const days = D.time.map((t, i) => { const dt = new Date(t + 'T00:00:00'), [e, w] = CODE(D.weather_code[i]), rn = D.precipitation_sum[i], sn = D.snowfall_sum[i];
        return `<div><span>${i ? DAY[dt.getDay()] + '요일' : '오늘'} ${e} ${w}</span><span>${Math.round(D.temperature_2m_min[i])}° / ${Math.round(D.temperature_2m_max[i])}°${sn > .2 ? ` · 눈 ${sn.toFixed(1)}cm` : rn >= 1 ? ` · 비 ${Math.round(rn)}mm` : ''}</span></div>` }).join('');
      chip.innerHTML = `${ic} <b>${Math.round(c.temperature_2m)}°</b> ${nm} <small>· 3일 예보 보기</small><button type="button" class="wxx" aria-label="날씨 끄기" title="날씨 끄기">✕</button><div class="wd">${window.MASCOT ? `<div class="wxmsc">${MASCOT.malttuk(MASCOT.kind(c.weather_code), MASCOT.day && MASCOT.day())}${MASCOT.ddangi(MASCOT.kind(c.weather_code), MASCOT.day && MASCOT.day())}</div>` : ''}${days}<div><small>${d.src === 'kma' ? '기상청 예보 모델' : '날씨 예보'} · Open-Meteo 제공</small>${fx ? `<button type="button" class="wx0">${OFF ? '날씨 그림 켜기' : '날씨 그림 끄기'}</button>` : ''}</div></div>`;
      chip.hidden = HIDE; mini.hidden = !HIDE;
      fxb.hidden = HIDE || !fx; fxb.classList.toggle('off', OFF); fxb.textContent = ({ snow: '🌨️ 눈', rain: '🌧️ 비', cloud: '☁️ 구름', sun: '☀️ 햇살' }[fx] || '') + ' 그림 ' + (OFF ? '켜기' : '끄기'); mini.textContent = ic || '🌤️' }
    async function upd() { const c = map.getCenter(), my = ++seq; if (map.getZoom() < 8) return;
      const d = await get(c.lat, c.lng); if (my !== seq || !d || !d.current) return; last = d;
      const wc = d.current.weather_code, k = kind(wc), a = k === 'cloud' ? (wc === 2 ? 1 : wc === 3 ? 2 : 3) : (d.current.precipitation || 0) + (d.current.snowfall || 0) * 3;
      if (k !== fx || Math.abs(a - amt) > .5) { fx = k; amt = a; start() } show();
      window.dispatchEvent(new CustomEvent('wx', { detail: d })) }
    let tm = 0; map.on('moveend', () => { clearTimeout(tm); tm = setTimeout(upd, 400) }); map.on('resize', () => start());
    document.addEventListener('visibilitychange', () => document.hidden ? cancelAnimationFrame(raf) : start());
    setTimeout(upd, 600);
    return { refresh: upd };
  }
  // 3일 안에 비·눈 소식 : [{요일, 종류, 양}] (측량 안내 등에 씀)
  function wet(d) { if (!d || !d.daily) return []; const D = d.daily;
    return D.time.map((t, i) => ({ i, day: i ? DAY[new Date(t + 'T00:00:00').getDay()] + '요일' : '오늘', snow: D.snowfall_sum[i] > .2, mm: D.precipitation_sum[i] }))
      .filter(x => x.snow || x.mm >= 1) }
  window.WX = { attach, wet };
})();
