// 내 땅 키우기 · 시간 · 낮밤 · 달 · 저장 · 시작 · 그리기 반복 (19~21)
// 순서대로 불러옴 (index.html → 00_data → 10 … 80). 앞 파일의 이름(변수·함수)을 그대로 씀

// ── 19. 시간 · 낮밤 ──
let gameMin=8*60,speed=1;const DAY_MS=240000;   // 보통 빠르기 : 하루 4분
document.querySelectorAll('#speed button').forEach(b=>b.onclick=()=>{speed=+b.dataset.s;document.querySelectorAll('#speed button').forEach(x=>x.classList.toggle('on',x===b));});
const clockEl=document.getElementById('clock');let lastNight=null;
function dayLight(){const h=(gameMin/60)%24;const t=h<5||h>=20?0:h<7?(h-5)/2:h<18?1:(20-h)/2;   // 0 밤 · 1 낮
  // 밤에도 달빛으로 어슴푸레 보이게 (아주 깜깜하지 않게)
  hemi.intensity=.3+.2*t;hemi.color.setRGB(.72+.28*t,.78+.22*t,1);amb.intensity=.1+.02*t;sun.intensity=.7*t;scene.background.copy(SKY_NIGHT).lerp(SKY_D,t);scene.fog.color.copy(scene.background);
  // 달 : 저녁 6시 동쪽에서 떠서 아침 6시 서쪽으로 짐
  const ma=((h-18+24)%24)/12*Math.PI,up=Math.sin(ma);moon.visible=up>-.05&&t<.9;moonL.intensity=Math.max(0,up)*.45*(1-t);
  if(moon.visible){moon.position.set(controls.target.x+Math.cos(ma)*1500,controls.target.y+Math.max(.05,up)*900+40,controls.target.z-700);}
  moonL.position.set(controls.target.x+Math.cos(ma)*300,controls.target.y+300,controls.target.z-150);moonL.target.position.copy(controls.target);
  const night=t<.35;if(night!==lastNight){lastNight=night;winM.emissive.set(night?'#d9b45a':'#000000');winM.emissiveIntensity=night?.7:0;
    lampBulbM.emissive.set(night?'#ffe9a0':'#000000');lGlow.visible=night;
    for(const o of built){const bl=o.m&&o.m.userData.bulb;if(bl)bl.material.emissive.set(night?'#ffe9a0':'#000000');}}
  const d=Math.floor(gameMin/1440),date=new Date(2027,0,1+d),hh=Math.floor(h),mm=Math.floor(gameMin%60/10)*10;
  clockEl.textContent=`📅 ${date.getFullYear()}.${date.getMonth()+1}.${date.getDate()} ${hh<12?'오전':'오후'} ${(hh%12)||12}:${String(mm).padStart(2,'0')}`;}

// ── 20. 저장 ──
function save(){if(DEMO)return;try{localStorage.setItem('grow_v3',JSON.stringify({v:GAME_V,b:built.map(o=>[o.k,o.i0,o.j0,o.rot]),
  r:[...roads].map(([k,r])=>[k,r.id,r.idx,r.dir,r.cw?1:0,r.br?+r.br.toFixed(2):0,r.tn?+r.tn.toFixed(2):0,r.cv?1:0]),R:Object.values(RR).map(R=>({id:R.id,name:R.name,type:R.type,w:R.w,path:R.path,dirs:R.dirs,parent:R.parent,curves:CV(R)})),t:Math.round(gameMin),lv:TOWN_LV}));}catch(e){}}
function load(){LOADING=true;try{const s=DEMO?window.DEMO_DATA:JSON.parse(localStorage.getItem('grow_v3')||'null');if(!s)return;TOWN_LV=s.lv||0;
  // s.v : 저장한 판 번호 (0.3.1 부터). 저장 방식이 바뀌는 판에서는 여기서 예전 판 자료를 새 방식으로 옮김. 0.3.1 이전 저장은 v 없음 → 지금 방식 그대로 읽힘
  for(const R of s.R){if(R.curve){R.curves=[R.curve];delete R.curve;}if(R.curves&&!R.curves.length)delete R.curves;RR[R.id]=R;nextRoad=Math.max(nextRoad,R.id+1);}
  for(const[k,id,idx,dir,cw,br,tn,cv]of s.r){const r={id,idx,dir,cw:!!cw};if(br)r.br=br;if(tn)r.tn=tn;if(cv)r.cv=1;roads.set(k,r);}
  rebuildRoads();for(const[k,i0,j0,rot]of s.b)if(B[k]&&!check(k,i0,j0,rot).bad)addBuilt(k,i0,j0,rot,false);if(s.t)gameMin=s.t;}catch(e){console.warn(e);}finally{LOADING=false;}}

// ── 21. 시작 ──
function resize(){renderer.setSize(innerWidth,innerHeight,false);camera.aspect=innerWidth/innerHeight;camera.updateProjectionMatrix();}
addEventListener('resize',resize);resize();
load();refreshAll();
msg.style.display='none';
const savedHero=(()=>{try{return localStorage.getItem('grow_hero');}catch(e){return null}})();
if(savedHero&&CH[savedHero])choose(savedHero);else if(DEMO)choose('juso');else document.getElementById('pick').style.display='flex';
document.getElementById('toast').style.display='none';
{const h=hero?hero.position:new THREE.Vector3(dX+12,groundAt(dX+12,dZ+64),dZ+64);controls.target.set(h.x,h.y+3,h.z);camera.position.set(h.x+4,h.y+18,h.z+30);}
// 본보기 마을 : 저장해 둔 자리에서 마을 전체가 보이게 · 「본보기 마을」 표시 · 둘러보기 단추
let tour=false;const bTour=document.getElementById('bTour');
bTour.onclick=()=>{tour=!tour;bTour.classList.toggle('on',tour);if(tour){follow=false;bFollow.classList.remove('on');watch=null;closeInfo();}};
canvas.addEventListener('pointerdown',()=>{if(tour){tour=false;bTour.classList.remove('on');}});
if(DEMO){const s=window.DEMO_DATA;bTour.style.display='';document.body.classList.add('demo');follow=false;bFollow.classList.remove('on');
  if(s.cam){controls.target.set(...s.cam.t);camera.position.set(...s.cam.p);}if(s.hero&&hero)hero.position.set(s.hero[0],groundAt(s.hero[0],s.hero[1]),s.hero[1]);
  document.querySelector('#top h1').textContent='도청신도시 꾸미기 · 본보기 마을';toast('본보기 마을이에요 · 둘러보기를 누르면 카메라가 마을을 돌아요 (바꾼 것은 저장 안 됨)');}
const labD=document.getElementById('labD'),v3=new THREE.Vector3();let last=performance.now(),walkT=0,saveT=0,infoT=0;
(function loop(now){requestAnimationFrame(loop);const dt=Math.min(.05,(now-last)/1000);last=now;
  gameMin+=dt*1000/DAY_MS*1440*speed;dayLight();
  if(tour){const a=dt*.12,ox=camera.position.x-controls.target.x,oz=camera.position.z-controls.target.z;camera.position.x=controls.target.x+ox*Math.cos(a)-oz*Math.sin(a);camera.position.z=controls.target.z+ox*Math.sin(a)+oz*Math.cos(a);}   // 둘러보기 : 천천히 한 바퀴saveT+=dt;if(saveT>10){saveT=0;save();}
  if(hero){let f=0,s=0;
    if(keys.KeyW||keys.ArrowUp)f+=1;if(keys.KeyS||keys.ArrowDown)f-=1;if(keys.KeyA||keys.ArrowLeft)s-=1;if(keys.KeyD||keys.ArrowRight)s+=1;f-=jy;s+=jx;
    const mv=Math.min(1,Math.hypot(f,s));
    if(mv>.05){watch=null;if(!follow){follow=true;bFollow.classList.add('on');}
      const cd=new THREE.Vector3();camera.getWorldDirection(cd);cd.y=0;cd.normalize();const rt=new THREE.Vector3(-cd.z,0,cd.x);
      const dir=cd.multiplyScalar(f).add(rt.multiplyScalar(s)).normalize(),sp=((keys.ShiftLeft||keys.ShiftRight)?24:13)*mv*dt;
      const nx=Math.max(-HX+2,Math.min(HX-2,hero.position.x+dir.x*sp)),nz=Math.max(-HZ+2,Math.min(HZ-2,hero.position.z+dir.z*sp));
      const rc=roads.get(key(...cellOf(nx,nz)));
      if(!isWater(nx,nz)||(rc&&rc.br)){hero.position.x=nx;hero.position.z=nz;}else if(!hero.userData.wt||now-hero.userData.wt>2500){toast('물이라 못 건너요 · 길을 깔면 다리가 놓여요');hero.userData.wt=now;}
      const ta=Math.atan2(dir.x,dir.z);let da=ta-hero.rotation.y;da=Math.atan2(Math.sin(da),Math.cos(da));hero.rotation.y+=da*Math.min(1,dt*12);walkT+=dt*11*mv;
    }else walkT*=.85;
    const U=hero.userData;if(U.mixer)U.mixer.update(dt);
    else if(U.legs){const sw=Math.sin(walkT)*.7;U.legs[0].rotation.x=sw;U.legs[1].rotation.x=-sw;U.arms[0].rotation.x=-sw*.8;U.arms[1].rotation.x=(U.arms[1].userData.hold||0)+sw*.5;U.head.rotation.z=Math.sin(now/600)*.04;}
    let jy2=0;if(U.jump){U.jump+=dt*3;const t=U.jump-1;jy2=Math.sin(Math.min(1,t)*Math.PI)*2;if(t>1)U.jump=0;}
    const[hi,hj]=cellOf(hero.position.x,hero.position.z),hr=roads.get(key(hi,hj));
    const base=hr&&!hr.tn?(hr.br?hr.br:Math.max(groundAt(hero.position.x,hero.position.z),ground0(hero.position.x,hero.position.z)-.4)+.14):groundAt(hero.position.x,hero.position.z);
    const ny=base+Math.abs(Math.sin(walkT))*.2+jy2;
    if(follow){const dxp=hero.position.x-controls.target.x,dzp=hero.position.z-controls.target.z,dyp=ny+3-controls.target.y;controls.target.x+=dxp;controls.target.y+=dyp;controls.target.z+=dzp;camera.position.x+=dxp;camera.position.y+=dyp;camera.position.z+=dzp;}
    hero.position.y=ny;}
  sun.position.set(controls.target.x-90,controls.target.y+220,controls.target.z+150);sun.target.position.copy(controls.target);
  const cg=groundAt(camera.position.x,camera.position.z)+1.5;if(camera.position.y<cg)camera.position.y=cg;
  if(ghost)ghost.g.position.y=ghost.y0+1.1+Math.sin(now/300)*.3;
  for(const b of built)if(b.t<1){b.t=Math.min(1,b.t+dt*2.5);const e=1-Math.pow(1-b.t,3);b.g.scale.setScalar(e*(b.t<1?1+.08*Math.sin(b.t*Math.PI):1));}
  for(let n=dying.length-1;n>=0;n--){const o=dying[n];o.dead+=dt*1.6;const t=Math.min(1,o.dead);o.g.scale.y=Math.max(.02,1-t);o.g.rotation.z=Math.sin(t*20)*.05*(1-t);o.g.position.y-=dt*.6;if(t>=1){scene.remove(o.g);dying.splice(n,1);}}
  drawWalkers(now);
  if(watch){const w=drawn.find(d=>d.r===watch);
    if(w){const dx=w.x-controls.target.x,dy=w.y+2-controls.target.y,dz=w.z-controls.target.z;controls.target.x+=dx;controls.target.y+=dy;controls.target.z+=dz;camera.position.x+=dx;camera.position.y+=dy;camera.position.z+=dz;}
    else{toast(`${watch.name} : ${nowText(watch)}`);watch=null;}}
  infoT+=dt;if(sel&&sel.res&&infoT>.5){infoT=0;const r=sel.res,onS=!!stateOf(r,gameMin%1440).T,e=document.getElementById('rNow');   // 지금 한 줄만 바꿈 (단추 누르는 중 안 깨지게)
    if(!e||onS!==!!document.getElementById('rW'))showInfo(sel);else e.textContent=nowText(r);}
  for(let n=dust.length-1;n>=0;n--){const p=dust[n];p.userData.t+=dt;p.position.addScaledVector(p.userData.v,dt);p.scale.multiplyScalar(1+dt*.8);p.material.opacity=Math.max(0,.8-p.userData.t*.6);if(p.userData.t>1.4){scene.remove(p);dust.splice(n,1);}}
  controls.update();renderer.render(scene,camera);
  v3.copy(dc.position);v3.y+=10;v3.project(camera);labD.style.left=((v3.x+1)/2*innerWidth)+'px';labD.style.top=((1-v3.y)/2*innerHeight)+'px';labD.style.display=(v3.z<1&&Math.abs(v3.x)<1.1&&Math.abs(v3.y)<1.1)?'block':'none';
})(last);
document.getElementById('ver').textContent=`${GAME_V}판`;
window.__ready=true;
window.__g={startPlace,startRoad,moveGhost,dropGhost,rotGhost,strokeCells,addStroke,rebuildRoads,roads,RR,built,showInfo,addressOf,refreshAll,cellOf,groundHit,camera,controls,get hero(){return hero},
  setTime:m=>{gameMin=m;},key,stopAll,scene,get RES(){return RES},drawn,addBuilt,check,B,tunnelProfile,groundAt,pickWalker,stateOf,buildTown,get sel(){return sel},lookAtPos};
