// 실거래 자료 읽기 : 자료는 저장소 「apt」에 따로 있음 → https://ssemtke25-png.github.io/apt/ (사이트와 같은 주소라 행정망에서도 열림)
//   APTD.get('47170/12100.json') · APTD.index() → {updated, count, at} · APTD.day('47170') → 그 시군구를 마지막으로 확인한 날
//   새 저장소가 열리지 않을 때만 예전 자리(data/apt)를 봄
(function () {
  const NEW = '../apt/', OLD = 'data/apt/';
  const f = u => fetch(u, { cache: 'no-cache' }).then(r => r.ok ? r.json() : null).catch(() => null);
  let I = null;   // 새 저장소가 살아 있는지는 목록(index.json) 하나로 판단
  const home = () => I || (I = f(NEW + 'index.json').then(d => d ? { d, base: NEW } : f(OLD + 'index.json').then(o => { if (!o) setTimeout(() => I = null, 30000); return { d: o, base: o ? OLD : NEW } })));
  async function get(p) {
    const d = await f(NEW + p); if (d) return d;
    const h = await home(); return h.base === OLD ? f(OLD + p) : null;   // 새 저장소가 정상인데 없는 파일 = 그 동네에 거래가 없는 것
  }
  window.APTD = { get, index: () => home().then(h => h.d), day: sgg => home().then(h => h.d ? (h.d.at && h.d.at[sgg]) || h.d.updated || '' : '') };
})();
