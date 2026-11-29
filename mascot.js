// 마스코트 : 말뚝이(경계점표지) · 땅이(두더지) · 날씨에 따라 옷을 갈아입음
//   MASCOT.malttuk(날씨) / MASCOT.ddangi(날씨) → SVG 글자 · 날씨 = 'rain' | 'snow' | 'sun' | ''
(function () {
  const K = '#1b2340', S = `stroke="${K}" stroke-width="3"`;
  const face = (cx, cy, w, sun) => (sun
    ? `<rect x="${cx - 19}" y="${cy - 6}" width="16" height="11" rx="4" fill="${K}"/><rect x="${cx + 3}" y="${cy - 6}" width="16" height="11" rx="4" fill="${K}"/><path d="M${cx - 3} ${cy - 2}h6" stroke="${K}" stroke-width="3"/>`
    : `<circle cx="${cx - 9}" cy="${cy}" r="4" fill="${K}"/><circle cx="${cx + 9}" cy="${cy}" r="4" fill="${K}"/><circle cx="${cx - 7.5}" cy="${cy - 1.5}" r="1.3" fill="#fff"/><circle cx="${cx + 10.5}" cy="${cy - 1.5}" r="1.3" fill="#fff"/>`)
    + `<ellipse cx="${cx - 16}" cy="${cy + 11}" rx="6" ry="4" fill="#f5a3a3"/><ellipse cx="${cx + 16}" cy="${cy + 11}" rx="6" ry="4" fill="#f5a3a3"/>`
    + (w === 'snow' ? `<ellipse cx="${cx}" cy="${cy + 11}" rx="3.5" ry="3" fill="${K}"/>` : `<path d="M${cx - 6} ${cy + 10}q6 ${sun ? 8 : 6} 12 0" fill="none" ${S} stroke-linecap="round"/>`);
  function malttuk(w) {
    const sun = w === 'sun';
    let g = `<ellipse cx="60" cy="142" rx="${w === 'snow' ? 50 : 38}" ry="6" fill="${w === 'snow' ? '#eef2f8' : w === 'rain' ? '#a9c6ee' : '#d9cdb4'}"/>`
      + `<path d="M38 52h44l-4 86H42z" fill="#fbf6ea" ${S} stroke-linejoin="round"/>`
      + `<rect x="32" y="26" width="56" height="30" rx="8" fill="#e5484d" ${S}/>`;
    if (w === 'snow') g += `<path d="M32 30q28-40 56 0z" fill="#5c6b8a" ${S}/><circle cx="60" cy="4" r="8" fill="#fff" stroke="${K}" stroke-width="2.5"/>`;
    else g += `<path d="M53 34h14M60 28v16" stroke="#fff" stroke-width="4" stroke-linecap="round"/>`;
    g += face(60, 80, w, sun);
    if (w === 'snow') g += `<path d="M36 100h48v12H36z" fill="#e5484d" stroke="${K}" stroke-width="2.5"/><path d="M70 110v22h10v-22" fill="#e5484d" stroke="${K}" stroke-width="2.5"/>`;
    if (w === 'rain') g += `<path d="M38 104l-16-10" ${S} stroke-linecap="round"/><path d="M82 104l14-16" ${S} stroke-linecap="round"/><path d="M96 88V14" ${S}/>`
      + `<path d="M40 18q56-52 112 0q-9-7-18 0q-10-8-19 0q-9-8-19 0q-10-8-19 0q-9-8-18 0q-10-8-19 0z" transform="translate(-20 0)" fill="#2f7d6d" ${S} stroke-linejoin="round"/>`;
    else if (sun) g += `<path d="M38 100l-18-18M82 100l18-18" ${S} stroke-linecap="round"/>`;
    else g += `<path d="M38 104l-16-10" ${S} stroke-linecap="round"/><g class="wave"><path d="M82 104l16-18" ${S} stroke-linecap="round"/><circle cx="99" cy="84" r="5" fill="#f0c03a" stroke="${K}" stroke-width="2.5"/></g>`;
    return `<svg class="msc" viewBox="0 -14 120 164" aria-hidden="true">${g}</svg>`;
  }
  function ddangi(w) {
    let g = `<ellipse cx="60" cy="140" rx="44" ry="8" fill="${w === 'snow' ? '#eef2f8' : '#9b7b52'}"/>`
      + `<path d="M24 136q-3-70 36-76q39 6 36 76z" fill="#c9a06a" ${S} stroke-linejoin="round"/>`;
    if (w === 'rain') g += `<path d="M24 100q36-56 72 0z" fill="#f2b33d" ${S}/>`;
    else g += `<path d="M36 66q6-18 14-4M84 66q-6-18-14-4" fill="#c9a06a" ${S}/>`;
    if (w === 'snow') g += `<path d="M34 92q26-34 52 0" fill="none" ${S}/><circle cx="34" cy="94" r="9" fill="#f2b33d" stroke="${K}" stroke-width="2.5"/><circle cx="86" cy="94" r="9" fill="#f2b33d" stroke="${K}" stroke-width="2.5"/>`;
    g += w === 'sun' ? `<rect x="41" y="98" width="16" height="11" rx="4" fill="${K}"/><rect x="63" y="98" width="16" height="11" rx="4" fill="${K}"/><path d="M57 102h6" stroke="${K}" stroke-width="3"/>`
      : `<circle cx="51" cy="104" r="4" fill="${K}"/><circle cx="69" cy="104" r="4" fill="${K}"/><circle cx="52.5" cy="102.5" r="1.3" fill="#fff"/><circle cx="70.5" cy="102.5" r="1.3" fill="#fff"/>`;
    g += `<ellipse cx="40" cy="118" rx="6" ry="4" fill="#f5a3a3"/><ellipse cx="80" cy="118" rx="6" ry="4" fill="#f5a3a3"/>`;
    g += `<ellipse cx="60" cy="116" rx="6" ry="4.5" fill="#e58a8a" stroke="${K}" stroke-width="2"/>`;
    return `<svg class="msc" viewBox="0 -14 120 164" aria-hidden="true">${g}</svg>`;
  }
  // 날씨 코드(WMO) → 말뚝이 옷
  const kind = c => c == null ? '' : (c >= 71 && c <= 77) || c === 85 || c === 86 ? 'snow' : (c >= 51 && c <= 67) || (c >= 80 && c <= 82) || c >= 95 ? 'rain' : c <= 1 ? 'sun' : '';
  window.MASCOT = { malttuk, ddangi, kind };
})();
