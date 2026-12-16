// 내 땅 키우기 · 길 · 다리 · 터널 · 가로등 · 도로명판 (9)
// 순서대로 불러옴 (index.html → 00_data → 10 … 80). 앞 파일의 이름(변수·함수)을 그대로 씀

// ════════════════════════════════════════════════════════════════
//  9. 길 : 칸마다 {id(길 번호), idx(시작점에서 몇 번째 칸), dir('h'|'v'), cw(횡단보도)}
// ════════════════════════════════════════════════════════════════
const roads=new Map();             // 칸 → 길 칸
const RR={};let nextRoad=1;        // 길 번호 → {id,name,type,w,path:[[i,j]...],parent}
const occ=new Map();               // 칸 → 건물
const roadGroup=new THREE.Group();scene.add(roadGroup);
const ROADCOL={alley:[.62,.62,.6],street:[.36,.38,.41],blvd:[.31,.33,.36],bridge:[.55,.56,.58]};
function roadY(i,j,x,z){const r=roads.get(key(i,j));if(r&&r.br)return r.br;if(r&&r.tn)return groundAt(x,z)+.14;return Math.max(groundAt(x,z),ground0(x,z)-.4)+.14;}
function cellBridge(i,j){return isWater(cx(i),cz(j))||isWater(cx(i)-.8,cz(j))||isWater(cx(i)+.8,cz(j))||isWater(cx(i),cz(j)-.8)||isWater(cx(i),cz(j)+.8);}
function rebuildRoads(){
  while(roadGroup.children.length){const m=roadGroup.children.pop();m.geometry&&m.geometry.dispose();}
  indexRoads();
  if(!roads.size){for(const m of[lPole,lArm,lBulb,lGlow])m.count=0;refreshAll();return;}
  const P=[],C=[],I=[];let n=0;
  for(const[k,r]of roads){if(r.tn)continue;const[i,j]=k.split(',').map(Number);if(r.cv&&!isJoin(i,j,r))continue;const t=RR[r.id]?RR[r.id].type:'street',c=r.br?ROADCOL.bridge:ROADCOL[t];   // 곡선 칸(cv)은 띠로 그림 · 다른 길과 만나는 칸만 네모로 채움
    const xs=[i*CS,(i+1)*CS],zs=[j*CS,(j+1)*CS];
    for(const[a,b]of[[0,0],[1,0],[1,1],[0,1]]){const x=xs[a],z=zs[b];P.push(x,r.br?r.br:Math.max(groundAt(x,z),ground0(x,z)-.4)+.14,z);C.push(...c);}
    I.push(n,n+2,n+1,n,n+3,n+2);n+=4;}
  const g=new THREE.BufferGeometry();g.setAttribute('position',new THREE.Float32BufferAttribute(P,3));g.setAttribute('color',new THREE.Float32BufferAttribute(C,3));g.setIndex(I);g.computeVertexNormals();
  const m=new THREE.Mesh(g,new THREE.MeshStandardMaterial({vertexColors:true,roughness:.95,polygonOffset:true,polygonOffsetFactor:-2,polygonOffsetUnits:-2}));m.receiveShadow=true;roadGroup.add(m);
  // 횡단보도 · 대로 화단 · 다리 기둥·난간 · 도로명판
  const deco=new THREE.Group();roadGroup.add(deco);
  for(const[k,r]of roads){if(r.tn)continue;const[i,j]=k.split(',').map(Number),x=cx(i),z=cz(j),y=roadY(i,j,x,z)+.02;
    if(r.cw){for(let s=-2;s<=2;s++){const st=new THREE.Mesh(new THREE.BoxGeometry(r.dir==='h'?1.6:.22,.03,r.dir==='h'?.22:1.6),M('#ffffff'));st.position.set(x+(r.dir==='h'?0:s*.38),y,z+(r.dir==='h'?s*.38:0));deco.add(st);}}
    if(r.br){const gy=Math.min(groundAt(x,z),ground0(x,z)-.6);if((i+j)%2===0){const p=new THREE.Mesh(new THREE.BoxGeometry(.5,r.br-gy,.5),M('#9aa0a8'));p.position.set(x,(r.br+gy)/2,z);p.castShadow=true;deco.add(p);}
      if(!r.cv)for(const[di,dj]of[[1,0],[-1,0],[0,1],[0,-1]])if(!roads.has(key(i+di,j+dj))){const rl=new THREE.Mesh(new THREE.BoxGeometry(dj?CS:.12,.5,di?CS:.12),M('#e8e8e8'));rl.position.set(x+di*.95,r.br+.25,z+dj*.95);deco.add(rl);}}}
  // 곡선길 · 회전교차로 : 칸 대신 매끈한 띠로 그림 (허문 칸·터널 칸은 비움)
  for(const[R,cvv]of CVL()){const pts=curvePts(cvv),hw=R.w*CS/2,ok=s=>{const c=roads.get(key(...cellOf(pts[s][0],pts[s][1])));return!!c&&!c.tn;};
    ribbon(pts,hw,ROADCOL[R.type]||ROADCOL.street,.02,ok,true);
    if(R.type==='blvd'){ribbon(pts,.35,[.44,.64,.35],.3,ok,false);for(let s=6;s<pts.length;s+=12)if(ok(s)){const t=new THREE.Group();treeAt(t,0,0,.8,'#3f8f3f');t.position.set(pts[s][0],roadY(...cellOf(pts[s][0],pts[s][1]),pts[s][0],pts[s][1])+.3,pts[s][1]);deco.add(t);}}
    if(cvv.ring){const[x,z,r]=cvv.ring,isl=new THREE.Mesh(new THREE.CylinderGeometry(r-hw-.15,r-hw,.35,32),M('#6fa35a'));isl.position.set(x,groundAt(x,z)+.18,z);isl.receiveShadow=true;deco.add(isl);
      const t=new THREE.Group();treeAt(t,0,0,1.3,'#3f8f3f');t.position.set(x,groundAt(x,z)+.35,z);deco.add(t);}}
  for(const id in RR){const R=RR[id];if(R.type!=='blvd'||!R.path)continue;
    R.path.forEach(([i,j],n)=>{const r0=roads.get(key(i,j));if(!r0||r0.tn||r0.cv)return;const h=R.dirs[n]==='h';const x=h?cx(i):(i+2)*CS,z=h?(j+2)*CS:cz(j);if(!roads.has(key(...cellOf(x+.01,z+.01))))return;
      const y=Math.max(roadY(i,j,x,z),groundAt(x,z)+.14);const md=new THREE.Mesh(new THREE.BoxGeometry(h?CS:.7,.3,h?.7:CS),M('#6fa35a'));md.position.set(x,y+.15,z);deco.add(md);
      if(n%3===0){const t=new THREE.Group();treeAt(t,0,0,.8,'#3f8f3f');t.position.set(x,y+.3,z);deco.add(t);}});}
  // 도로명판 : 길 시작·끝 칸 안 가장자리에 세움 (건물과 안 겹침) · 시작 「1→」 · 끝 「←끝번호」
  for(const id in RR){const R=RR[id],RG=CV(R).find(c=>c.ring);if(!R.name||!RG)continue;const pts=curvePts(RG),hw=R.w*CS/2,L=R.path.length-1;   // 곡선길 명판 : 시작·끝 가장자리
    for(const end of[0]){const s=end?pts.length-1:0,p=pts[s],q=pts[end?s-1:1];let tx=(q[0]-p[0])*(end?-1:1),tz=(q[1]-p[1])*(end?-1:1);const tl=Math.hypot(tx,tz)||1;tx/=tl;tz/=tl;
      const c=roads.get(key(...cellOf(p[0],p[1])));if(!c||c.tn)continue;const nx=-tz,nz=tx,x=p[0]+nx*(hw-.3),z=p[1]+nz*(hw-.3),sw=Math.min(2.4,2*hw-.4),g2=new THREE.Group();
      cyl(g2,.07,.07,3.3,'#8a96a6',0,1.65,0,6);const sg=new THREE.Mesh(new THREE.PlaneGeometry(sw,sw/4),new THREE.MeshBasicMaterial({map:roadSignTex(R.name,end?`←${2*L+2}`:'1→'),side:THREE.DoubleSide}));
      sg.position.set(-nx*(sw/2-.1),3.1,-nz*(sw/2-.1));sg.rotation.y=Math.atan2(tx,tz);g2.add(sg);g2.position.set(x,roadY(...cellOf(x,z),x,z)-.12,z);deco.add(g2);}}
  for(const id in RR){const R=RR[id];if(!R.name||!R.path||!R.path.length||CV(R).some(c=>c.ring))continue;const w=R.w,L=R.path.length-1;
    for(const end of(L?[0,1]:[0])){const n=end?L:0,[i,j]=R.path[n];const r=roads.get(key(i,j));if(!r||r.id!==R.id||r.tn)continue;
      let d=end?[i-R.path[n-1][0],j-R.path[n-1][1]]:L?[R.path[1][0]-i,R.path[1][1]-j]:(R.dirs[0]==='h'?[1,0]:[0,1]);const h=d[0]!==0,dv=h?d[0]:d[1],o0=h?i:j,o1=h?j:i;
      const along=(end?dv>0:dv<0)?(o0+w)*CS-.3:o0*CS+.3,across=o1*CS+.3,x=h?along:across,z=h?across:along,y=roadY(...cellOf(x,z),x,z)-.12;
      const sw=Math.min(2.4,w*CS-.4),g2=new THREE.Group();cyl(g2,.07,.07,3.3,'#8a96a6',0,1.65,0,6);
      const s=new THREE.Mesh(new THREE.PlaneGeometry(sw,sw/4),new THREE.MeshBasicMaterial({map:roadSignTex(R.name,end?`←${2*L+2}`:'1→'),side:THREE.DoubleSide}));
      s.position.set(h?0:sw/2-.1,3.1,h?sw/2-.1:0);s.rotation.y=h?Math.PI/2:0;g2.add(s);g2.position.set(x,y,z);deco.add(g2);}}
  // 터널 입구 : 열린 칸 → 터널 칸 바뀌는 곳
  for(const id in RR){const R=RR[id];if(!R.path)continue;const w=CV(R).length?1:R.w,tn=R.path.map(p=>{const r=roads.get(key(...p));return!!(r&&r.id===R.id&&r.tn);});
    for(let n=1;n<R.path.length;n++){if(tn[n]===tn[n-1])continue;const o=tn[n]?n-1:n,t=tn[n]?n:n-1,[oi,oj]=R.path[o],dx=R.path[t][0]-oi,dz=R.path[t][1]-oj;
      const bx=(oi+w/2)*CS+dx*w*CS/2,bz=(oj+w/2)*CS+dz*w*CS/2,ox=(oi+w/2)*CS,oz=(oj+w/2)*CS,y=Math.max(groundAt(ox,oz),ground0(ox,oz)-.4)+.1,W2=R.w*CS;
      const pg=new THREE.Group();
      const mound=new THREE.Mesh(new THREE.SphereGeometry(1,20,10,0,Math.PI*2,0,Math.PI/2),M('#6d9650'));mound.scale.set(W2/2+3.5,4,5.5);mound.position.set(0,-.2,-5);mound.castShadow=mound.receiveShadow=true;pg.add(mound);   // 입구를 덮는 흙 언덕
      box(pg,.6,2.8,1.4,'#b9b4a6',-(W2/2+.3),1.4,.35);box(pg,.6,2.8,1.4,'#b9b4a6',W2/2+.3,1.4,.35);box(pg,W2+1.8,.8,1.4,'#a8a394',0,3.0,.35);
      const hole=new THREE.Mesh(new THREE.BoxGeometry(W2,2.6,.1),new THREE.MeshBasicMaterial({color:'#121418'}));hole.position.set(0,1.3,.75);pg.add(hole);
      pg.position.set(bx,y,bz);pg.rotation.y=Math.atan2(-dx,-dz);deco.add(pg);}}
  // 가로등 : 길 따라 3칸(60m)마다 양쪽 번갈아 (길 칸 안 가장자리)
  let nl=0;const LQ=new THREE.Quaternion(),LS=new THREE.Vector3(.8,.8,.8),LM=new THREE.Matrix4(),LV=new THREE.Vector3();
  for(const[R,cvv]of CVL()){const pts=curvePts(cvv),hw=R.w*CS/2;   // 곡선길 가로등 : 약 60m 마다 양쪽 번갈아
    for(let s=6,q=0;s<pts.length-3&&nl<LMAX;s+=12,q++){const p=pts[s],a=pts[s-1],b=pts[s+1];let tx=b[0]-a[0],tz=b[1]-a[1];const tl=Math.hypot(tx,tz)||1;tx/=tl;tz/=tl;const sd=q%2?1:-1,nx=-tz*sd,nz=tx*sd;
      const x=p[0]+nx*(hw-.2),z=p[1]+nz*(hw-.2),cc=cellOf(x,z),r=roads.get(key(...cc));if(!r||r.tn)continue;const ang=Math.atan2(nz,-nx),y=roadY(...cc,x,z)-.1;
      LQ.setFromAxisAngle(UPL,ang);LM.compose(LV.set(x,y,z),LQ,LS);lPole.setMatrixAt(nl,LM);lArm.setMatrixAt(nl,LM);lBulb.setMatrixAt(nl,LM);LM.compose(LV.set(x-nx*.5,y+.2,z-nz*.5),LQ,LS);lGlow.setMatrixAt(nl,LM);nl++;}}
  for(const id in RR){const R=RR[id];if(!R.path)continue;const w=R.w;
    R.path.forEach(([i,j],n)=>{if(n%3!==1||nl>=LMAX)return;const h=R.dirs[n]==='h',side=Math.floor(n/3)%2;
      const x=h?cx(i):(side?(i+w)*CS-.2:i*CS+.2),z=h?(side?(j+w)*CS-.2:j*CS+.2):cz(j),cc=cellOf(x,z),r=roads.get(key(...cc));if(!r||r.id!==R.id||r.tn||r.cv)return;
      const ang=h?(side?Math.PI/2:-Math.PI/2):(side?Math.PI:0),y=roadY(...cc,x,z)-.1;LQ.setFromAxisAngle(UPL,ang);LM.compose(LV.set(x,y,z),LQ,LS);
      lPole.setMatrixAt(nl,LM);lArm.setMatrixAt(nl,LM);lBulb.setMatrixAt(nl,LM);LM.compose(LV.set(x+Math.cos(ang)*.5,y+.2,z-Math.sin(ang)*.5),LQ,LS);lGlow.setMatrixAt(nl,LM);nl++;});}
  for(const m of[lPole,lArm,lBulb,lGlow]){m.count=nl;m.instanceMatrix.needsUpdate=true;}
  refreshAll();}
// 자동 가로등 묶음 (한 번에 그리기)
const LMAX=3000,UPL=new THREE.Vector3(0,1,0),lampBulbM=new THREE.MeshStandardMaterial({color:'#fff7d0',emissive:'#000000'});
const lPole=new THREE.InstancedMesh(new THREE.CylinderGeometry(.06,.08,3,6).translate(0,1.5,0),M('#5a6270'),LMAX),
  lArm=new THREE.InstancedMesh(new THREE.BoxGeometry(.75,.08,.1).translate(.33,2.95,0),M('#5a6270'),LMAX),
  lBulb=new THREE.InstancedMesh(new THREE.SphereGeometry(.17,8,6).translate(.65,2.85,0),lampBulbM,LMAX),
  lGlow=new THREE.InstancedMesh(new THREE.CircleGeometry(2.6,24).rotateX(-Math.PI/2),new THREE.MeshBasicMaterial({color:'#ffcf73',transparent:true,opacity:.3,blending:THREE.AdditiveBlending,depthWrite:false,polygonOffset:true,polygonOffsetFactor:-4,polygonOffsetUnits:-4}),LMAX);
for(const m of[lPole,lArm,lBulb,lGlow]){m.count=0;m.frustumCulled=false;scene.add(m);}lPole.castShadow=true;lGlow.visible=false;lGlow.renderOrder=2;
// 끌어 그리기 : 시작 칸 → 끝 칸 (ㄱ자) · 폭 w 칸
function strokeCells(a,b,w){const path=[],dirs=[];let[i,j]=a;const di=Math.sign(b[0]-a[0]),dj=Math.sign(b[1]-a[1]);
  const hFirst=Math.abs(b[0]-a[0])>=Math.abs(b[1]-a[1]);
  const push=(d)=>{path.push([i,j]);dirs.push(d);};
  if(hFirst){while(i!==b[0]){push('h');i+=di;}push(b[1]!==j?'v':'h');while(j!==b[1]){j+=dj;push('v');}}
  else{while(j!==b[1]){push('v');j+=dj;}push(b[0]!==i?'h':'v');while(i!==b[0]){i+=di;push('h');}}
  // 폭 : 진행 방향 오른쪽으로 넓힘 → 끝까지 같은 쪽
  const cells=new Map();path.forEach(([pi,pj],n)=>{for(let a2=0;a2<w;a2++)for(let b2=0;b2<w;b2++){const k=key(pi+a2,pj+b2);if(!cells.has(k))cells.set(k,{i:pi+a2,j:pj+b2,idx:n,dir:dirs[n]});}});
  return {path,dirs,cells,w};}
const TSLOPE=.4,TDEEP=1.5;   // 한 칸(20m)에 4m까지 오르내림 · 땅속 15m 넘으면 터널
function tunnelProfile(st){if(st.prof)return st.prof;const w=st.pw||st.w||1,N=st.path.length;
  const h=st.path.map(([i,j])=>{for(let a=0;a<w;a++)for(let b=0;b<w;b++)if(cellBridge(i+a,j+b))return null;return ground0((i+w/2)*CS,(j+w/2)*CS);});
  const e=h.slice();let p=null;for(let n=0;n<N;n++){if(e[n]==null){p=null;continue;}if(p!=null)e[n]=Math.min(e[n],p+TSLOPE);p=e[n];}
  p=null;for(let n=N-1;n>=0;n--){if(e[n]==null){p=null;continue;}if(p!=null)e[n]=Math.min(e[n],p+TSLOPE);p=e[n];}
  const tn=h.map((v,n)=>v!=null&&n>0&&n<N-1&&v-e[n]>TDEEP);
  return st.prof={h,e,tn,len:tn.filter(Boolean).length};}
function checkStroke(st){let bad='';const hs=[],pf=tunnelProfile(st);
  for(const c of st.cells.values()){const x=cx(c.i),z=cz(c.j);
    if(Math.abs(x)>HX-4||Math.abs(z)>HZ-4){bad='지도 끝이에요';break;}
    if(occ.has(key(c.i,c.j))&&!pf.tn[c.idx]){bad='건물이 있어요';break;}
    if(nearDocheong(x,z)){bad='도청 마당이에요';break;}}
  if(!bad)for(let n=1;n<st.path.length;n++){if(pf.h[n]==null||pf.h[n-1]==null||pf.tn[n]||pf.tn[n-1])continue;
    if(Math.abs(pf.h[n]-pf.h[n-1])>1.0){bad='너무 비탈이에요 (절벽)';break;}}
  return bad;}
function addStroke(type,st,opts={}){if(!opts.id&&!opts.noJoin&&!(st.curve&&st.curve.ring)){const cj=findContinue(st,type);if(cj)return extendRoad(cj,st);}   // 길 끝에서 이어 깔면 같은 길
  const id=opts.id||nextRoad++;nextRoad=Math.max(nextRoad,id+1);
  // 다리 높이 : 물 칸은 양쪽 기슭 높이에 맞춤
  const bh=[];let lastLand=null;st.path.forEach(([i,j],n)=>{if(!cellBridge(i,j))lastLand=ground0(cx(i),cz(j));bh[n]=lastLand;});
  let nextLand=null;for(let n=st.path.length-1;n>=0;n--){const[i,j]=st.path[n];if(!cellBridge(i,j))nextLand=ground0(cx(i),cz(j));const a=bh[n],b=nextLand;bh[n]=Math.max(a??b??0,b??a??0);}
  // 다른 길에서 갈라졌는지 (○○로 ○번길 추천용)
  let parent=opts.parent||null;if(!parent){const[i0,j0]=st.path[0];for(const[a,b]of[[1,0],[-1,0],[0,1],[0,-1]]){const r=roads.get(key(i0+a,j0+b));if(r&&r.id!==id){parent={id:r.id,i:i0+a,j:j0+b};break;}}}
  RR[id]={id,name:opts.name||'',type,w:B[type].road,path:st.path,dirs:st.dirs,parent};if(st.curve)RR[id].curves=[st.curve];
  const pf=tunnelProfile(st);let added=0;for(const[k,c]of st.cells){if(roads.has(k))continue;const r={id,idx:c.idx,dir:c.dir,cw:false};if(st.curve)r.cv=1;if(cellBridge(c.i,c.j))r.br=bh[c.idx]+.9;else if(pf.tn[c.idx])r.tn=pf.e[c.idx]+.14;roads.set(k,r);added++;}
  return {id,added};}

// ── 곡선길 : 시작 a · 휘는 곳 c(곡선이 c 를 지남) · 끝 b / 회전교차로 : ring [가운데 x, z, 반지름] ──
const bez=(a,p,b,t)=>[(1-t)*(1-t)*a[0]+2*(1-t)*t*p[0]+t*t*b[0],(1-t)*(1-t)*a[1]+2*(1-t)*t*p[1]+t*t*b[1]];
function curvePts(cv){const out=[];
  if(cv.ring){const[x,z,r]=cv.ring,n=Math.max(24,Math.ceil(2*Math.PI*r/.5));for(let k=0;k<=n;k++){const a=k/n*Math.PI*2;out.push([x+Math.cos(a)*r,z+Math.sin(a)*r]);}return out;}
  const{a,c,b}=cv,p1=[2*c[0]-(a[0]+b[0])/2,2*c[1]-(a[1]+b[1])/2];let L=0,pv=a;for(let k=1;k<=24;k++){const q=bez(a,p1,b,k/24);L+=Math.hypot(q[0]-pv[0],q[1]-pv[1]);pv=q;}
  const n=Math.max(2,Math.ceil(L/.5));for(let k=0;k<=n;k++)out.push(bez(a,p1,b,k/n));return out;}   // 0.5 단위(5m) 마다 한 점
function curveCells(cv,w){const pts=curvePts(cv),hw=w*CS/2,path=[],dirs=[],cells=new Map(),sIdx=[];let last=null;
  for(const p of pts){const c=cellOf(p[0],p[1]);if(last&&c[0]===last[0]&&c[1]===last[1]){sIdx.push(path.length-1);continue;}
    if(last&&c[0]!==last[0]&&c[1]!==last[1])path.push([c[0],last[1]]);   // 대각선으로 건너뛰면 사이 칸을 넣어 이어지게
    path.push(c);last=c;sIdx.push(path.length-1);}
  path.forEach((c,n)=>{const q=path[Math.min(path.length-1,n+1)],o=path[Math.max(0,n-1)];dirs.push(Math.abs(q[0]-o[0])>=Math.abs(q[1]-o[1])?'h':'v');});
  const RA=Math.ceil(hw/CS)+1,lim=Math.max(hw,1.05);
  pts.forEach((p,s)=>{const[ci,cj]=cellOf(p[0],p[1]);for(let a=-RA;a<=RA;a++)for(let b=-RA;b<=RA;b++){const i=ci+a,j=cj+b,k=key(i,j);if(cells.has(k))continue;
    if(Math.hypot(cx(i)-p[0],cz(j)-p[1])<=lim)cells.set(k,{i,j,idx:sIdx[s],dir:dirs[sIdx[s]]});}});
  path.forEach((c,n)=>{const k=key(...c);if(!cells.has(k))cells.set(k,{i:c[0],j:c[1],idx:n,dir:dirs[n]});});
  return {path,dirs,cells,w,pw:1,curve:cv,pts};}
// 띠 그리기 : 점 줄을 따라 폭 hw 의 매끈한 길 (다리 칸이면 다리 높이)
function ribbon(pts,hw,col,dy,ok,isRoad){const P=[],C=[],I=[];
  for(let s=0;s<pts.length;s++){const p=pts[s],q=pts[Math.min(pts.length-1,s+1)],o=pts[Math.max(0,s-1)];let tx=q[0]-o[0],tz=q[1]-o[1];const tl=Math.hypot(tx,tz)||1;tx/=tl;tz/=tl;
    const cell=roads.get(key(...cellOf(p[0],p[1]))),yb=cell&&cell.br?cell.br:null;
    for(const sd of[-1,1]){const x=p[0]-tz*hw*sd,z=p[1]+tx*hw*sd;P.push(x,(yb!=null?yb:Math.max(groundAt(x,z),ground0(x,z)-.4)+.14)+dy,z);C.push(...(isRoad&&yb!=null?ROADCOL.bridge:col));}
    if(s>0&&ok(s)&&ok(s-1)){const a=2*(s-1);I.push(a,a+2,a+1,a+1,a+2,a+3);}}
  const g=new THREE.BufferGeometry();g.setAttribute('position',new THREE.Float32BufferAttribute(P,3));g.setAttribute('color',new THREE.Float32BufferAttribute(C,3));g.setIndex(I);g.computeVertexNormals();
  const m=new THREE.Mesh(g,new THREE.MeshStandardMaterial({vertexColors:true,roughness:.95,side:THREE.DoubleSide,polygonOffset:true,polygonOffsetFactor:-3,polygonOffsetUnits:-3}));m.receiveShadow=true;roadGroup.add(m);}

// 이음 칸 : 곡선 칸 중 다른 길(곧은 길이나 다른 곡선)과 맞닿은 칸 → 네모로 채워 틈이 안 보이게
function isJoin(i,j,r){for(const[a,b]of[[1,0],[-1,0],[0,1],[0,-1]]){const n=roads.get(key(i+a,j+b));if(n&&!n.tn&&(!n.cv||n.id!==r.id))return true;}return false;}
// 길 끝 붙이기 : 끝 칸이 다른 길에서 2칸 안이면 그 길까지 늘려 이어 줌
function snapRoad(i,j,rad=2){if(roads.has(key(i,j)))return[i,j];let best=null,bd=1e9;
  for(let a=-rad;a<=rad;a++)for(let b=-rad;b<=rad;b++){const r=roads.get(key(i+a,j+b));if(!r||r.tn)continue;const d=a*a+b*b;if(d<bd){bd=d;best=[i+a,j+b];}}return best||[i,j];}
function snapEnd(a,b,w){if(a[0]===b[0]&&a[1]===b[1])return b;const h=Math.abs(b[0]-a[0])>=Math.abs(b[1]-a[1]),d=h?[Math.sign(b[0]-a[0]),0]:[0,Math.sign(b[1]-a[1])];
  for(let k=1;k<=2;k++){const c=[b[0]+d[0]*k,b[1]+d[1]*k];for(let s=0;s<w;s++){const t=h?[c[0],c[1]+s]:[c[0]+s,c[1]];const r=roads.get(key(...t));if(r&&!r.tn)return c;}}return b;}
// 길 하나 통째로 지우기 (회전교차로 허물기) · 되돌리기 가능
function removeRoad(id){const R=RR[id];if(!R)return;const cells=[...roads].filter(([k,r])=>r.id===id);for(const[k]of cells)roads.delete(k);delete RR[id];
  undo.push({t:'roadDel',R,cells});bUndo.disabled=false;rebuildRoads();const c=(CV(R).find(q=>q.ring)||{}).ring;if(c)puff(c[0],groundAt(c[0],c[1]),c[1],10);toast(`${c?'회전교차로':'길'} 허물었어요`);}
function ringAt(x,z){for(const R of Object.values(RR)){const c=(CV(R).find(q=>q.ring)||{}).ring;if(c&&Math.hypot(x-c[0],z-c[1])<=c[2]+R.w*CS/2)return R;}return null;}

// 곡선 조각 목록 (한 길에 곧은 칸 + 곡선 여러 개가 이어질 수 있음) · 예전 저장의 R.curve 도 읽음
const CV=R=>R.curves||(R.curve?[R.curve]:[]);
function CVL(){const L=[];for(const id in RR)for(const c of CV(RR[id]))L.push([RR[id],c]);return L;}
// 이어 깔기 : 새 길의 시작이 같은 종류 길의 끝(또는 시작) 칸 근처면 → 그 길에 붙임 (도로명·번호가 이어짐)
function findContinue(st,type){const s0=st.path[0];let best=null;
  for(const R of Object.values(RR)){if(R.type!==type||!R.path||!R.path.length||CV(R).some(c=>c.ring))continue;
    for(const atEnd of[true,false]){const e=atEnd?R.path[R.path.length-1]:R.path[0],d=Math.abs(e[0]-s0[0])+Math.abs(e[1]-s0[1]);if(d<=R.w&&(!best||d<best.d))best={R,atEnd,d};}}
  return best;}
function extendRoad({R,atEnd},st){const snap={path:R.path.slice(),dirs:R.dirs.slice(),curves:CV(R).slice()},N=st.path.length,L0=R.path.length;
  const bh=[];let lastLand=null;st.path.forEach(([i,j],n)=>{if(!cellBridge(i,j))lastLand=ground0(cx(i),cz(j));bh[n]=lastLand;});
  let nextLand=null;for(let n=N-1;n>=0;n--){const[i,j]=st.path[n];if(!cellBridge(i,j))nextLand=ground0(cx(i),cz(j));const a=bh[n],b=nextLand;bh[n]=Math.max(a??b??0,b??a??0);}
  const pf=tunnelProfile(st),same=(p,q)=>p[0]===q[0]&&p[1]===q[1];let shift=0,map;
  if(atEnd){const skip=same(st.path[0],R.path[L0-1])?1:0;map=n=>Math.max(L0-1,L0-skip+n);R.path=R.path.concat(st.path.slice(skip));R.dirs=R.dirs.concat(st.dirs.slice(skip));}
  else{const rp=st.path.slice().reverse(),rd=st.dirs.slice().reverse(),skip=same(rp[N-1],R.path[0])?1:0;shift=N-skip;map=n=>Math.min(shift,N-1-n);
    for(const r of roads.values())if(r.id===R.id)r.idx+=shift;R.path=rp.slice(0,N-skip).concat(R.path);R.dirs=rd.slice(0,N-skip).concat(R.dirs);}
  if(st.curve){R.curves=CV(R).concat([st.curve]);delete R.curve;}
  const keys=[];for(const[k,c]of st.cells){if(roads.has(k))continue;const r={id:R.id,idx:map(c.idx),dir:c.dir,cw:false};if(st.curve)r.cv=1;
    if(cellBridge(c.i,c.j))r.br=bh[c.idx]+.9;else if(pf.tn[c.idx])r.tn=pf.e[c.idx]+.14;roads.set(k,r);keys.push(k);}
  return {id:R.id,added:keys.length,ext:{snap,keys,shift}};}
