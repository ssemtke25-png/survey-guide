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
    b.onclick = e => { e.stopPropagation(); move(b.querySelector('svg')); say(b, lineOf('지적이')); window.__T && __T('서명 누름') };
    host.appendChild(b);
  }
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', sign); else sign();
})();
