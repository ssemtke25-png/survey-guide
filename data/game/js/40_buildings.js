// 내 땅 키우기 · 건물 · 주소 · 건물번호판 · 사람·일자리·만족도 (10~11)
// 순서대로 불러옴 (index.html → 00_data → 10 … 80). 앞 파일의 이름(변수·함수)을 그대로 씀

// ════════════════════════════════════════════════════════════════
//  10. 건물
// ════════════════════════════════════════════════════════════════
const built=[];
function dims(k,rot){const b=B[k];return rot%2?[b.d,b.w]:[b.w,b.d];}
function cellsOf(k,i0,j0,rot){const[w,d]=dims(k,rot),c=[];for(let a=0;a<w;a++)for(let e=0;e<d;e++)c.push([i0+a,j0+e]);return c;}
function anchorFor(k,x,z,rot){const[w,d]=dims(k,rot);return[Math.round(x/CS-w/2),Math.round(z/CS-d/2)];}
const FRONT=[[0,1],[-1,0],[0,-1],[1,0]];   // rot → 앞쪽 방향(칸)
function frontCells(k,i0,j0,rot){const[w,d]=dims(k,rot),[fi,fj]=FRONT[rot],c=[];
  if(fj===1)for(let a=0;a<w;a++)c.push([i0+a,j0+d]);if(fj===-1)for(let a=0;a<w;a++)c.push([i0+a,j0-1]);
  if(fi===1)for(let e=0;e<d;e++)c.push([i0+w,j0+e]);if(fi===-1)for(let e=0;e<d;e++)c.push([i0-1,j0+e]);return c;}
function ringCells(k,i0,j0,rot){const[w,d]=dims(k,rot),c=[];for(let a=0;a<w;a++){c.push([i0+a,j0-1],[i0+a,j0+d]);}for(let e=0;e<d;e++){c.push([i0-1,j0+e],[i0+w,j0+e]);}return c;}
const touchesRoad=(cs)=>cs.some(([i,j])=>{const r=roads.get(key(i,j));return r&&!r.tn;});   // 터널 칸은 길가가 아님
function check(k,i0,j0,rot,skip){const hs=[];let bad='';
  for(const[i,j]of cellsOf(k,i0,j0,rot)){const x=cx(i),z=cz(j);
    if(Math.abs(x)>HX-4||Math.abs(z)>HZ-4){bad='지도 끝이에요';break;}
    if(isWater(x,z)){bad='물 위에는 못 지어요';break;}
    {const rr=roads.get(key(i,j));if(rr&&!rr.tn){bad='길 위예요';break;}}   // 터널 위에는 지을 수 있음
    const o=occ.get(key(i,j));if(o&&o!==skip){bad='다른 건물이 있어요';break;}
    if(nearDocheong(x,z)){bad='도청 마당이에요';break;}
    for(const[a,e]of[[-.5,-.5],[.5,-.5],[-.5,.5],[.5,.5]])hs.push(groundAt(x+a*CS,z+e*CS));}
  const[w,d]=dims(k,rot),lo=hs.length?Math.min(...hs):0,hi=hs.length?Math.max(...hs):0;
  if(!bad&&(hi-lo)/(Math.max(w,d)*CS)>.32)bad='너무 비탈이에요';
  return{bad,lo,hi,x:(i0+w/2)*CS,z:(j0+d/2)*CS};}
function makeBuilt(k,i0,j0,rot){const r=check(k,i0,j0,rot),g=new THREE.Group(),m=getModel(k);m.rotation.y=-rot*Math.PI/2;g.add(m);mergeModel(m);
  if(r.hi-r.lo>.05){const[w,d]=dims(k,rot);const base=new THREE.Mesh(new THREE.BoxGeometry(w*CS,r.hi-r.lo+.4,d*CS),M('#b9ae96'));base.position.y=(r.hi-r.lo)/2-.2;base.receiveShadow=true;g.add(base);m.position.y=r.hi-r.lo;}
  g.position.set(r.x,r.lo,r.z);return{g,m};}
// "길이 없어요" 표시
const noRoadTex=(()=>{const cv=document.createElement('canvas');cv.width=256;cv.height=64;const c=cv.getContext('2d');c.fillStyle='#d6202b';c.fillRect(0,0,256,64);c.fillStyle='#fff';c.font='bold 34px sans-serif';c.textAlign='center';c.textBaseline='middle';c.fillText('길이 없어요',128,34);return new THREE.CanvasTexture(cv);})();
function addBuilt(k,i0,j0,rot,anim=true){const{g,m}=makeBuilt(k,i0,j0,rot);const o={k,i0,j0,rot,g,m,t:anim?0:1,uid:++uidN};g.traverse(x=>x.userData.bld=o);
  if(anim)g.scale.setScalar(.01);if(m.userData.bulb&&lastNight)m.userData.bulb.material.emissive.set('#ffe9a0');scene.add(g);built.push(o);for(const[i,j]of cellsOf(k,i0,j0,rot))occ.set(key(i,j),o);refreshAll();return o;}
function removeBuilt(o){const ix=built.indexOf(o);if(ix<0)return;built.splice(ix,1);for(const[i,j]of cellsOf(o.k,o.i0,o.j0,o.rot))if(occ.get(key(i,j))===o)occ.delete(key(i,j));refreshAll();}

// 주소 : 맞닿은 길 → 시작점에서 몇 칸(20m) → 왼쪽 홀수 · 오른쪽 짝수
function addressOf(o){const cand=frontCells(o.k,o.i0,o.j0,o.rot).concat(ringCells(o.k,o.i0,o.j0,o.rot));
  for(const[i,j]of cand){const r=roads.get(key(i,j));if(!r||r.tn)continue;const R=RR[r.id];if(!R)continue;
    const p=R.path[Math.min(r.idx,R.path.length-1)],q=R.path[Math.min(r.idx+1,R.path.length-1)],pp=R.path[Math.max(0,r.idx-1)];
    let dx=q[0]-p[0],dz=q[1]-p[1];if(!dx&&!dz){dx=p[0]-pp[0];dz=p[1]-pp[1];}
    const cx0=cx(p[0])+(R.w-1)*CS/2,cz0=cz(p[1])+(R.w-1)*CS/2,bx=o.g.position.x,bz=o.g.position.z;
    const left=(dx*(bz-cz0)-dz*(bx-cx0))<0;const no=2*r.idx+(left?1:2);
    return{name:R.name||'이름 없는 길',no,road:R};}
  return null;}

// ════════════════════════════════════════════════════════════════
//  11. 사람·일자리·만족도 (돈은 아직 없음)
// ════════════════════════════════════════════════════════════════
let POP=0,JOB=0,HAP=null;
const FRONT_INFO={},plateTexC={};
function frontInfo(k){if(FRONT_INFO[k])return FRONT_INFO[k];const m=getModel(k);m.updateMatrixWorld(true);let best=null;const bb=new THREE.Box3();
  m.traverse(o=>{if(!o.isMesh)return;bb.setFromObject(o);if(bb.max.y>1.6&&bb.min.y<1.0&&bb.max.x-bb.min.x>1.2&&(!best||bb.max.z>best.z))best={z:bb.max.z,x:bb.max.x};});
  return FRONT_INFO[k]=best?{z:best.z+.04,x:Math.max(.35,best.x-.5),wall:1}:{z:B[k].d*CS/2-.35,x:B[k].w*CS/2-.6,wall:0};}
function plateTex(name,no){const k=name+'|'+no;if(plateTexC[k])return plateTexC[k];const cv=document.createElement('canvas');cv.width=256;cv.height=128;const g=cv.getContext('2d');
  g.fillStyle='#1f4ea3';g.fillRect(0,0,256,128);g.strokeStyle='#fff';g.lineWidth=5;g.strokeRect(9,9,238,110);g.fillStyle='#fff';g.textAlign='center';g.textBaseline='middle';
  let fs=30;g.font=`bold ${fs}px sans-serif`;while(g.measureText(name).width>215&&fs>14){fs-=2;g.font=`bold ${fs}px sans-serif`;}g.fillText(name,128,38);
  g.font='bold 58px sans-serif';g.fillText(String(no),128,86);return plateTexC[k]=new THREE.CanvasTexture(cv);}
function setPlate(o){const b=B[o.k];let want='',ad=null;if(!b.deco&&o.road){ad=addressOf(o);if(ad&&ad.road.name)want=ad.road.name+'|'+ad.no;}
  if(o.plateKey===want)return;if(o.plate){o.plate.parent&&o.plate.parent.remove(o.plate);o.plate=null;}o.plateKey=want;if(!want)return;
  const f=frontInfo(o.k),g=new THREE.Group(),pm=new THREE.Mesh(new THREE.PlaneGeometry(.9,.45),new THREE.MeshStandardMaterial({map:plateTex(ad.road.name,ad.no),roughness:.5}));
  if(f.wall)pm.position.set(f.x,1.15,f.z);else{cyl(g,.04,.04,1.3,'#8a96a6',f.x,.65,f.z,5);pm.position.set(f.x,1.3,f.z+.05);}
  g.add(pm);o.m.add(g);o.plate=g;g.traverse(x=>x.userData.bld=o);}
function refreshAll(){if(LOADING)return;   // 불러오는 동안은 건물마다 다시 세지 않고 끝나고 한 번만
  POP=0;JOB=0;let hs=0,hw=0;const svc=built.filter(o=>B[o.k].svc&&touchesRoad(ringCells(o.k,o.i0,o.j0,o.rot)));
  for(const o of built){const b=B[o.k],ok=b.deco||touchesRoad(ringCells(o.k,o.i0,o.j0,o.rot));o.road=ok;
    if(!b.deco){if(!ok&&!o.flag){const s=new THREE.Sprite(new THREE.SpriteMaterial({map:noRoadTex,depthTest:false}));s.scale.set(4,1,1);s.renderOrder=9;o.flag=s;scene.add(s);}
      if(ok&&o.flag){scene.remove(o.flag);o.flag=null;}
      if(o.flag){const[w,d]=dims(o.k,o.rot);o.flag.position.set(o.g.position.x,o.g.position.y+(b.pop>40?20:b.pop>10?8:5),o.g.position.z);}}
    if(!ok)continue;JOB+=b.job||0;
    if(b.pop){POP+=b.pop;let h=50;const got=new Set();
      for(const s of svc){const kd=SVC_KIND[s.k];if(got.has(kd))continue;if(Math.hypot(s.g.position.x-o.g.position.x,s.g.position.z-o.g.position.z)<=B[s.k].svc*CS){got.add(kd);h+=({쉼터:8,돌봄:5,문화:5,복지:5,교통:4})[kd]||9;}}
      o.hap=Math.min(100,h);o.got=[...got];hs+=o.hap*b.pop;hw+=b.pop;}}
  for(const o of built)setPlate(o);
  updateLevel();
  HAP=hw?Math.round(hs/hw):null;
  document.getElementById('sPop').textContent=POP.toLocaleString();document.getElementById('sJob').textContent=JOB.toLocaleString();
  document.getElementById('sHap').textContent=HAP==null?'-':HAP+'점';
  townDirty=true;if(sel&&!sel.res)showInfo(sel);save();}

// 그리기 가볍게 : 한 건물 안의 같은 재질 조각을 하나로 합침 (색은 꼭짓점 색으로) · 창문(밤에 불)·전구·글씨판·그림 있는 모형은 그대로
const VCM=new THREE.MeshStandardMaterial({vertexColors:true,roughness:.85});
function mergeModel(m){m.updateMatrixWorld(true);const inv=new THREE.Matrix4().copy(m.matrixWorld).invert(),groups={vc:[],win:[]},drop=[];
  m.traverse(o=>{if(!o.isMesh||o.isSkinnedMesh||o===m.userData.bulb)return;const mt=o.material;if(Array.isArray(mt)||!mt.isMeshStandardMaterial||mt.map||mt.transparent)return;
    const win=mt===winM,geo=o.geometry.index?o.geometry.toNonIndexed():o.geometry.clone();geo.applyMatrix4(new THREE.Matrix4().multiplyMatrices(inv,o.matrixWorld));
    for(const a of Object.keys(geo.attributes))if(a!=='position'&&a!=='normal')geo.deleteAttribute(a);
    if(!win){const c=mt.color,n=geo.attributes.position.count,ca=new Float32Array(n*3);for(let q=0;q<n;q++){ca[q*3]=c.r;ca[q*3+1]=c.g;ca[q*3+2]=c.b;}geo.setAttribute('color',new THREE.BufferAttribute(ca,3));}
    groups[win?'win':'vc'].push(geo);drop.push(o);});
  if(drop.length<3)return;for(const o of drop)o.parent.remove(o);
  for(const gk of['vc','win']){const L=groups[gk];if(!L.length)continue;let n=0;for(const g of L)n+=g.attributes.position.count;
    const P=new Float32Array(n*3),N=new Float32Array(n*3),Cc=gk==='vc'?new Float32Array(n*3):null;let at=0;
    for(const g of L){P.set(g.attributes.position.array,at*3);N.set(g.attributes.normal.array,at*3);if(Cc)Cc.set(g.attributes.color.array,at*3);at+=g.attributes.position.count;g.dispose();}
    const out=new THREE.BufferGeometry();out.setAttribute('position',new THREE.BufferAttribute(P,3));out.setAttribute('normal',new THREE.BufferAttribute(N,3));if(Cc)out.setAttribute('color',new THREE.BufferAttribute(Cc,3));out.computeBoundingSphere();
    const mesh=new THREE.Mesh(out,gk==='win'?winM:VCM);mesh.castShadow=mesh.receiveShadow=true;m.add(mesh);}}
