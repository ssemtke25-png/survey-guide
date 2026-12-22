// 홈 화면 앱용 : 우리 파일을 잠깐 저장 · 브이월드 위성·바탕 지도 조각은 따로 저장 (지적선·땅 정보는 항상 새로 받음)
const V='sg-v283',FILES=['./','index.html','config.js','contacts.js','vw.js','aptdata.js','lx.js','manifest.webmanifest','icon-192.png','apt.html','tour.html','life.html','guide.html','gp.html','weather.js','cctv.js','snow.js','wx.html','wx_report.html','mascot.js','near.js','market.js','school.js','dokdo.js','reb.js','sig.js','rv.js','transit.js'];
self.addEventListener('install',e=>{e.waitUntil(caches.open(V).then(c=>c.addAll(FILES)).catch(()=>{}));self.skipWaiting()});
self.addEventListener('activate',e=>{e.waitUntil(caches.keys().then(ks=>Promise.all(ks.filter(k=>k!==V&&k!=='sg-data'&&k!=='sg-tile').map(k=>caches.delete(k)))));self.clients.claim()});
// 새 버전이 먼저 : 인터넷이 되면 항상 새 파일, 안 되면 저장해 둔 파일
// 브이월드 위성·바탕·이름 지도 조각 : 한 번 받은 조각은 저장해 두고 바로 꺼냄 (같은 곳을 다시 볼 때 빨라짐)
//   브이월드가 다른 사이트에서 읽기를 허락할 때(CORS)만 저장 : 허락 안 하면 처음 한 번 확인한 뒤로는 그냥 받기만 함
//   3,000조각이 넘으면 오래된 것부터 지움 · 지적선·용도지역(WMS)은 바뀔 수 있어 저장 안 함
let TCORS=null,TPUT=0;
function tile(e){return caches.open('sg-tile').then(c=>c.match(e.request.url).then(hit=>{if(hit)return hit;
  if(TCORS===false)return fetch(e.request);
  return fetch(e.request.url,{mode:'cors',credentials:'omit',referrerPolicy:'no-referrer'}).then(r=>{TCORS=true;
    if(r.ok){c.put(e.request.url,r.clone());if(++TPUT%200===0)c.keys().then(ks=>{if(ks.length>3000)ks.slice(0,ks.length-3000).forEach(k=>c.delete(k))})}return r})
    .catch(()=>fetch(e.request).then(r=>{TCORS=false;return r}))}))}   // 그림은 오는데 저장 허락만 없는 경우에만 '저장 안 함'으로 (브이월드가 잠깐 멈췄다고 저장을 끄지 않게)
self.addEventListener('fetch',e=>{const u=new URL(e.request.url);
  if(e.request.method==='GET'&&u.hostname==='api.vworld.kr'&&/\/req\/wmts\/1\.0\.0\/[^/]+\/(Satellite|Base|Hybrid)\//.test(u.pathname)){e.respondWith(tile(e));return}
  if(e.request.method!=='GET'||u.origin!==location.origin)return;
  // 잘 안 바뀌는 자료(관광지·생활 시설 칸·공역·시장·시군 경계) : 저장해 둔 게 있으면 바로 보여 주고, 뒤에서 새것으로 바꿔 둠
  // 실거래(저장소 apt)·땅값 변동률(data/reb)·자료 점검은 여기서 빼서 항상 최신으로 받음
  // 축제(fest)는 매일 바뀌어서 빼고 항상 새로 받음
  if(/\/data\/wx\/|^\/wx\//.test(u.pathname))return;   // 실시간 눈·비는 늘 새로 받고 저장하지 않음
  if(/\/data\/brief\//.test(u.pathname))return;   // 이달의 경북 부동산(잠근 파일)은 저장하지 않음
  if(!/\/data\/tour\/fest/.test(u.pathname)&&/\/data\/(tour|life|ent|near)\/|\/data\/(airspace|market|tour_courses|sgg)\./.test(u.pathname)){e.respondWith(caches.open('sg-data').then(x=>x.match(e.request).then(hit=>{const net=fetch(e.request,{cache:'no-cache'}).then(r=>{if(r.ok)x.put(e.request,r.clone());return r}).catch(()=>hit);return hit||net})));return}
  e.respondWith(fetch(e.request,{cache:'no-cache'}).then(r=>{const c=r.clone();caches.open(V).then(x=>x.put(e.request,c));return r}).catch(()=>caches.match(e.request)))});
