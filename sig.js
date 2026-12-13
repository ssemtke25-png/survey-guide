// made by 지적이 : 네 탭 지도 왼쪽 아래 서명 + 캐릭터를 누르면 움직이고 한마디 (개인이 만든 사이트라는 티)
(function () {
  const reduce = matchMedia('(prefers-reduced-motion: reduce)').matches;
  const st = document.createElement('style');
  st.textContent = `.sigb{position:absolute;left:10px;bottom:calc(6px + env(safe-area-inset-bottom));z-index:800;display:inline-flex;align-items:center;gap:5px;font:800 11.5px/1 sans-serif;color:#3b4560;background:rgba(255,255,255,.9);border:1px solid #d9deea;border-radius:999px;padding:3px 10px 3px 4px;cursor:pointer;user-select:none;box-shadow:0 1px 4px rgba(0,0,0,.12)}
.sigb svg{width:18px;height:18px}.sigb:hover{color:#17203a;border-color:#17203a}
.mapwrap .tip{bottom:calc(40px + env(safe-area-inset-bottom))!important}.mapbox .legend{bottom:36px!important}
.sayb{position:fixed;z-index:6000;background:#17203a;color:#fff;font:700 13px/1.45 sans-serif;padding:8px 12px;border-radius:12px;max-width:250px;pointer-events:none;opacity:0;transition:opacity .2s;box-shadow:0 4px 14px rgba(0,0,0,.25)}
.sayb.on{opacity:1}.sayb::after{content:"";position:absolute;left:50%;bottom:-6px;margin-left:-6px;border:6px solid transparent;border-bottom:0;border-top-color:#17203a}.sayb.dn::after{bottom:auto;top:-6px;border:6px solid transparent;border-top:0;border-bottom-color:#17203a}
svg.msc,.gd figure svg,.wxmsc svg{cursor:pointer}
.poke{animation:poke .65s ease}@keyframes poke{0%{transform:translateY(0) rotate(0)}25%{transform:translateY(-12px) rotate(-8deg)}55%{transform:translateY(0) rotate(7deg)}80%{transform:translateY(-4px) rotate(-3deg)}100%{transform:none}}
.spin{animation:spin .7s ease}@keyframes spin{0%{transform:rotate(0)}100%{transform:rotate(360deg)}}`;
  document.head.appendChild(st);
  // 캐릭터별 한마디 (사실만 · 지적·주소 상식 살짝)
  const SAY = {
    '말뚝이': ['저는 경계점표지예요! 땅 모서리를 지켜요', '측량을 하면 경계에 제가 박혀요 📍', '저를 함부로 뽑거나 옮기면 안 돼요!', '지도 선은 참고용, 진짜 경계는 측량으로!'],
    '땅이': ['땅속은 제가 제일 잘 알아요 🕳️', '두더지지만 지적도는 잘 봐요', '오늘도 땅 파는 중…', '공시지가는 해마다 1월 1일 기준이에요'],
    '주소': ['주소를 알면 어디든 갈 수 있어!', '저는 도로명주소 탐험대 대장이에요', '주소는 도로명 + 건물번호로 찾아요 🏠'],
    '명판이': ['여기는 도청대로야!', '길가에 서 있는 파란 도로명판이에요', '길 이름은 제가 큰 소리로 알려 줘요'],
    '지점이': ['산에서 길을 잃어도 내가 찾아줄게!', '길을 잃으면 제 번호를 119에 알려 주세요', '주소가 없는 산·바닷가를 지켜요 ⛰️'],
    '지적이': ['지적이가 취미로 만든 개인 사이트예요 🙂', '틀린 곳을 찾으면 알려 주세요!', '행정기관 서비스가 아니에요 · 공개 자료로 만들었어요']
  };
  const pick = a => a[Math.floor(Math.random() * a.length)];
  let bub = null, tmr = 0;
  function say(el, txt) {
    if (!bub) { bub = document.createElement('div'); bub.className = 'sayb'; document.body.appendChild(bub) }
    bub.textContent = txt; bub.classList.add('on');
    const r = el.getBoundingClientRect(), w = bub.offsetWidth, h = bub.offsetHeight;
    bub.style.left = Math.max(8, Math.min(innerWidth - w - 8, r.left + r.width / 2 - w / 2)) + 'px';
    // 위 공간이 모자라면(화면 맨 위·탭 머리 밑) 캐릭터 아래쪽에 띄움
    const up = r.top - h - 10 >= 56; bub.classList.toggle('dn', !up);
    bub.style.top = (up ? r.top - h - 10 : Math.min(innerHeight - h - 8, r.bottom + 10)) + 'px';
    clearTimeout(tmr); tmr = setTimeout(() => bub.classList.remove('on'), 2600);
  }
  function move(el, cls) { if (reduce) return; el.classList.remove('poke', 'spin'); void el.getBoundingClientRect(); el.classList.add(cls || 'poke'); setTimeout(() => el.classList.remove(cls || 'poke'), 800) }
  const last = {};
  function lineOf(who) { const a = SAY[who] || SAY['지적이']; let t; do t = pick(a); while (a.length > 1 && t === last[who]); last[who] = t; return t }
  document.addEventListener('click', e => {
    const s = e.target.closest && e.target.closest('svg.msc, .gd figure svg');
    if (!s) return;
    let who = '';
    if (s.matches('.gd figure svg')) who = (s.parentElement.querySelector('figcaption') || {}).textContent || '';
    else { const sib = [...s.parentElement.querySelectorAll('svg.msc')]; who = sib.indexOf(s) === 0 ? '말뚝이' : '땅이' }
    e.stopPropagation();
    move(s, Math.random() < .2 ? 'spin' : 'poke'); say(s, lineOf(who.trim()));
    window.__T && __T('캐릭터 누름', { 누구: who.trim() });
  }, true);
  // 서명 : 지도 칸 왼쪽 아래
  function sign() {
    const m = document.getElementById('map'); if (!m || document.querySelector('.sigb')) return;
    const host = m.parentElement, b = document.createElement('button');
    b.type = 'button'; b.className = 'sigb'; b.title = '만든 사람';
    b.innerHTML = '<svg viewBox="0 0 40 40" aria-hidden="true"><rect x="9" y="4" width="22" height="12" rx="4" fill="#e5484d" stroke="#1b2340" stroke-width="2"/><path d="M16 10h8M20 6v8" stroke="#fff" stroke-width="2.4" stroke-linecap="round"/><path d="M12 15h16l-2 21H14z" fill="#fbf6ea" stroke="#1b2340" stroke-width="2" stroke-linejoin="round"/><circle cx="17" cy="23" r="1.8" fill="#1b2340"/><circle cx="23" cy="23" r="1.8" fill="#1b2340"/><path d="M17.5 27q2.5 2.5 5 0" fill="none" stroke="#1b2340" stroke-width="1.6" stroke-linecap="round"/></svg>made by 지적이';
    let n = 0, t0 = 0;
    b.onclick = e => {
      e.stopPropagation(); move(b.querySelector('svg')); say(b, lineOf('지적이')); window.__T && __T('서명 누름');
      const now = Date.now(); n = now - t0 < 1500 ? n + 1 : 1; t0 = now;
      if (n >= 5) { n = 0; brief() }
    };
    host.appendChild(b);
  }
  // ───── 「이달의 경북 부동산」 받기 : 서명을 빠르게 다섯 번 누르면 열림 ─────
  //   data/brief/pub/index.json (달 목록) + {ym}/n.bin (AES-256-GCM 으로 잠근 파일) · 열쇠 = PBKDF2-SHA256(비밀번호, 달마다 소금, 25만 번)
  //   비밀번호는 사이트 어디에도 없음 (Actions 의 BRIEF_PW) · 풀기는 이 브라우저 안에서만
  const BK = 'brief_keys';
  function brief() {
    if (document.querySelector('.bfw')) return;
    const css = document.createElement('style');
    css.textContent = `.bfw{position:fixed;inset:0;z-index:7000;background:rgba(20,26,40,.45);display:flex;align-items:center;justify-content:center;padding:14px}
.bfp{background:#fff;width:100%;max-width:420px;max-height:86vh;overflow:auto;border-radius:10px;padding:18px 18px 14px;font:14px/1.5 sans-serif;color:#1b2340;box-shadow:0 10px 30px rgba(0,0,0,.3)}
.bfp h3{margin:0 0 4px;font-size:17px}.bfp .x{float:right;border:0;background:none;font-size:20px;cursor:pointer;color:#5d6a66;line-height:1}
.bfp .sub{color:#5d6a66;font-size:12.5px;margin:0 0 12px}.bfp input[type=password]{width:100%;font-size:16px;padding:9px 10px;border:1px solid #b8c0d0;border-radius:6px;box-sizing:border-box}
.bfp .go{margin-top:8px;width:100%;padding:10px;border:0;border-radius:6px;background:#1f3864;color:#fff;font-weight:700;font-size:15px;cursor:pointer}
.bfp .er{color:#c8102e;font-weight:700;font-size:13px;min-height:18px;margin-top:6px}.bfp label{font-size:12.5px;color:#3e4b47}
.bfp .m{border-top:1px solid #e1e7e5;padding:10px 0 4px}.bfp .m b{font-size:15px}.bfp .m small{color:#5d6a66;margin-left:6px}
.bfp .fl{display:flex;flex-wrap:wrap;gap:6px;margin-top:7px}.bfp .fl button{border:1px solid #1f3864;background:#fff;color:#1f3864;border-radius:6px;padding:6px 10px;font-weight:700;font-size:13px;cursor:pointer}
.bfp .fl button:disabled{opacity:.5}.bfp .fl button.all{background:#1f3864;color:#fff;font-size:14px;padding:8px 14px}.bfp .fl button.all small{color:#cfd8ea}.bfp .no{color:#8a8f99;font-size:12.5px;margin-top:4px}.bfp .out{margin-top:10px;font-size:12.5px;color:#5d6a66;text-align:right;cursor:pointer;text-decoration:underline}`;
    document.head.appendChild(css);
    const w = document.createElement('div'); w.className = 'bfw';
    w.innerHTML = '<div class="bfp" role="dialog" aria-label="이달의 경북 부동산"><button class="x" aria-label="닫기">×</button><h3>이달의 경북 부동산</h3><p class="sub">담당자용 · 비밀번호를 넣으면 받을 수 있어요</p><div class="bd"></div></div>';
    document.body.appendChild(w);
    const bd = w.querySelector('.bd'), close = () => { w.remove(); css.remove() };
    w.querySelector('.x').onclick = close; w.onclick = e => { if (e.target === w) close() };
    const enc = new TextEncoder(), ub = s => Uint8Array.from(atob(s), c => c.charCodeAt(0));
    const kb = n => n > 1048576 ? (n / 1048576).toFixed(1) + 'MB' : Math.max(1, Math.round(n / 1024)) + 'KB';
    const ymk = y => `${y.slice(0, 4)}년 ${+y.slice(4)}월호`;
    let IX = null, KEYS = {};
    async function open_(raw, iv_ct) { const k = await crypto.subtle.importKey('raw', raw, 'AES-GCM', false, ['decrypt']); return crypto.subtle.decrypt({ name: 'AES-GCM', iv: iv_ct.slice(0, 12) }, k, iv_ct.slice(12)) }
    async function derive(pw, salt) {
      const base = await crypto.subtle.importKey('raw', enc.encode(pw), 'PBKDF2', false, ['deriveBits']);
      return new Uint8Array(await crypto.subtle.deriveBits({ name: 'PBKDF2', hash: 'SHA-256', salt: ub(salt), iterations: IX.it || 250000 }, base, 256));
    }
    async function ok(raw, m) { try { await open_(raw, ub(m.chk)); return true } catch (e) { return false } }
    function ask(msg) {
      bd.innerHTML = '<input type="password" placeholder="비밀번호" autocomplete="off"><label><input type="checkbox" class="rm"> 이 기기에서 기억하기</label><button class="go">열기</button><div class="er"></div>';
      const ip = bd.querySelector('input[type=password]'), er = bd.querySelector('.er'), go = bd.querySelector('.go'); er.textContent = msg || '';
      const run = async () => {
        if (!ip.value) return; go.disabled = true; go.textContent = '확인 중…'; er.textContent = '';
        const K = {};
        for (const m of IX.months) { const raw = await derive(ip.value, m.salt); if (await ok(raw, m)) K[m.ym] = raw }
        go.disabled = false; go.textContent = '열기';
        if (!Object.keys(K).length) { er.textContent = '비밀번호가 맞지 않아요'; ip.select(); return }
        KEYS = K;
        if (bd.querySelector('.rm').checked) try { localStorage.setItem(BK, JSON.stringify(Object.fromEntries(Object.entries(K).map(([y, r]) => [y, btoa(String.fromCharCode(...r))])))) } catch (e) {}
        list();
      };
      go.onclick = run; ip.onkeydown = e => { if (e.key === 'Enter') run() }; setTimeout(() => ip.focus(), 50);
    }
    // 압축 파일 하나로 : 풀린 파일들을 브라우저 안에서 zip(무압축)으로 묶음 · 따로 프로그램 없음
    const CRC = (() => { const t = new Uint32Array(256); for (let n = 0; n < 256; n++) { let c = n; for (let k = 0; k < 8; k++) c = c & 1 ? 0xEDB88320 ^ (c >>> 1) : c >>> 1; t[n] = c >>> 0 } return t })();
    const crc32 = b => { let c = 0xFFFFFFFF; for (let i = 0; i < b.length; i++) c = CRC[(c ^ b[i]) & 255] ^ (c >>> 8); return (c ^ 0xFFFFFFFF) >>> 0 };
    function zip(files) {   // files : [{n:이름, d:Uint8Array}]
      const parts = [], cen = []; let off = 0;
      const now = new Date(), tm = (now.getHours() << 11) | (now.getMinutes() << 5) | (now.getSeconds() >> 1), dt = ((now.getFullYear() - 1980) << 9) | ((now.getMonth() + 1) << 5) | now.getDate();
      for (const f of files) {
        const nm = enc.encode(f.n), c = crc32(f.d), h = new DataView(new ArrayBuffer(30));
        [[0, 0x04034b50, 4], [4, 20, 2], [6, 0x0800, 2], [8, 0, 2], [10, tm, 2], [12, dt, 2], [14, c, 4], [18, f.d.length, 4], [22, f.d.length, 4], [26, nm.length, 2], [28, 0, 2]].forEach(([o, v, z]) => z === 4 ? h.setUint32(o, v, true) : h.setUint16(o, v, true));
        parts.push(new Uint8Array(h.buffer), nm, f.d);
        const e = new DataView(new ArrayBuffer(46));
        [[0, 0x02014b50, 4], [4, 20, 2], [6, 20, 2], [8, 0x0800, 2], [10, 0, 2], [12, tm, 2], [14, dt, 2], [16, c, 4], [20, f.d.length, 4], [24, f.d.length, 4], [28, nm.length, 2], [30, 0, 2], [32, 0, 2], [34, 0, 2], [36, 0, 2], [38, 0, 4], [42, off, 4]].forEach(([o, v, z]) => z === 4 ? e.setUint32(o, v, true) : e.setUint16(o, v, true));
        cen.push(new Uint8Array(e.buffer), nm); off += 30 + nm.length + f.d.length;
      }
      const cs = cen.reduce((a, b) => a + b.length, 0), end = new DataView(new ArrayBuffer(22));
      [[0, 0x06054b50, 4], [4, 0, 2], [6, 0, 2], [8, files.length, 2], [10, files.length, 2], [12, cs, 4], [16, off, 4], [20, 0, 2]].forEach(([o, v, z]) => z === 4 ? end.setUint32(o, v, true) : end.setUint16(o, v, true));
      return new Blob([...parts, ...cen, new Uint8Array(end.buffer)], { type: 'application/zip' });
    }
    function save(blob, name) { const a = document.createElement('a'); a.href = URL.createObjectURL(blob); a.download = name; document.body.appendChild(a); a.click(); setTimeout(() => { URL.revokeObjectURL(a.href); a.remove() }, 4000) }
    async function getF(m, f) { const r = await fetch('data/brief/pub/' + f.f, { cache: 'no-store' }); if (!r.ok) throw new Error(r.status); return new Uint8Array(await open_(KEYS[m.ym], new Uint8Array(await r.arrayBuffer()))) }
    function list() {
      bd.innerHTML = IX.months.map(m => `<div class="m"><b>${ymk(m.ym)}</b><small>${m.made} 올림</small>` + (KEYS[m.ym]
        ? `<div class="fl"><button class="all" data-y="${m.ym}">📦 전부 한 번에 (zip) <small>${kb(m.files.reduce((a, f) => a + f.s, 0))}</small></button></div><div class="fl">` + m.files.map((f, i) => `<button data-y="${m.ym}" data-i="${i}">${f.t} <small>${kb(f.s)}</small></button>`).join('') + '</div>'
        : '<div class="no">이 호는 다른 비밀번호로 잠겨 있어요</div>') + '</div>').join('') + '<div class="out">잠그기</div>';
      bd.querySelectorAll('.fl button.all').forEach(b => b.onclick = async () => {
        const m = IX.months.find(x => x.ym === b.dataset.y), t = b.innerHTML; b.disabled = true; b.textContent = '묶는 중…';
        try { const fs = []; for (const f of m.files) fs.push({ n: f.n, d: await getF(m, f) }); save(zip(fs), `이달의경북부동산_${m.ym}.zip`); window.__T && __T('부동산 동향 받기', { 파일: '전부' }) }
        catch (e) { alert0('못 받았어요 · 잠시 뒤 다시 해 주세요') }
        b.disabled = false; b.innerHTML = t;
      });
      bd.querySelectorAll('.fl button:not(.all)').forEach(b => b.onclick = async () => {
        const m = IX.months.find(x => x.ym === b.dataset.y), f = m.files[+b.dataset.i], t = b.innerHTML;
        b.disabled = true; b.textContent = '받는 중…';
        try {
          const r = await fetch('data/brief/pub/' + f.f, { cache: 'no-store' }); if (!r.ok) throw new Error(r.status);
          const data = await open_(KEYS[m.ym], new Uint8Array(await r.arrayBuffer()));
          const a = document.createElement('a'); a.href = URL.createObjectURL(new Blob([data])); a.download = f.n;
          document.body.appendChild(a); a.click(); setTimeout(() => { URL.revokeObjectURL(a.href); a.remove() }, 4000);
          window.__T && __T('부동산 동향 받기', { 파일: f.t });
        } catch (e) { alert0('못 받았어요 · 잠시 뒤 다시 해 주세요') }
        b.disabled = false; b.innerHTML = t;
      });
      bd.querySelector('.out').onclick = () => { try { localStorage.removeItem(BK) } catch (e) {} KEYS = {}; ask() };
    }
    function alert0(t) { const e = document.createElement('div'); e.className = 'er'; e.textContent = t; bd.prepend(e); setTimeout(() => e.remove(), 3500) }
    bd.innerHTML = '<p class="sub">불러오는 중…</p>';
    fetch('data/brief/pub/index.json', { cache: 'no-store' }).then(r => r.ok ? r.json() : null).then(async ix => {
      if (!ix || !ix.months || !ix.months.length) { bd.innerHTML = '<p class="sub">아직 올라온 호가 없어요</p>'; return }
      IX = ix;
      let saved = {}; try { saved = JSON.parse(localStorage.getItem(BK) || '{}') } catch (e) {}
      for (const m of IX.months) if (saved[m.ym]) { const raw = ub(saved[m.ym]); if (await ok(raw, m)) KEYS[m.ym] = raw }
      // 기억한 열쇠가 하나라도 맞으면 바로 목록 (새 호는 같은 비밀번호면 그때 다시 물음)
      if (Object.keys(KEYS).length && IX.months.every(m => KEYS[m.ym] || !saved[m.ym])) { if (IX.months.some(m => !KEYS[m.ym])) ask('새 호가 올라왔어요 · 비밀번호를 한 번 더 넣어 주세요'); else list() }
      else ask();
    }).catch(() => { bd.innerHTML = '<p class="sub">목록을 못 불러왔어요</p>' });
  }
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', sign); else sign();
})();
