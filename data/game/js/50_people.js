// 내 땅 키우기 · 주민 · 일정 · 걷기 · 바라는 것 (11-2)
// 순서대로 불러옴 (index.html → 00_data → 10 … 80). 앞 파일의 이름(변수·함수)을 그대로 씀

// ════════════════════════════════════════════════════════════════
//  11-2. 주민 : 집마다 늘 같은 식구 → 일터·학교 정하기 → 하루 일정대로 길 따라 오감
//   (집·길이 바뀌면 다시 짬 · 저장하지 않고 건물 자리로 매번 똑같이 만들어짐)
// ════════════════════════════════════════════════════════════════
const SUR='김이박최정강조윤장임한오서신권황안송류홍전고문손양배백허남노'.split('');
const GN1='민서지하준도윤예수현우연은채시유주원진아태성다소'.split(''),GN2='준연우서윤호아진민은현빈율원희수영린결훈혁'.split('');
function rng(seed){let s=(seed>>>0)||1;return()=>{s^=s<<13;s>>>=0;s^=s>>>17;s^=s<<5;s>>>=0;return s/4294967296;};}
function hashStr(t){let h=2166136261;for(let n=0;n<t.length;n++){h^=t.charCodeAt(n);h=Math.imul(h,16777619);}return h>>>0;}
const pickR=(R,a)=>a[Math.floor(R()*a.length)];
function rolesFor(k){const n=B[k].job,L=ROLES[k];if(!L)return Array(n).fill('직원');const rest=L.slice(1),tw=rest.reduce((a,x)=>a+x[1],0);
  const want=rest.map(x=>x[1]/tw*(n-1)),fl=want.map(Math.floor);let left=n-1-fl.reduce((a,b)=>a+b,0);
  const ord=want.map((c,i)=>[c-fl[i],i]).sort((a,b)=>b[0]-a[0]);for(let q=0;q<left;q++)fl[ord[q%ord.length][1]]++;
  const items=[];rest.forEach((x,i)=>{for(let q=0;q<fl[i];q++)items.push([(q+.5)/fl[i],x[0]]);});items.sort((a,b)=>a[0]-b[0]);   // 반만 차도 골고루
  return [L[0][0],...items.map(x=>x[1])];}
// 길 칸 번호 · 이웃 · 거리판(목적지에서 몇 칸) · 길 찾기
let RI=new Map(),RC=[],NB=[];const FIELD=new Map(),PATH=new Map(),POLY=new Map();
function indexRoads(){RI=new Map();RC=[];for(const k of roads.keys()){RI.set(k,RC.length);RC.push(k.split(',').map(Number));}
  NB=RC.map(([i,j])=>[[1,0],[-1,0],[0,1],[0,-1]].map(([a,b])=>RI.get(key(i+a,j+b))).filter(x=>x!==undefined));FIELD.clear();PATH.clear();POLY.clear();townDirty=true;}
function fieldFor(c){let f=FIELD.get(c);if(f)return f;f=new Int32Array(RC.length).fill(-1);const q=new Int32Array(RC.length);let h=0,t=0;f[c]=0;q[t++]=c;
  while(h<t){const a=q[h++];for(const b of NB[a])if(f[b]<0){f[b]=f[a]+1;q[t++]=b;}}FIELD.set(c,f);return f;}
function onRoad(x,z){return roads.has(key(...cellOf(x,z)));}
function clearLine(a,b){const l=Math.hypot(b[0]-a[0],b[1]-a[1]),n=Math.ceil(l/.5);for(let s=1;s<n;s++){const t=s/n;if(!onRoad(a[0]+(b[0]-a[0])*t,a[1]+(b[1]-a[1])*t))return false;}return true;}
function pathBetween(a,b){const k=a+'>'+b;let p=PATH.get(k);if(p!==undefined)return p;const f=fieldFor(b);if(f[a]<0){PATH.set(k,null);return null;}
  const cs=[a];let c=a;while(f[c]>0){for(const n of NB[c])if(f[n]===f[c]-1){c=n;break;}cs.push(c);}
  const pts=cs.map(n=>[cx(RC[n][0]),cz(RC[n][1])]),out=[pts[0]];let s=0;   // 곧게 펴기 (길 칸 위로만)
  while(s<pts.length-1){let e=s+1;while(e+1<pts.length&&clearLine(pts[s],pts[e+1]))e++;out.push(pts[e]);s=e;}
  PATH.set(k,out);return out;}
const surfY=(x,z)=>{const r=roads.get(key(...cellOf(x,z)));return r?(r.br?r.br:r.tn?r.tn:Math.max(groundAt(x,z),ground0(x,z)-.4)+.14):groundAt(x,z);};
const d2=(a,b)=>(a.g.position.x-b.g.position.x)**2+(a.g.position.z-b.g.position.z)**2;
function doorOf(o){o.door=null;if(!o.road||B[o.k].deco)return;
  for(const[i,j]of frontCells(o.k,o.i0,o.j0,o.rot).concat(ringCells(o.k,o.i0,o.j0,o.rot))){const n=RI.get(key(i,j));if(n===undefined||roads.get(key(i,j)).tn)continue;
    const x=cx(i),z=cz(j),dx=o.g.position.x-x,dz=o.g.position.z-z,l=Math.hypot(dx,dz)||1;o.door=n;o.doorPt=[x+dx/l*CS*.55,z+dz/l*CS*.55];return;}}
const reach=(h,o)=>h.door!=null&&o.door!=null&&fieldFor(o.door)[h.door]>=0;
function polyFor(a,b){const k=a.uid+'>'+b.uid;let p=POLY.get(k);if(p!==undefined)return p;let cs;
  if(B[b.k].pop&&!B[a.k].pop){const q=pathBetween(b.door,a.door);cs=q&&q.slice().reverse();}else cs=pathBetween(a.door,b.door);   // 집으로 = 거꾸로
  if(!cs){POLY.set(k,null);return null;}
  const pts=[a.doorPt,...cs,b.doorPt],cum=[0];for(let n=1;n<pts.length;n++)cum.push(cum[n-1]+Math.hypot(pts[n][0]-pts[n-1][0],pts[n][1]-pts[n-1][1]));
  p={pts,cum,len:cum[cum.length-1]};POLY.set(k,p);return p;}

let RES=[],RES_ID=new Map(),WORKS=[],townDirty=true,planOf=-1,uidN=0,watch=null;
const SHIRT=['#e65a5a','#f2a33a','#f2d03a','#5bbf6a','#3a9ad9','#7a6ad9','#e67ab0','#ffffff','#4a5568','#2fb3a8'],PANTS=['#2b3d66','#3b3b3b','#5a4632','#6b7a99','#1f1f1f'],HAIR=['#1f1a16','#3a2a20','#5a3a22'];
// 한 집 식구 : 단독·한옥은 한 가족, 빌라·아파트는 여러 가구
function makePeople(h){const b=B[h.k],R=rng(hashStr(h.k+'@'+h.i0+','+h.j0)),P=[];let left=b.pop,hh=0;
  while(left>0){const n=b.pop<=4?left:Math.min(left,[1,2,2,3,3,4,4,4][Math.floor(R()*8)]);left-=n;hh++;const sur=pickR(R,SUR),ages=[];
    if(n===1)ages.push(R()<.65?22+R()*14:65+R()*17);
    else if(n===2){const t=R();if(t<.45){const a=26+R()*14;ages.push(a,a-3+R()*6);}else if(t<.85){const a=62+R()*16;ages.push(a,a-3+R()*6);}else{const a=32+R()*10;ages.push(a,1+R()*Math.min(15,a-27));}}
    else{const a=30+R()*16;ages.push(a,a-3+R()*6);const kids=n-2-(n===4&&R()<.2?1:0);for(let q=0;q<kids;q++)ages.push(1+R()*Math.min(16,a-27));if(ages.length<n)ages.push(66+R()*14);}
    const smallKid=ages.some(a=>a<6);
    ages.forEach((a0,q)=>{const age=Math.round(a0),id=`${h.k}@${h.i0},${h.j0}#${P.length}`;
      const kind=age<6?'baby':age<13?'elem':age<16?'middle':age<18?'high':age>=65?'old':(q===1&&smallKid&&R()<.35)?'care':'work';
      P.push({id,name:(q===0||age<20?sur:pickR(R,SUR))+pickR(R,GN1)+pickR(R,GN2),age,kind,home:h,hh,R:R(),
        sp:kind==='old'?.75:age<16?.85:.95,c:[pickR(R,SHIRT),pickR(R,PANTS),age>=65?'#c9c9c9':pickR(R,HAIR)],sc:age<6?.25:age<13?.31:age<16?.37:.425});});}
  return P;}
function buildTown(){townDirty=false;POLY.clear();planOf=-1;
  for(const o of built)doorOf(o);
  const homes=built.filter(o=>B[o.k].pop&&o.door!=null),dest=built.filter(o=>!B[o.k].pop&&!B[o.k].deco&&o.door!=null);
  WORKS=dest.filter(o=>B[o.k].job);for(const o of built){o.staff=null;o.pupils=0;o.people=null;}
  for(const o of WORKS){o.roles=rolesFor(o.k);o.staff=[];}
  RES=[];RES_ID=new Map();
  for(const h of homes){const near=f=>dest.filter(o=>f(o)&&reach(h,o)).sort((a,b)=>d2(h,a)-d2(h,b));
    h.near={fun:near(o=>B[o.k].cat==='fun'),shop:near(o=>B[o.k].cat==='shop'),admin:near(o=>o.k==='admin'),daycare:near(o=>o.k==='daycare'||o.k==='kinder'),elem:near(o=>o.k==='elem'),middle:near(o=>o.k==='middle'),high:near(o=>o.k==='high')};
    h.people=makePeople(h);for(const r of h.people){RES.push(r);RES_ID.set(r.id,r);}}
  // 일자리 : 길로 갈 수 있는 가장 가까운 빈자리
  const order=RES.slice().sort((a,b)=>hashStr(a.id+'j')-hashStr(b.id+'j'));   // 순서 섞기 → 한 집 식구가 다 같은 가게로 몰리지 않게
  for(const r of order){
    if(r.kind==='work'){let best=null,bd=1e18;for(const w of WORKS){if(w.staff.length>=B[w.k].job)continue;const d=d2(r.home,w);if(d<bd&&reach(r.home,w)){bd=d;best=w;}}
      if(best){r.work=best;r.role=best.roles[best.staff.length];best.staff.push(r);}}
    if(r.kind==='baby'||r.kind==='elem'||r.kind==='middle'||r.kind==='high'){const s=r.home.near[r.kind==='baby'?'daycare':r.kind][0];if(s&&(r.kind!=='baby'||r.age>=1)){r.school=s;s.pupils++;}}}
  // 기분 : 집 만족도 ± 내 사정
  let vac=0,seek=0;for(const w of WORKS)vac+=B[w.k].job-w.staff.length;
  const vf=Math.min(1,320/Math.max(1,RES.length));
  for(const r of RES){let m=r.home.hap||50;const why=[],g=r.home.got||[];
    if(r.kind==='work'){if(r.work){m+=5;why.push('일이 있어 든든해요');const p=polyFor(r.home,r.work);if(p&&p.len>120){m-=6;why.push('일터가 좀 멀어요');}}else{seek++;m-=12;why.push('일자리를 찾고 있어요');}}
    if(r.kind==='elem'||r.kind==='middle'||r.kind==='high'){if(r.school)why.push('학교에 걸어서 다녀요');else{m-=8;why.push('다닐 학교가 없어요');}}
    if(r.kind==='baby'&&!r.school&&r.age>=1)why.push('가까운 어린이집이 있으면 좋겠어요');
    why.push(g.includes('쉼터')?'공원이 가까워 좋아요':'근처에 공원이 있으면 좋겠어요');
    if(g.includes('치안'))why.push('경찰서가 가까워 든든해요');if(g.includes('보건'))why.push('보건소가 가까워요');
    const W=[],add=t=>{if(!W.includes(t))W.push(t);};
    if(r.kind==='work'&&!r.work)add('💼 일자리');if((r.kind==='elem'||r.kind==='middle'||r.kind==='high')&&!r.school)add({elem:'🏫 초등학교',middle:'🎒 중학교',high:'🎓 고등학교'}[r.kind]);
    if(r.kind==='baby'&&!r.school&&r.age>=1)add('🧸 어린이집');if(r.kind==='old'&&!g.includes('보건'))add('🏥 보건소');
    if(r.work){const p=polyFor(r.home,r.work);if(p&&p.len>120)add('🚶 가까운 일터');}
    for(const[kd,t]of[['쉼터','🌳 공원'],['보건','🏥 보건소'],['치안','🚓 경찰서'],['소방','🚒 소방서'],['행정','🏛 행정복지센터'],['교통','🚏 버스정류장'],['문화','🎭 도서관·공연장'],['복지','🤝 사회복지관']])if(!g.includes(kd))add(t);
    const sh=r.home.near.shop[0];if(!sh||d2(r.home,sh)>(25*CS)**2)add('🏪 가까운 가게');
    r.wants=W;
    r.mood=Math.max(0,Math.min(100,Math.round(m+(r.R-.5)*8)));r.why=why.slice(0,3);r.vis=hashStr(r.id+'v')/4294967296<vf;}
  document.getElementById('sVac').textContent=WORKS.length||seek?`(빈자리 ${vac}${seek?` · 일 찾는 ${seek}명`:''})`:'';
  // 고른 것 다시 잇기
  if(sel&&sel.res){const nr=RES_ID.get(sel.res.id);if(nr)showInfo({res:nr});else closeInfo();}else if(sel)showInfo(sel);
  if(watch)watch=RES_ID.get(watch.id)||null;
  buildBuses();}
// 하루 일정 (그날 처음 한 번 짬) : 평일 출근·등교, 주말·쉬는 사람은 나들이·산책
function planDay(d){planOf=d;const dow=new Date(2027,0,1+d).getDay(),we=dow===0||dow===6;
  for(const r of RES){const R=rng(hashStr(r.id)^Math.imul(d+1,2654435761)),h=r.home,nr=h.near,T=[];let at=h,end=0;
    const one=a=>a&&a.length?a[Math.floor(R()*Math.min(3,a.length))]:null;
    const go=(t,to,why,stay=0)=>{if(!to||to===at)return;t=Math.max(t,end+stay);if(t>22.5*60)return;const p=polyFor(at,to);if(!p)return;
      const dur=Math.min(75,Math.max(3,p.len/r.sp));if(t+dur>1439)return;T.push({t,dur,p,to,why});end=t+dur;at=to;};
    const out=(t,why)=>{const to=R()<.6?one(nr.fun)||one(nr.shop):one(nr.shop)||one(nr.fun);go(t,to,why);go(0,h,'집으로',50+R()*70);};
    if(!we&&r.kind==='work'&&r.work){go(7*60+R()*100,r.work,'출근');
      if(R()<.35){go(17*60+R()*90,R()<.5?one(nr.shop):one(nr.fun),'들르기');go(0,h,'퇴근',40+R()*50);}else go(17*60+R()*150,h,'퇴근');}
    else if(!we&&(r.kind==='elem'||r.kind==='middle'||r.kind==='high')&&r.school){go(7*60+30+R()*40,r.school,'등교');const o2=({elem:13*60+40,middle:15*60+20,high:16*60+40})[r.kind]+R()*80;
      if(R()<.4&&nr.fun.length){go(o2,one(nr.fun),'놀러');go(0,h,'집으로',50+R()*60);}else go(o2,h,'하교');}
    else if(!we&&r.kind==='baby'&&r.school){go(8*60+30+R()*50,r.school,'어린이집 가기');go(16*60+R()*80,h,'집으로');}
    else if(r.age>=3){if(r.kind==='work'&&!r.work&&!we&&nr.admin.length&&R()<.4){go(9*60+30+R()*60,nr.admin[0],'일자리 알아보기');go(0,h,'집으로',40+R()*40);}
      if(R()<.7)out(10*60+R()*120,we?'나들이':'산책');if(R()<.5)out(15*60+R()*100,'산책');}
    if(r.age>=20&&R()<.12){go(20*60+R()*80,one(nr.shop),'잠깐 들르기');go(0,h,'집으로',15+R()*25);}
    r.trips=T;}}
function stateOf(r,m){let place=r.home;for(const T of r.trips||[]){if(m<T.t)break;if(m<T.t+T.dur)return{T,f:(m-T.t)/T.dur};place=T.to;}return{place};}
const placeName=(r,o)=>o===r.home?'집':B[o.k].n;
function jobText(r){const s=r.school;switch(r.kind){
  case 'work':return r.work?`${r.role} · ${B[r.work.k].n}`:'일자리 찾는 중';case 'care':return '집안일 · 아이 돌보기';case 'old':return '은퇴';
  case 'baby':return s?'어린이집 다님':r.age<1?'아기':'집에서 놀아요';case 'elem':return s?'초등학생':'초등학생 (다닐 학교 없음)';case 'middle':return s?'중학생':'중학생 (다닐 학교 없음)';case 'high':return s?'고등학생':'고등학생 (다닐 학교 없음)';}}
function nowText(r){const s=stateOf(r,gameMin%1440),h=(gameMin/60)%24;
  if(s.T)return `${placeName(r,s.T.to)} 쪽으로 가는 중 (${s.T.why})`;const p=s.place;
  if(p===r.home)return h<6||h>=22?'집에서 자는 중':'집에 있어요';if(p===r.work)return `${B[p.k].n}에서 일하는 중`;
  if(p===r.school)return r.kind==='baby'?'어린이집에서 노는 중':'학교에서 공부하는 중';
  const c=B[p.k].cat;return c==='fun'?`${B[p.k].n}에서 쉬는 중`:c==='shop'?`${B[p.k].n}에 들른 중`:`${B[p.k].n}에 가 있어요`;}
const moodFace=m=>m>=80?'😄':m>=65?'🙂':m>=50?'😐':'😟';
const addrText=o=>{const ad=addressOf(o);return ad?`${ad.name} ${ad.no}`:'주소 없음';};

// 걷는 주민 그림 (한 번에 그리기 · 화면엔 일부만)
const MAXW=240,wMat=()=>new THREE.MeshStandardMaterial({color:'#ffffff',roughness:.8});
const wLeg=new THREE.InstancedMesh(new THREE.BoxGeometry(.2,.55,.22).translate(0,-.275,0),wMat(),MAXW*2),
  wBody=new THREE.InstancedMesh(new THREE.CylinderGeometry(.27,.33,.7,8).translate(0,.35,0),wMat(),MAXW),
  wHead=new THREE.InstancedMesh(new THREE.SphereGeometry(.36,12,9),new THREE.MeshStandardMaterial({color:'#f6d2b4',roughness:.8}),MAXW),
  wHair=new THREE.InstancedMesh(new THREE.SphereGeometry(.385,12,6,0,Math.PI*2,0,Math.PI*.5),wMat(),MAXW);
for(const m of[wLeg,wBody,wHead,wHair]){for(let n=0;n<m.instanceMatrix.count;n++)m.setColorAt(n,new THREE.Color('#ffffff'));m.count=0;m.frustumCulled=false;m.castShadow=true;scene.add(m);}   // 색 칸을 먼저 만들어야 색이 입혀짐
const mark=new THREE.Mesh(new THREE.ConeGeometry(.35,.7,4),new THREE.MeshBasicMaterial({color:'#f2c400',depthTest:false}));mark.rotation.x=Math.PI;mark.scale.setScalar(.55);mark.renderOrder=10;mark.visible=false;scene.add(mark);
const drawn=[],_m=new THREE.Matrix4(),_r=new THREE.Matrix4(),_p=new THREE.Matrix4(),_q=new THREE.Quaternion(),_s=new THREE.Vector3(),_v=new THREE.Vector3(),_c=new THREE.Color(),UP=new THREE.Vector3(0,1,0);
function part(mesh,n,lx,ly,lz,rx){_p.makeRotationX(rx||0);_p.setPosition(lx,ly,lz);_m.multiplyMatrices(_r,_p);mesh.setMatrixAt(n,_m);}
let walkN=-1;
function drawWalkers(now){const day=Math.floor(gameMin/1440),md=gameMin%1440;
  if(townDirty)buildTown();if(planOf!==day)planDay(day);driveBuses();
  const sr=sel&&sel.res;let on=0,nd=0;drawn.length=0;mark.visible=false;
  for(const r of RES){const s=stateOf(r,md);if(!s.T)continue;on++;if(r!==sr&&(nd>=MAXW-1||!r.vis))continue;
    const p=s.T.p,dist=s.f*p.len;let n=1;while(n<p.cum.length-1&&p.cum[n]<dist)n++;
    const a=p.pts[n-1],b=p.pts[n],sl=(p.cum[n]-p.cum[n-1])||1,u=(dist-p.cum[n-1])/sl,dx=(b[0]-a[0])/sl,dz=(b[1]-a[1])/sl;
    const off=.5*Math.min(1,dist/1.5,(p.len-dist)/1.5),x=a[0]+(b[0]-a[0])*u-dz*off,z=a[1]+(b[1]-a[1])*u+dx*off,y=surfY(x,z),sw=Math.sin(dist*5)*.6;
    _q.setFromAxisAngle(UP,Math.atan2(dx,dz));_r.compose(_v.set(x,y+Math.abs(Math.cos(dist*5))*.04,z),_q,_s.setScalar(r.sc));
    part(wLeg,nd*2,-.12,.55,0,sw);part(wLeg,nd*2+1,.12,.55,0,-sw);part(wBody,nd,0,.55,0);part(wHead,nd,0,1.58,0);part(wHair,nd,0,1.62,-.03,-.25);
    wLeg.setColorAt(nd*2,_c.set(r.c[1]));wLeg.setColorAt(nd*2+1,_c);wBody.setColorAt(nd,_c.set(r.c[0]));wHair.setColorAt(nd,_c.set(r.c[2]));wHead.setColorAt(nd,_c.set('#ffffff'));
    drawn.push({r,x,y,z});if(r===sr){mark.position.set(x,y+2.2*r.sc+.45+Math.sin(now/250)*.1,z);mark.visible=true;}nd++;}
  wLeg.count=nd*2;wBody.count=wHead.count=wHair.count=nd;
  for(const m of[wLeg,wBody,wHead,wHair]){m.instanceMatrix.needsUpdate=true;if(m.instanceColor)m.instanceColor.needsUpdate=true;}
  if(on!==walkN){walkN=on;document.getElementById('sWalk').textContent=on.toLocaleString();}}
function pickWalker(px2,py){let best=null,bd=26;for(const w of drawn){v3.set(w.x,w.y+1.2*w.r.sc,w.z).project(camera);if(v3.z>1)continue;
  const d=Math.hypot((v3.x+1)/2*innerWidth-px2,(1-v3.y)/2*innerHeight-py);if(d<bd){bd=d;best=w.r;}}return best;}
function lookAtPos(x,y,z){follow=false;bFollow.classList.remove('on');const off=camera.position.clone().sub(controls.target);if(off.length()>60)off.setLength(60);
  controls.target.set(x,y+2,z);camera.position.copy(controls.target).add(off);}

// ── 버스 : 차고지 → 길로 갈 수 있는 정류장을 가까운 차례로 돌고 → 차고지 (밤 11시 ~ 아침 6시는 쉼) ──
const busGroup=new THREE.Group();scene.add(busGroup);let BUSES=[];const BUS_SP=1.6,BUS_STOP=3;   // 1분에 1.6 단위 · 정류장마다 3분 섬
function buildBuses(){for(const b of BUSES)busGroup.remove(b.m);BUSES=[];const stops=built.filter(o=>o.k==='busstop'&&o.door!=null);
  for(const d of built.filter(o=>o.k==='busdepot'&&o.door!=null)){const left=stops.filter(s=>reach(d,s));if(!left.length)continue;
    const route=[d];let cur=d;while(left.length){left.sort((a,b)=>d2(cur,a)-d2(cur,b));cur=left.shift();route.push(cur);}route.push(d);
    const segs=[];let T=0;for(let n=0;n+1<route.length;n++){const p=polyFor(route[n],route[n+1]);if(!p)continue;segs.push({p,t0:T,dur:Math.max(1,p.len/BUS_SP),to:route[n+1]});T+=Math.max(1,p.len/BUS_SP)+BUS_STOP;}
    if(!segs.length)continue;const nb=Math.min(4,Math.max(1,Math.round(T/45)));
    for(let k=0;k<nb;k++){const m=makeBus(k%2?'#2f6fd0':'#2f9a6a');m.scale.setScalar(.8);m.traverse(x=>x.userData.bus=1);busGroup.add(m);BUSES.push({m,segs,T,off:k*T/nb});}}
  const e=document.getElementById('sBus');if(e)e.textContent=BUSES.length?`🚌 버스 ${BUSES.length}대`:'';}
function driveBuses(){const h=(gameMin/60)%24,run=h>=6&&h<23;
  for(const b of BUSES){b.m.visible=run;if(!run)continue;const t=((gameMin+b.off)%b.T+b.T)%b.T;let sg=b.segs[b.segs.length-1];for(const s of b.segs)if(t<s.t0+s.dur+BUS_STOP){sg=s;break;}
    const p=sg.p,dist=Math.max(0,Math.min(1,(t-sg.t0)/sg.dur))*p.len;let n=1;while(n<p.cum.length-1&&p.cum[n]<dist)n++;
    const a=p.pts[n-1],q=p.pts[n],sl=(p.cum[n]-p.cum[n-1])||1,u=Math.min(1,(dist-p.cum[n-1])/sl),dx=(q[0]-a[0])/sl,dz=(q[1]-a[1])/sl,off=.75*Math.min(1,dist/2,(p.len-dist)/2);
    const x=a[0]+(q[0]-a[0])*u-dz*off,z=a[1]+(q[1]-a[1])*u+dx*off;b.m.position.set(x,surfY(x,z),z);if(dx||dz)b.m.rotation.y=Math.atan2(dx,dz);}}
