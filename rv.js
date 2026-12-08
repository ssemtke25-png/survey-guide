// 카카오 로드뷰 : config.js에 KAKAO_JS_KEY가 있으면 사이트 안에서 열고, 없으면 카카오맵 링크로
(()=>{const K=window.KAKAO_JS_KEY;if(!K)return;
let ld=null,box=null,rc=null,rvo=null;
const sdk=()=>ld||(ld=new Promise((ok,no)=>{const s=document.createElement('script');s.src='https://dapi.kakao.com/v2/maps/sdk.js?appkey='+encodeURIComponent(K)+'&autoload=false';s.onload=()=>window.kakao&&kakao.maps?kakao.maps.load(ok):no();s.onerror=()=>{ld=null;no()};document.head.appendChild(s)}));
const st=document.createElement('style');st.textContent=`
.rvp{position:fixed;z-index:3000;right:16px;top:76px;width:min(640px,58vw);height:min(460px,70vh);background:#fff;border-radius:12px;box-shadow:0 8px 30px rgba(0,0,0,.28);display:flex;flex-direction:column;overflow:hidden}
.rvh{display:flex;align-items:center;gap:10px;padding:8px 8px 8px 14px;border-bottom:1px solid #e5e7eb;font-size:14px}
.rvh b{white-space:nowrap}.rvh span{flex:1;min-width:0;overflow:hidden;text-overflow:ellipsis;white-space:nowrap;color:#555}
.rvh a{white-space:nowrap;font-size:13px;color:var(--blue,#1a5fd0);text-decoration:none;font-weight:700}
.rvh button{width:36px;height:36px;border:0;background:none;font-size:22px;line-height:1;cursor:pointer;border-radius:8px;color:#333}.rvh button:hover{background:#f0f0f0}
.rvv{flex:1;position:relative;background:#eef0f3}
.rvm{position:absolute;inset:0;display:flex;flex-direction:column;align-items:center;justify-content:center;text-align:center;color:#444;font-size:15px;line-height:1.6;padding:16px}.rvm small{color:#777;font-size:13px}
.rvn{font-size:12px;color:#777;padding:5px 12px}
.rvrs{position:absolute;left:0;bottom:0;width:22px;height:22px;cursor:nesw-resize;z-index:5;touch-action:none;background:linear-gradient(45deg,transparent 0 30%,#999 30% 36%,transparent 36% 52%,#999 52% 58%,transparent 58% 74%,#999 74% 80%,transparent 80%)}.rvrs:hover{background-color:#eef0f3}.rvp .rvn{padding-left:26px}.rvp.big .rvrs{display:none}@media (min-width:861px){.rvh{cursor:move;touch-action:none}.rvp.big .rvh{cursor:default}}.rvp.drg{user-select:none}.rvp.drg .rvv{pointer-events:none}
.rvcone{pointer-events:none}.rvdot{cursor:grab}.rvdot:active{cursor:grabbing}.rvdot i{position:absolute;left:6px;top:6px;width:18px;height:18px;border-radius:50%;background:#1a5fd0;border:3px solid #fff;box-shadow:0 2px 6px rgba(0,0,0,.5);box-sizing:border-box}.rvdot i:after{content:'';position:absolute;inset:-9px;border-radius:50%;border:2px solid #1a5fd0;opacity:0;animation:rvpulse 1.8s ease-out 0s 4}@keyframes rvpulse{0%{transform:scale(.5);opacity:.8}100%{transform:scale(1.3);opacity:0}}@media (prefers-reduced-motion:reduce){.rvdot i:after{animation:none}}.rvtip{font-weight:700;color:#1a5fd0}.rvp .rvn.hot{color:#1a5fd0;font-weight:700;display:block!important}.rvcone svg{transform-origin:45px 45px;transition:transform .08s linear}
.rvlb{background:#e60012;color:#fff;font-weight:800;font-size:15px;padding:5px 11px;border-radius:14px;border:2px solid #fff;box-shadow:0 2px 6px rgba(0,0,0,.35);white-space:nowrap}
.rvp.big{inset:0!important;width:auto!important;height:auto!important;border-radius:0!important}.rvp.big .rvn{display:none}
@media (max-width:860px){.rvrs{display:none}.rvp .rvn{padding-left:12px}.rvp{left:0;right:0;top:auto;bottom:0;width:auto;height:62dvh;border-radius:14px 14px 0 0}.rvh a{font-size:12px}.rvn{display:none}}
@media (max-height:520px) and (orientation:landscape){.rvrs{display:none}.rvp{top:8px;bottom:8px;right:8px;left:auto;width:62vw;height:auto;border-radius:12px}}`;
document.head.appendChild(st);
const close=()=>{coneOff();if(box){box.remove();box=null;rvo=null}};
const big=()=>{if(!box)return;const b=box.classList.toggle('big');if(b){box.dataset.w=box.style.width;box.dataset.h=box.style.height;box.style.width=box.style.height=''}else{box.style.width=box.dataset.w||'';box.style.height=box.dataset.h||''}const k=box.querySelector('.rvz');k.textContent=b?'🗗':'⛶';k.title=k.ariaLabel=b?'작게 보기':'크게 보기';setTimeout(()=>{try{rvo&&rvo.relayout()}catch(e){}},60)};
const brg=(a,b)=>{const y=(b.getLng()-a.getLng())*Math.cos(a.getLat()*Math.PI/180),x=b.getLat()-a.getLat();return(Math.atan2(y,x)*180/Math.PI+360)%360};
const relay=()=>{try{rvo&&rvo.relayout()}catch(e){}};
const pc=()=>matchMedia('(min-width:861px)').matches&&!matchMedia('(max-height:520px) and (orientation:landscape)').matches;
function rsz(b){let raf=0;if(window.ResizeObserver)new ResizeObserver(()=>{cancelAnimationFrame(raf);raf=requestAnimationFrame(relay)}).observe(b);
  if(!pc())return;let sz=null;try{sz=JSON.parse(localStorage.getItem('sg_rvsz')||'null')}catch(e){}
  let w=sz?+sz[0]:Math.min(640,innerWidth*.45),h=sz?+sz[1]:Math.min(460,innerHeight-220),l=sz&&sz[2]!=null?+sz[2]:16,t=sz&&sz[3]!=null?+sz[3]:170;
  const put=()=>{w=Math.max(320,Math.min(w,innerWidth-16));h=Math.max(240,Math.min(h,innerHeight-16));l=Math.max(-w+120,Math.min(l,innerWidth-120));t=Math.max(0,Math.min(t,innerHeight-50));Object.assign(b.style,{left:l+'px',top:t+'px',right:'auto',bottom:'auto',width:w+'px',height:h+'px'})};put();
  const save=()=>{try{localStorage.setItem('sg_rvsz',JSON.stringify([w,h,l,t]))}catch(e){}};
  const drag=(el,fn)=>el.addEventListener('pointerdown',e=>{if(!pc()||b.classList.contains('big')||e.button||e.target.closest('a,button'))return;e.preventDefault();el.setPointerCapture(e.pointerId);const s={x:e.clientX,y:e.clientY,w,h,l,t};
    const mv=ev=>{fn(s,ev.clientX-s.x,ev.clientY-s.y);put()};
    const up=()=>{el.removeEventListener('pointermove',mv);el.removeEventListener('pointerup',up);el.removeEventListener('pointercancel',up);b.classList.remove('drg');save()};
    b.classList.add('drg');el.addEventListener('pointermove',mv);el.addEventListener('pointerup',up);el.addEventListener('pointercancel',up)});
  drag(b.querySelector('.rvrs'),(s,dx,dy)=>{w=Math.max(320,s.w-dx);l=s.l+s.w-w;h=s.h+dy});
  drag(b.querySelector('.rvh'),(s,dx,dy)=>{l=s.l+dx;t=s.t+dy})}
// 지도 위 로드뷰 위치·보는 방향 (부채꼴) : 로드뷰를 돌리거나 옮기면 같이 움직임, 닫으면 사라짐
let cone=null,tgt=null,aim=false,hinted=false,dragOn=false;
const lmap=()=>window.__map||window.__lmap||window.__tmap||null;
const coneOff=()=>{if(cone){try{cone.w.remove();cone.d.remove()}catch(e){}cone=null}};
// 지도 위 카메라 : 부채꼴(보는 방향) + 파란 점(끌어서 옮길 수 있음 · 그림자·커지는 고리로 "움직일 수 있다"는 표시)
function coneSet(rv){const m=lmap();if(!m||!window.L)return;let p,v;try{p=rv.getPosition();v=rv.getViewpoint()}catch(e){return}if(!p)return;
  const ll=[p.getLat(),p.getLng()];
  if(!cone){
    const w=L.marker(ll,{interactive:false,keyboard:false,zIndexOffset:1800,icon:L.divIcon({className:'rvcone',iconSize:[90,90],iconAnchor:[45,45],html:'<svg viewBox="0 0 90 90" width="90" height="90"><path d="M45 45L24 8A42 42 0 0 1 66 8Z" fill="rgba(26,95,208,.32)" stroke="#1a5fd0" stroke-width="1.5"/></svg>'})}).addTo(m);
    const d=L.marker(ll,{draggable:true,keyboard:false,zIndexOffset:1900,title:'끌어서 옮기면 그 자리 로드뷰로 가요',icon:L.divIcon({className:'rvdot',iconSize:[30,30],iconAnchor:[15,15],html:'<i></i>'})}).addTo(m);
    d.on('dragstart',()=>{dragOn=true;d.closeTooltip&&d.unbindTooltip();hinted=true;try{localStorage.setItem('sg_rvdrag','1')}catch(e){}});
    d.on('drag',e=>w.setLatLng(e.target.getLatLng()));
    d.on('dragend',e=>{dragOn=false;moveTo(e.target.getLatLng())});
    cone={w,d};
    let seen=hinted;try{seen=seen||localStorage.getItem('sg_rvdrag')==='1'}catch(e){}
    if(!seen){hinted=true;d.bindTooltip('끌어서 옮겨 보세요',{permanent:true,direction:'right',offset:[14,0],className:'rvtip'}).openTooltip();setTimeout(()=>{try{d.unbindTooltip()}catch(e){}},7000)}
  }else if(!dragOn){cone.w.setLatLng(ll);cone.d.setLatLng(ll)}
  const el=cone.w.getElement();const sv=el&&el.querySelector('svg');if(sv)sv.style.transform='rotate('+((v&&v.pan)||0)+'deg)'}
// 지도에서 고른 자리(끌어 놓은 곳·같은 땅 안을 누른 곳)에서 가장 가까운 로드뷰로 옮김 · 카메라는 내 땅 쪽을 봄
function moveTo(ll){if(!box||!rvo||!rc||!window.kakao)return;const me=box,rv=rvo,pos=new kakao.maps.LatLng(ll.lat,ll.lng),n=box.querySelector('.rvn');
  const say=t=>{if(n){n.textContent=t;n.classList.add('hot');clearTimeout(say.t);say.t=setTimeout(()=>{n.textContent='촬영할 때 모습이라 지금과 다를 수 있어요';n.classList.remove('hot')},3500)}};
  const back=()=>{try{coneSet(rv)}catch(e){}};
  rc.getNearestPanoId(pos,50,id=>{if(me!==box)return;const ok=id=>{aim=true;rv.setPanoId(id,pos);say('그 자리 로드뷰로 옮겼어요')};
    if(id)return ok(id);rc.getNearestPanoId(pos,150,id2=>{if(me!==box)return;if(id2)return ok(id2);say('여기는 가까운 로드뷰가 없어요 · 길 가까이로 옮겨 보세요');back()})})}
window.__rvOpen=()=>!!(box&&rvo&&!box.classList.contains('big'));
window.__rvMove=ll=>moveTo(ll);
function open(lat,lng,href,title,lb){close();
  box=document.createElement('div');box.className='rvp';box.setAttribute('role','dialog');box.setAttribute('aria-label','로드뷰');
  box.innerHTML='<div class="rvh"><b>📷 로드뷰</b><span></span><a target="_blank" rel="noopener">카카오맵에서 ↗</a><button type="button" class="rvz" title="크게 보기" aria-label="크게 보기">⛶</button><button type="button" class="rvx" aria-label="로드뷰 닫기">✕</button></div><div class="rvv"><div class="rvm">불러오는 중…</div></div><div class="rvn">촬영할 때 모습이라 지금과 다를 수 있어요</div>';
  box.insertAdjacentHTML('beforeend','<div class="rvrs" title="끌어서 크기 조절 (위쪽 띠를 끌면 창이 옮겨져요)" aria-hidden="true"></div>');rsz(box);
  box.querySelector('span').textContent=title||'';box.querySelector('a').href=href;box.querySelector('.rvx').onclick=close;box.querySelector('.rvz').onclick=big;
  document.body.appendChild(box);const me=box,v=box.querySelector('.rvv');
  const msg=h=>{if(me===box)v.innerHTML='<div class="rvm">'+h+'</div>'};
  sdk().then(()=>{if(me!==box)return;const pos=new kakao.maps.LatLng(lat,lng);rc=rc||new kakao.maps.RoadviewClient();
    const go=(r,next)=>rc.getNearestPanoId(pos,r,id=>{if(me!==box)return;
      if(!id)return next?next():msg('이 땅 근처(300m 안)에는 로드뷰가 없어요<br><small>산이나 농지 안쪽은 촬영된 길이 없는 경우가 많아요</small>');
      v.innerHTML='';const rv=rvo=new kakao.maps.Roadview(v);
      kakao.maps.event.addListener(rv,'init',()=>{try{const p=rv.getPosition();rv.setViewpoint({pan:brg(p,pos),tilt:0,zoom:0});const el=document.createElement('div');el.className='rvlb';el.textContent='📍 '+(lb||'여기');new kakao.maps.CustomOverlay({position:pos,content:el,xAnchor:.5,yAnchor:1.2,map:rv})}catch(e){}});
      tgt=pos;kakao.maps.event.addListener(rv,'position_changed',()=>{if(rv!==rvo||!aim)return;aim=false;try{rv.setViewpoint({pan:brg(rv.getPosition(),tgt),tilt:0,zoom:0})}catch(e){}});
      ['init','viewpoint_changed','position_changed'].forEach(ev=>kakao.maps.event.addListener(rv,ev,()=>{if(rv===rvo)coneSet(rv)}));
      rv.setPanoId(id,pos)});
    go(50,()=>go(300))}).catch(()=>msg('로드뷰를 불러오지 못했어요<br><small>위의 「카카오맵에서」로 열어 보세요</small>'))}
// 로드뷰를 연 채로 다른 땅을 고르면 로드뷰도 새 땅으로 따라감 (열려 있을 때만)
window.__rvFollow=(lat,lng,title)=>{if(box&&!box.classList.contains('big'))open(lat,lng,'https://map.kakao.com/link/roadview/'+lat+','+lng,title,'내 땅')};
document.addEventListener('click',e=>{const a=e.target.closest&&e.target.closest('a.rvb,a.rvl');if(!a)return;
  const m=a.href.match(/roadview\/(-?[\d.]+),(-?[\d.]+)/);if(!m)return;e.preventDefault();e.stopPropagation();
  const ad=a.closest('.addr');open(+m[1],+m[2],a.href,a.dataset.t||(ad?ad.firstChild.textContent.trim():''),a.dataset.lb||(ad?'내 땅':''))},true);
addEventListener('keydown',e=>{if(e.key==='Escape'&&box){box.classList.contains('big')?big():close()}});
})();
