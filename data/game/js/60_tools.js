// 내 땅 키우기 · 격자 · 놓기 · 길 깔기 · 허물기 (12~14)
// 순서대로 불러옴 (index.html → 00_data → 10 … 80). 앞 파일의 이름(변수·함수)을 그대로 씀

// ════════════════════════════════════════════════════════════════
//  12. 격자 · 미리 보기
// ════════════════════════════════════════════════════════════════
const GR=14,gridGeo=new THREE.BufferGeometry(),gridArr=new Float32Array((GR*2+1)*GR*2*2*2*3);
gridGeo.setAttribute('position',new THREE.BufferAttribute(gridArr,3));
const grid=new THREE.LineSegments(gridGeo,new THREE.LineBasicMaterial({color:'#ffffff',transparent:true,opacity:.5}));grid.visible=false;grid.frustumCulled=false;scene.add(grid);
let gridAt='';function drawGrid(ci,cj){const kk=ci+','+cj;if(kk===gridAt)return;gridAt=kk;let n=0;
  const P=(i,j)=>{const x=i*CS,z=j*CS;gridArr[n++]=x;gridArr[n++]=groundAt(x,z)+.2;gridArr[n++]=z;};
  for(let a=-GR;a<=GR;a++)for(let b=-GR;b<GR;b++){P(ci+a,cj+b);P(ci+a,cj+b+1);P(ci+b,cj+a);P(ci+b+1,cj+a);}
  gridGeo.attributes.position.needsUpdate=true;gridGeo.setDrawRange(0,n/3);}
// 칸 칠하기 (초록/빨강) : 여러 칸
const paintGeo=new THREE.BufferGeometry(),paintMat=new THREE.MeshBasicMaterial({color:'#2fbf4f',transparent:true,opacity:.45,depthWrite:false,side:THREE.DoubleSide});
const paint=new THREE.Mesh(paintGeo,paintMat);paint.visible=false;paint.frustumCulled=false;paint.renderOrder=3;scene.add(paint);
function paintCells(cs,bad){const P=[],I=[];let n=0;for(const[i,j]of cs){const xs=[i*CS,(i+1)*CS],zs=[j*CS,(j+1)*CS];
    for(const[a,b]of[[0,0],[1,0],[1,1],[0,1]]){const x=xs[a],z=zs[b];P.push(x,Math.max(groundAt(x,z),roadY(i,j,x,z)-.1)+.3,z);}I.push(n,n+2,n+1,n,n+3,n+2);n+=4;}
  paintGeo.setAttribute('position',new THREE.Float32BufferAttribute(P,3));paintGeo.setIndex(I);paintGeo.computeBoundingSphere();paintMat.color.set(bad?'#e0393e':'#2fbf4f');paint.visible=true;}
// 서비스 범위 동그라미
const ringGeo=new THREE.BufferGeometry(),ring=new THREE.LineLoop(ringGeo,new THREE.LineBasicMaterial({color:'#f2c400'}));ring.visible=false;ring.frustumCulled=false;scene.add(ring);
function showRing(x,z,rc){if(!rc){ring.visible=false;return;}const P=[],R=rc*CS;for(let n=0;n<96;n++){const a=n/96*Math.PI*2,px2=x+Math.cos(a)*R,pz=z+Math.sin(a)*R;P.push(px2,groundAt(px2,pz)+.6,pz);}
  ringGeo.setAttribute('position',new THREE.Float32BufferAttribute(P,3));ring.visible=true;}

// ════════════════════════════════════════════════════════════════
//  13. 모드 : place(놓기) · road(길 그리기) · cross(횡단보도) · dig(허물기)
// ════════════════════════════════════════════════════════════════
let mode=null,ghost=null,roadType=null,dragA=null,stroke=null;
const modeBox=document.getElementById('mode'),mName=document.getElementById('mName');
function setMode(m,label){mode=m;modeBox.style.display=m?'flex':'none';mName.textContent=label||'';document.getElementById('mRot').style.display=m==='place'?'':'none';document.getElementById('mOk').style.display=m==='place'?'':'none';
  grid.visible=m==='place'||m==='road'||m==='curve';if(!m){paint.visible=false;ring.visible=false;}bDig.classList.toggle('on',m==='dig');canvas.style.cursor=m==='dig'||m==='cross'?'crosshair':'';}
function stopAll(){if(ghost){scene.remove(ghost.g);if(ghost.from)restoreFrom(ghost.from);ghost=null;}dragA=null;stroke=null;setHover(null);setMode(null);
  document.querySelectorAll('.cd.on').forEach(e=>e.classList.remove('on'));}
function ghostMat(g){g.traverse(m=>{if(m.isMesh){m.material=m.material.clone();m.material.transparent=true;m.material.opacity=.7;m.castShadow=false;}});}
function startPlace(k,from){stopAll();const g=getModel(k);ghostMat(g);scene.add(g);ghost={k,rot:from?from.rot:0,g,from,i0:0,j0:0,ok:false,manual:!!from};
  setMode('place',`${B[k].n} 놓기 · 휠/R 돌리기`);const c=lastGround||(hero?hero.position:new THREE.Vector3(dX,0,dZ+60));moveGhost(c.x+(lastGround?0:8),c.z);}
function moveGhost(x,z){if(!ghost)return;const b=B[ghost.k];
  // 문이 길 쪽을 보게 (직접 돌리지 않았을 때)
  if(!ghost.manual&&!b.deco){for(let t=0;t<4;t++){const r=(ghost.rot+t)%4,[i0,j0]=anchorFor(ghost.k,x,z,r);if(touchesRoad(frontCells(ghost.k,i0,j0,r))){ghost.rot=r;break;}}}
  const[i0,j0]=anchorFor(ghost.k,x,z,ghost.rot);ghost.i0=i0;ghost.j0=j0;
  const r=check(ghost.k,i0,j0,ghost.rot,ghost.from);ghost.ok=!r.bad;ghost.why=r.bad;
  const noRoad=!r.bad&&!b.deco&&!touchesRoad(ringCells(ghost.k,i0,j0,ghost.rot));
  ghost.g.rotation.y=-ghost.rot*Math.PI/2;ghost.g.position.set(r.x,r.hi+1.2,r.z);ghost.y0=r.hi;
  paintCells(cellsOf(ghost.k,i0,j0,ghost.rot),!!r.bad);if(noRoad)paintMat.color.set('#f2a400');
  mName.textContent=`${b.n} · ${r.bad||(noRoad?'길에 안 붙어 있어요 (놓을 수는 있음)':'놓을 수 있어요')} · 휠/R 돌리기`;
  showRing(r.x,r.z,b.svc);drawGrid(Math.round(r.x/CS),Math.round(r.z/CS));}
function rotGhost(dir=1){if(!ghost)return;ghost.manual=true;ghost.rot=(ghost.rot+dir+4)%4;moveGhost(ghost.g.position.x,ghost.g.position.z);}
function dropGhost(){if(!ghost)return;if(!ghost.ok){toast(ghost.why||'여기는 안 돼요');return;}
  const{k,i0,j0,rot,from}=ghost;scene.remove(ghost.g);ghost=null;const o=addBuilt(k,i0,j0,rot);
  toast(from?`${B[k].n} 옮김`:`${B[k].n} 완성!`+(o.road||B[k].deco?'':' · 길을 이어 주세요'));if(hero)hero.userData.jump=1;
  if(from){setMode(null);}else startPlace(k);}   // 같은 걸 계속 놓기 (Esc 로 그만)
function restoreFrom(f){addBuilt(f.k,f.i0,f.j0,f.rot,false);}
function moveBuilt(o){scene.remove(o.g);if(o.flag){scene.remove(o.flag);o.flag=null;}removeBuilt(o);const f={k:o.k,i0:o.i0,j0:o.j0,rot:o.rot};closeInfo();startPlace(o.k,f);ghost.from=f;}
// 길
function startRoad(k){stopAll();roadType=k;setMode('road',`${B[k].n} 깔기 · 시작 칸에서 끝 칸까지 끌기`);}
function roadPreview(b){b=snapEnd(dragA,b,B[roadType].road);stroke=strokeCells(dragA,b,B[roadType].road);const bad=checkStroke(stroke);stroke.bad=bad;
  paintCells([...stroke.cells.values()].map(c=>[c.i,c.j]),!!bad);const pf=tunnelProfile(stroke);mName.textContent=`${B[roadType].n} ${stroke.path.length*20}m`+(pf.len?` · 터널 ${pf.len*20}m`:'')+` · ${bad||'놓을 수 있어요'}`;drawGrid(b[0],b[1]);}
function roadCommit(){if(!stroke)return;if(stroke.bad){toast(stroke.bad);}else{const{id,added,ext}=addStroke(roadType,stroke);if(added){undo.push(ext?{t:'ext',id,...ext}:{t:'road',id});bUndo.disabled=false;rebuildRoads();
  const wb=[...stroke.cells.values()].some(c=>roads.get(key(c.i,c.j))&&roads.get(key(c.i,c.j)).br);const tl=tunnelProfile(stroke).len;toast((ext&&RR[id].name?`「${RR[id].name}」 이어서 `:ext?'이어서 ':'')+`${B[roadType].n} ${stroke.path.length*20}m`+(wb?' · 다리 놓음':'')+(tl?` · 터널 ${tl*20}m 뚫음`:'')+' · 길을 누르면 이름 짓기');}}
  stroke=null;dragA=null;paint.visible=false;controls.enabled=true;}

// ── 14. 허물기 ──
let hoverB=null;const undo=[],dust=[],dying=[];
const bDig=document.getElementById('bDig'),bUndo=document.getElementById('bUndo');
bDig.onclick=()=>{if(mode==='dig'){stopAll();return;}stopAll();closeInfo();setMode('dig','🚜 허물기 · 건물이나 길을 누르세요');};
function setHover(o){if(hoverB===o)return;const pt=(oo,c)=>oo&&oo.g.traverse(m=>{if(m.isMesh&&m.material.emissive){if(!m.userData.own){m.material=m.material.clone();m.userData.own=1;}m.material.emissive.set(c);}});pt(hoverB,'#000000');hoverB=o;pt(hoverB,'#7a1010');}
function puff(x,y,z,n=14){for(let q=0;q<n;q++){const p=new THREE.Mesh(new THREE.SphereGeometry(.6+Math.random()*.8,8,6),new THREE.MeshBasicMaterial({color:'#b8ad99',transparent:true,opacity:.8,depthWrite:false}));
  p.position.set(x+(Math.random()-.5)*4,y+.5+Math.random()*2,z+(Math.random()-.5)*4);p.userData.v=new THREE.Vector3((Math.random()-.5)*3,1.5+Math.random()*2,(Math.random()-.5)*3);p.userData.t=0;scene.add(p);dust.push(p);}}
function demolish(o){setHover(null);if(o.flag){scene.remove(o.flag);o.flag=null;}removeBuilt(o);undo.push({t:'bld',k:o.k,i0:o.i0,j0:o.j0,rot:o.rot});bUndo.disabled=false;o.dead=0;dying.push(o);
  puff(o.g.position.x,o.g.position.y,o.g.position.z);toast(`${B[o.k].n} 허물었어요`);if(sel===o)closeInfo();}
function digRoad(i,j){const k=key(i,j),r=roads.get(k);if(!r)return;roads.delete(k);undo.push({t:'cell',k,r});bUndo.disabled=false;rebuildRoads();puff(cx(i),groundAt(cx(i),cz(j)),cz(j),5);}
bUndo.onclick=()=>{const u=undo.pop();if(!u)return;
  if(u.t==='bld'){const r=check(u.k,u.i0,u.j0,u.rot);if(r.bad){toast('그 자리에 다른 게 있어 못 되돌려요');undo.push(u);return;}addBuilt(u.k,u.i0,u.j0,u.rot);toast(`${B[u.k].n} 되돌림`);}
  if(u.t==='cell'){if(occ.has(u.k)){toast('그 자리에 건물이 있어요');undo.push(u);return;}roads.set(u.k,u.r);rebuildRoads();}
  if(u.t==='ext'){const R=RR[u.id];for(const k of u.keys)roads.delete(k);if(u.shift)for(const r of roads.values())if(r.id===u.id)r.idx-=u.shift;
    if(R){R.path=u.snap.path;R.dirs=u.snap.dirs;R.curves=u.snap.curves;}rebuildRoads();toast('이어 깔기 되돌림');}
  if(u.t==='roadDel'){if(u.cells.some(([k])=>occ.has(k))){toast('그 자리에 건물이 있어요');undo.push(u);return;}RR[u.R.id]=u.R;for(const[k,r]of u.cells)roads.set(k,r);rebuildRoads();toast('허문 길 되돌림');}
  if(u.t==='road'){for(const[k,r]of[...roads])if(r.id===u.id)roads.delete(k);delete RR[u.id];rebuildRoads();toast('길 깔기 되돌림');}
  bUndo.disabled=!undo.length;};

// ── 곡선길 · 회전교차로 그리기 : ① 시작 ② 휘는 곳 ③ 끝 (회전교차로는 가운데 한 번) ──
let cvPts=[],cvK=null;
function startCurve(k){stopAll();cvK=k;roadType=B[k].base;cvPts=[];setMode('curve',B[k].ring?`${B[k].n} · 가운데를 누르세요`:`${B[k].n} · ① 시작점을 누르세요`);}
const snapP=(p,stick)=>{let[i,j]=cellOf(p.x,p.z);if(stick)[i,j]=snapRoad(i,j);return[cx(i),cz(j)];};   // 시작·끝은 가까운 길(2칸 안)에 붙임
function curveStroke(cur){const w=B[roadType].road;if(B[cvK].ring)return curveCells({ring:[cur[0],cur[1],w*CS+3]},w);
  if(!cvPts.length)return null;const a=cvPts[0];if(cvPts.length===2)cur=snapP({x:cur[0],z:cur[1]},true);return curveCells(cvPts.length===1?{a,c:[(a[0]+cur[0])/2,(a[1]+cur[1])/2],b:cur}:{a,c:cvPts[1],b:cur},w);}
function curveHover(p){const cur=snapP(p);drawGrid(...cellOf(cur[0],cur[1]));const st=curveStroke(cur);
  if(!st){paintCells([cellOf(cur[0],cur[1])],false);stroke=null;return;}st.bad=checkStroke(st);stroke=st;paintCells([...st.cells.values()].map(c=>[c.i,c.j]),!!st.bad);
  const pf=tunnelProfile(st);mName.textContent=`${B[cvK].n} 약 ${st.pts.length*5}m`+(pf.len?` · 터널 ${pf.len*20}m`:'')+` · ${st.bad||(B[cvK].ring?'누르면 놓아요':cvPts.length===1?'② 휘는 곳을 누르세요':'③ 끝점을 누르면 놓아요')}`;}
function curveClick(p){if(!B[cvK].ring&&cvPts.length<2){cvPts.push(snapP(p,cvPts.length===0));curveHover(p);return;}
  curveHover(p);if(stroke&&!stroke.bad){const k=cvK;roadCommit();startCurve(k);}else toast(stroke&&stroke.bad||'여기는 안 돼요');}
