// 동네 자료 : 전국 파일 대신 지금 보는 동네의 칸(0.5도, 약 50km)만 받음 · data/near/{위도칸}_{경도칸}.json (scripts/near_split.py 가 나눔)
//   NEAR.box(종류, 남, 서, 북, 동) · NEAR.around(종류, 위도, 경도, km) → 줄 목록   ·   NEAR.air(위도, 경도) → 드론 구역
//   종류 : 's' 학교 · 'm' 전통시장   ·   하나라도 못 받으면 null → 부르는 쪽이 전국 파일을 받음 (빈 화면·잘못된 '없음'을 막으려고)
(function () {
  const G = 2, I0 = 66, I1 = 77, J0 = 249, J1 = 263, C = {};
  const cell = (i, j) => { const k = i + '_' + j; return C[k] || (C[k] = fetch('data/near/' + k + '.json').then(r => r.ok ? r.json() : null).catch(() => null).then(d => { if (!d) setTimeout(() => delete C[k], 60000); return d })) };
  const info = {};
  async function box(k, s, w, n, e) {
    const ks = [], f = Math.floor;
    for (let i = Math.max(I0, f(s * G)); i <= Math.min(I1, f(n * G)); i++) for (let j = Math.max(J0, f(w * G)); j <= Math.min(J1, f(e * G)); j++) ks.push([i, j]);
    if (ks.length > 16) return null;   // 너무 넓게 볼 때는 전국 파일이 나음
    const D = await Promise.all(ks.map(c => cell(...c))); if (D.some(d => !d || !d[k])) return null;
    if (D[0] && D[0].mi) Object.assign(info, D[0].mi);
    return D.flatMap(d => d[k]);
  }
  const around = (k, la, lo, km) => { const dy = km / 110, dx = km / (110 * Math.cos(la * Math.PI / 180)); return box(k, la - dy, lo - dx, la + dy, lo + dx) };
  async function air(la, lo) {
    const i = Math.floor(la * G), j = Math.floor(lo * G); if (i < I0 || i > I1 || j < J0 || j > J1) return null;
    const d = await cell(i, j); return d && d.a && d.a.layers ? d.a : null;
  }
  window.NEAR = { box, around, air, info };
})();
