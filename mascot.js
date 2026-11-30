// 마스코트 : 말뚝이(경계점표지) · 땅이(두더지) · 날씨에 따라 옷을 갈아입음
//   MASCOT.malttuk(날씨) / MASCOT.ddangi(날씨) → SVG 글자 · 날씨 = 'rain' | 'snow' | 'sun' | ''
(function () {
  const K = '#1b2340', S = `stroke="${K}" stroke-width="3"`;
  const face = (cx, cy, w, sun) => (w === 'night'
    ? `<path d="M${cx - 13} ${cy - 1}q4 4 8 0M${cx + 5} ${cy - 1}q4 4 8 0" fill="none" ${S} stroke-linecap="round"/>`
    : sun
    ? `<rect x="${cx - 19}" y="${cy - 6}" width="16" height="11" rx="4" fill="${K}"/><rect x="${cx + 3}" y="${cy - 6}" width="16" height="11" rx="4" fill="${K}"/><path d="M${cx - 3} ${cy - 2}h6" stroke="${K}" stroke-width="3"/>`
    : `<circle cx="${cx - 9}" cy="${cy}" r="4" fill="${K}"/><circle cx="${cx + 9}" cy="${cy}" r="4" fill="${K}"/><circle cx="${cx - 7.5}" cy="${cy - 1.5}" r="1.3" fill="#fff"/><circle cx="${cx + 10.5}" cy="${cy - 1.5}" r="1.3" fill="#fff"/>`)
    + `<ellipse cx="${cx - 16}" cy="${cy + 11}" rx="6" ry="4" fill="#f5a3a3"/><ellipse cx="${cx + 16}" cy="${cy + 11}" rx="6" ry="4" fill="#f5a3a3"/>`
    + (w === 'snow' || w === 'night' ? `<ellipse cx="${cx}" cy="${cy + 11}" rx="${w === 'night' ? 2.6 : 3.5}" ry="${w === 'night' ? 2.2 : 3}" fill="${K}"/>` : `<path d="M${cx - 6} ${cy + 10}q6 ${sun ? 8 : 6} 12 0" fill="none" ${S} stroke-linecap="round"/>`);
  function malttuk(w, d) {
    w = nightW(w);
    const sun = w === 'sun';
    if (d && w === 'snow') w = '';   // 기념일 모자가 털모자보다 먼저
    const N = w === 'night';
    let g = `<ellipse cx="60" cy="142" rx="${w === 'snow' ? 50 : 38}" ry="6" fill="${w === 'snow' ? '#eef2f8' : w === 'rain' ? '#a9c6ee' : N ? '#c9cfe8' : '#d9cdb4'}"/>`
      + `<path d="M38 52h44l-4 86H42z" fill="${N ? '#e3eaff' : '#fbf6ea'}" ${S} stroke-linejoin="round"/>`
      + (N ? `<path d="M40 96h40M41 108h38M41.5 120h37M42 132h36" stroke="#9fb3f0" stroke-width="4"/><circle cx="60" cy="102" r="2" fill="${K}"/><circle cx="60" cy="114" r="2" fill="${K}"/>` : '')
      + `<rect x="32" y="26" width="56" height="30" rx="8" fill="#e5484d" ${S}/>`;
    if (w === 'snow') g += `<path d="M32 30q28-40 56 0z" fill="#5c6b8a" ${S}/><circle cx="60" cy="4" r="8" fill="#fff" stroke="${K}" stroke-width="2.5"/>`;
    else if (d === 'xmas') g += SANTA(60, 30, 1);
    else if (N) g += SANTA(60, 30, 1, '#5b6fd6', '#dfe6ff', '#f0c03a');
    else g += `<path d="M53 34h14M60 28v16" stroke="#fff" stroke-width="4" stroke-linecap="round"/>`;
    g += face(60, 80, w, sun);
    if (d === 'jijeok') g += `<path d="M41 96h38l-1.5 30h-35z" fill="#ff8a1f" stroke="${K}" stroke-width="2.5" stroke-linejoin="round"/><path d="M42 108h36M42 116h36" stroke="#e8eef7" stroke-width="3.5"/><path d="M60 96v30" stroke="${K}" stroke-width="2"/>`;
    if (w === 'snow') g += `<path d="M36 100h48v12H36z" fill="#e5484d" stroke="${K}" stroke-width="2.5"/><path d="M70 110v22h10v-22" fill="#e5484d" stroke="${K}" stroke-width="2.5"/>`;
    if (w === 'rain') g += `<path d="M38 104l-16-10" ${S} stroke-linecap="round"/><path d="M82 104l14-16" ${S} stroke-linecap="round"/><path d="M96 88V14" ${S}/>`
      + `<path d="M40 18q56-52 112 0q-9-7-18 0q-10-8-19 0q-9-8-19 0q-10-8-19 0q-9-8-18 0q-10-8-19 0z" transform="translate(-20 0)" fill="#2f7d6d" ${S} stroke-linejoin="round"/>`;
    else if (sun) g += `<path d="M38 100l-18-18M82 100l18-18" ${S} stroke-linecap="round"/>`;
    else if (N) g += `<path d="M38 104l-14 12" ${S} stroke-linecap="round"/><path d="M82 104l10-14" ${S} stroke-linecap="round"/>` + ZZ(96, 40);
    else g += `<path d="M38 104l-16-10" ${S} stroke-linecap="round"/><g class="wave"><path d="M82 104l16-18" ${S} stroke-linecap="round"/>${d === 'nation' ? `<path d="M99 88V36" stroke="#8a6a3a" stroke-width="3" stroke-linecap="round"/><circle cx="99" cy="35" r="2.6" fill="#f0c03a"/>${FLAG(100, 37, .34)}<circle cx="99" cy="84" r="5" fill="#f0c03a" stroke="${K}" stroke-width="2.5"/>` : d === 'dokdo' ? DOKDO_SIGN : d === 'seol' || d === 'chuseok' ? `<g transform="translate(100 84) scale(1.45) translate(-100 -84)">${POUCH(100, 82)}</g>` : `<circle cx="99" cy="84" r="5" fill="#f0c03a" stroke="${K}" stroke-width="2.5"/>`}</g>`;
    return `<svg class="msc" viewBox="0 -14 120 164" aria-hidden="true">${g}</svg>`;
  }
  // 산타 모자 (cx, 모자 아랫단 y, 크기)
  const SANTA = (cx, y, k, c, b, p) => `<g transform="translate(${cx} ${y}) scale(${k})"><path d="M-28 0q4-30 30-32q20 0 34 18l-6 4q-10-10-20-8q8 10 20 18z" fill="${c || '#e5484d'}" stroke="${K}" stroke-width="2.5" stroke-linejoin="round"/><rect x="-32" y="-6" width="64" height="12" rx="6" fill="${b || '#fff'}" stroke="${K}" stroke-width="2.5"/><circle cx="38" cy="-12" r="7" fill="${p || '#fff'}" stroke="${K}" stroke-width="2.5"/></g>`;
  // 쿨쿨 (SVG 안에서 스스로 움직임)
  const ZZ = (x, y) => `<g font-family="sans-serif" font-weight="900" fill="#5b6fd6">`
    + [[0, 0, 13, 0], [9, -12, 17, 1]].map(([dx, dy, f, dl]) => `<text x="${x + dx}" y="${y + dy}" font-size="${f}" opacity="0">z<animate attributeName="opacity" values="0.35;1;0.35" dur="2.4s" begin="${dl}s" repeatCount="indefinite"/><animateTransform attributeName="transform" type="translate" values="0 0;4 -8" dur="2.4s" begin="${dl}s" repeatCount="indefinite"/></text>`).join('') + `</g>`;
  // 저녁 6시 ~ 아침 6시는 잠옷 (비·눈 오는 밤은 비옷·털모자가 먼저)
  const isNight = () => { const h = new Date().getHours(); return h >= 18 || h < 6 };
  const nightW = w => (w === '' || w === 'sun') && isNight() ? 'night' : w;
  // 독도 팻말 (10월 25일) : 왼쪽 서도(높음)·오른쪽 동도(낮음)
  const DOKDO_SIGN = `<path d="M99 88V19" stroke="#8a6a3a" stroke-width="3" stroke-linecap="round"/>`
    + `<rect x="80" y="-8" width="38" height="29" rx="3" fill="#fff" stroke="${K}" stroke-width="2.2"/>`
    + `<text x="99" y="2" text-anchor="middle" font-family="sans-serif" font-weight="900" font-size="8" fill="${K}">독도</text>`
    + `<path d="M82 13.5h34v5.5h-34z" fill="#9fd0f0"/>`
    + `<path d="M85 14l4-10 3 2 2-2 3 10z" fill="#7a9a5e" stroke="${K}" stroke-width="1.4" stroke-linejoin="round"/>`
    + `<path d="M100 14l3-6 3 1 2-1 4 6z" fill="#7a9a5e" stroke="${K}" stroke-width="1.4" stroke-linejoin="round"/>`
    + `<circle cx="99" cy="84" r="5" fill="#f0c03a" stroke="${K}" stroke-width="2.5"/>`;
  // 복주머니
  const POUCH = (x, y) => `<path d="M${x - 9} ${y + 2}q-3 14 9 14q12 0 9-14q-4-4-9-4q-5 0-9 4z" fill="#e5484d" stroke="${K}" stroke-width="2.2"/><path d="M${x - 7} ${y}q7 4 14 0" stroke="#f0c03a" stroke-width="2.5" fill="none"/><path d="M${x - 2} ${y - 4}l-3-5M${x + 2} ${y - 4}l3-5" stroke="${K}" stroke-width="2" stroke-linecap="round"/><circle cx="${x}" cy="${y + 9}" r="2.5" fill="#f0c03a"/>`;
  // 태극기 (가로 60 × 세로 40 기준 · 태극 경계 양끝은 건·곤 대각선 위 · 빨강 위, 파랑 아래)
  function FLAG(x, y, k) {
    const W = 60, H = 40, cx = 30, cy = 20, r = 10, a = Math.atan2(H, W) * 180 / Math.PI;
    const tri = (pat, ang) => {   // 괘 : 가로 = 지름/2, 세로 = 지름/3 (효 두께 지름/12, 사이 지름/24) · 태극과 간격 지름/4
      const D = 2 * r, bw = D / 2, th = D / 12, gp = D / 24; let t = '';
      pat.forEach((v, i) => { const yy = -D / 6 + i * (th + gp);
        t += v ? `<rect x="${-bw / 2}" y="${yy}" width="${bw}" height="${th}" fill="#111"/>` : `<rect x="${-bw / 2}" y="${yy}" width="${(bw - gp) / 2}" height="${th}" fill="#111"/><rect x="${gp / 2}" y="${yy}" width="${(bw - gp) / 2}" height="${th}" fill="#111"/>` });
      const rad = ang * Math.PI / 180, d = r + D / 4 + D / 6;
      return `<g transform="translate(${cx + d * Math.cos(rad)} ${cy + d * Math.sin(rad)}) rotate(${ang + 90})">${t}</g>`;
    };
    const tg = `<g transform="translate(${cx} ${cy}) rotate(${a})"><circle r="${r}" fill="#0047a0"/>`
      + `<path d="M${-r} 0A${r} ${r} 0 0 1 ${r} 0A${r / 2} ${r / 2} 0 0 0 0 0A${r / 2} ${r / 2} 0 0 1 ${-r} 0z" fill="#cd2e3a"/></g>`;
    return `<g transform="translate(${x} ${y}) scale(${k})"><rect width="${W}" height="${H}" fill="#fff" stroke="${K}" stroke-width="2.2"/>${tg}`
      + tri([1, 1, 1], 180 + a) + tri([0, 1, 0], -a) + tri([1, 0, 1], 180 - a) + tri([0, 0, 0], a) + `</g>`;
  }
  const NATION = { '03-01': '3·1절이에요. 대한독립 만세! 🇰🇷', '07-17': '제헌절이에요. 우리 헌법이 태어난 날 🇰🇷', '08-15': '광복절이에요. 빛을 되찾은 날 🇰🇷', '10-01': '국군의 날이에요. 늘 고맙습니다 🇰🇷', '10-03': '개천절이에요. 하늘이 열린 날 🇰🇷', '10-09': '한글날이에요. 세종대왕님 고맙습니다 🇰🇷' };
  function ddangi(w, d) {
    if (d && (w === 'snow' || w === 'rain')) w = '';
    w = nightW(w); const N = w === 'night';
    let g = `<ellipse cx="60" cy="140" rx="44" ry="8" fill="${w === 'snow' ? '#eef2f8' : N ? '#7d6a8f' : '#9b7b52'}"/>`
      + `<path d="M24 136q-3-70 36-76q39 6 36 76z" fill="#c9a06a" ${S} stroke-linejoin="round"/>`;
    if (w === 'rain') g += `<path d="M24 100q36-56 72 0z" fill="#f2b33d" ${S}/>`;
    else g += `<path d="M36 66q6-18 14-4M84 66q-6-18-14-4" fill="#c9a06a" ${S}/>`;
    if (d === 'xmas') g += SANTA(58, 72, .92);
    else if (N) g += SANTA(58, 72, .92, '#f2a3c4', '#fff', '#fff');
    if (d === 'nation') g += `<path d="M101 140V96" stroke="#8a6a3a" stroke-width="2.6" stroke-linecap="round"/>${FLAG(102, 97, .3)}`;
    if (d === 'jijeok') g += `<path d="M30 76q2-30 30-30q28 0 30 30z" fill="#f2c12e" stroke="${K}" stroke-width="2.5"/><rect x="24" y="72" width="72" height="8" rx="4" fill="#f2c12e" stroke="${K}" stroke-width="2.5"/><path d="M60 47v25" stroke="${K}" stroke-width="2"/>`;
    if (w === 'snow') g += `<path d="M34 92q26-34 52 0" fill="none" ${S}/><circle cx="34" cy="94" r="9" fill="#f2b33d" stroke="${K}" stroke-width="2.5"/><circle cx="86" cy="94" r="9" fill="#f2b33d" stroke="${K}" stroke-width="2.5"/>`;
    g += N ? `<path d="M45 103q5 4 10 0M65 103q5 4 10 0" fill="none" ${S} stroke-linecap="round"/>` + ZZ(92, 70) : w === 'sun' ? `<rect x="41" y="98" width="16" height="11" rx="4" fill="${K}"/><rect x="63" y="98" width="16" height="11" rx="4" fill="${K}"/><path d="M57 102h6" stroke="${K}" stroke-width="3"/>`
      : `<circle cx="51" cy="104" r="4" fill="${K}"/><circle cx="69" cy="104" r="4" fill="${K}"/><circle cx="52.5" cy="102.5" r="1.3" fill="#fff"/><circle cx="70.5" cy="102.5" r="1.3" fill="#fff"/>`;
    g += `<ellipse cx="40" cy="118" rx="6" ry="4" fill="#f5a3a3"/><ellipse cx="80" cy="118" rx="6" ry="4" fill="#f5a3a3"/>`;
    g += `<ellipse cx="60" cy="116" rx="6" ry="4.5" fill="#e58a8a" stroke="${K}" stroke-width="2"/>`;
    return `<svg class="msc" viewBox="0 -14 120 164" aria-hidden="true">${g}</svg>`;
  }
  // 날씨 코드(WMO) → 말뚝이 옷
  const kind = c => c == null ? '' : (c >= 71 && c <= 77) || c === 85 || c === 86 ? 'snow' : (c >= 51 && c <= 67) || (c >= 80 && c <= 82) || c >= 95 ? 'rain' : c <= 1 ? 'sun' : '';
  // 기념일 (설·추석은 음력이라 해마다 적어 둠 · 앞뒤 하루 포함)
  const LUNAR = { seol: ['2027-02-07', '2028-01-27', '2029-02-13', '2030-02-03', '2031-01-23'],
    chuseok: ['2027-09-15', '2028-10-03', '2029-09-22', '2030-09-12', '2031-10-01'] };
  const ymd = t => `${t.getFullYear()}-${String(t.getMonth() + 1).padStart(2, '0')}-${String(t.getDate()).padStart(2, '0')}`;
  function day(t) {
    t = t || new Date(); const md = ymd(t).slice(5);
    if (md === '12-24' || md === '12-25') return 'xmas';
    if (md === '04-25') return 'jijeok';
    if (md === '10-25') return 'dokdo';
    if (NATION[md]) return 'nation';
    if (md === '06-06') return 'memorial';
    if (md === '01-01') return 'newyear';
    for (const k in LUNAR) for (const v of LUNAR[k]) { const g = Math.round((t - new Date(v + 'T00:00')) / 864e5); if (g >= -1 && g <= 1) return k }
    return '';
  }
  const DAYMSG = { xmas: '메리 크리스마스! 🎄', jijeok: '오늘은 지적의 날이에요 📐', dokdo: '10월 25일, 독도의 날이에요 🏝️', newyear: '새해 복 많이 받으세요!', seol: '새해 복 많이 받으세요!', chuseok: '풍성한 한가위 보내세요 🌕' };
  // 연속 방문 : 이 브라우저에만 날짜·횟수를 적어 둠 (서버로 보내지 않음)
  let G = null;
  function greet() {
    if (G) return G;
    const today = ymd(new Date()); let v = {};
    try { v = JSON.parse(localStorage.getItem('sg_visit') || '{}') } catch (e) {}
    if (v.d !== today) {
      const gap = v.d ? Math.round((new Date(today + 'T00:00') - new Date(v.d + 'T00:00')) / 864e5) : 0;
      v = { d: today, n: gap === 1 ? (v.n || 1) + 1 : 1, g: gap >= 14 ? gap : 0 };
      try { localStorage.setItem('sg_visit', JSON.stringify(v)) } catch (e) {}
    }
    const d = day(), n = v.n || 1;
    let cls = '', msg = '';
    if (v.g) { cls = 'pop'; msg = '오랜만이에요! 땅이가 보고 싶었대요' }
    else if (n >= 7) { cls = 'dance'; msg = `${n}일 연속 방문! 둘이 신났어요 🎉` }
    else if (n >= 2) { cls = 'hi'; msg = `또 오셨네요! ${n}일째예요 👋` }
    if (d && d !== 'memorial') msg = d === 'nation' ? NATION[ymd(new Date()).slice(5)] : DAYMSG[d];
    if (d === 'memorial') { cls = ''; msg = '' }   // 현충일 : 특별한 것 없이 평소대로 (춤·인사만 쉼)
    if (!msg && isNight()) msg = '저녁이에요. 둘이 잠옷 입고 꾸벅꾸벅 💤';
    return G = { d, n, cls, msg };
  }
  window.MASCOT = { malttuk, ddangi, kind, day, greet };
})();
