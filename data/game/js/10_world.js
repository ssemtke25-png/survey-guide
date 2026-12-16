// 내 땅 키우기 · 땅 · 물 · 장면 · 빛 (1~3)
// 순서대로 불러옴 (index.html → 00_data → 10 … 80). 앞 파일의 이름(변수·함수)을 그대로 씀

const DOCHEONG={lat:36.5760,lon:128.5052};
const Z=META.z,N=META.n,SEG=255,tx0=META.tx0,ty0=META.ty0;
const lon2x=(lon,z)=>(lon+180)/360*Math.pow(2,z);
const lat2y=(lat,z)=>{const r=lat*Math.PI/180;return (1-Math.log(Math.tan(r)+1/Math.cos(r))/Math.PI)/2*Math.pow(2,z);};
const x2lon=(x,z)=>x/Math.pow(2,z)*360-180;
const y2lat=(y,z)=>{const n=Math.PI-2*Math.PI*y/Math.pow(2,z);return 180/Math.PI*Math.atan(.5*(Math.exp(n)-Math.exp(-n)));};
const W=256*N;
const lonW=x2lon(tx0,Z),lonE=x2lon(tx0+N,Z),latN=y2lat(ty0,Z),latS=y2lat(ty0+N,Z);
const sizeX=(lonE-lonW)*111320*Math.cos(DOCHEONG.lat*Math.PI/180),sizeZ=(latN-latS)*111320,S=10;

// ── 1. 맨땅 높이 ──
const hc=document.createElement('canvas');hc.width=hc.height=W;const hx=hc.getContext('2d');
hx.drawImage(DEM_IMG,0,0);   // DEM_IMG : 시작 단계(index.html)에서 미리 받아 둠
const px=hx.getImageData(0,0,W,W).data,H=new Float32Array(W*W);
for(let k=0;k<W*W;k++)H[k]=px[k*4]*256+px[k*4+1]+px[k*4+2]/256-32768;
function hAtPix(u,v){u=Math.max(0,Math.min(W-1.001,u));v=Math.max(0,Math.min(W-1.001,v));const i=Math.floor(u),j=Math.floor(v),fu=u-i,fv=v-j;
  return H[j*W+i]*(1-fu)*(1-fv)+H[j*W+i+1]*fu*(1-fv)+H[(j+1)*W+i]*(1-fu)*fv+H[(j+1)*W+i+1]*fu*fv;}
const pixOf=(lat,lon)=>[(lon2x(lon,Z)-tx0)*256,(lat2y(lat,Z)-ty0)*256];
let minH=1e9,maxH=-1e9;for(const h of H){if(h<minH)minH=h;if(h>maxH)maxH=h;}

// ── 2. 강·호수 · 땅 색 ──
const wl=(META.water&&META.water.lines)||[],wp=(META.water&&META.water.polys)||[];
const water={lines:wl.map(l=>({w:l.w,pts:l.pts.map(([a,b])=>pixOf(a,b))})),polys:wp.map(p=>p.map(([a,b])=>pixOf(a,b)))};
const TEX=2048,tc=document.createElement('canvas');tc.width=tc.height=TEX;const tg=tc.getContext('2d');
const img=tg.createImageData(TEX,TEX),dd=img.data,sc=W/TEX,mpp=sizeX/W;
function col(h,sl){const t=(h-minH)/Math.max(1,maxH-minH);let c=t<.18?[166,186,112]:t<.45?[118,158,86]:t<.75?[84,128,70]:[120,112,84];
  if(t<.18&&sl<.06)c=[182,192,128];const k=Math.max(.72,1-sl*1.2);return c.map(v=>v*k);}
for(let y=0;y<TEX;y++)for(let x=0;x<TEX;x++){const u=x*sc,v=y*sc,h=hAtPix(u,v);
  const ddx=(hAtPix(u+1,v)-hAtPix(u-1,v))/(2*mpp),ddz=(hAtPix(u,v+1)-hAtPix(u,v-1))/(2*mpp);const c=col(h,Math.hypot(ddx,ddz)),o=(y*TEX+x)*4;dd[o]=c[0];dd[o+1]=c[1];dd[o+2]=c[2];dd[o+3]=255;}
tg.putImageData(img,0,0);
const k2=TEX/W;tg.fillStyle=tg.strokeStyle='#4f8fc4';tg.lineCap=tg.lineJoin='round';
for(const p of water.polys){tg.beginPath();p.forEach(([u,v],i)=>i?tg.lineTo(u*k2,v*k2):tg.moveTo(u*k2,v*k2));tg.closePath();tg.fill();}
for(const l of water.lines){tg.lineWidth=l.w*k2*(30/mpp);tg.beginPath();l.pts.forEach(([u,v],i)=>i?tg.lineTo(u*k2,v*k2):tg.moveTo(u*k2,v*k2));tg.stroke();}
const texPix=tg.getImageData(0,0,TEX,TEX).data;
const isWaterPix=(u,v)=>{const x=Math.max(0,Math.min(TEX-1,Math.round(u*k2))),y=Math.max(0,Math.min(TEX-1,Math.round(v*k2))),o=(y*TEX+x)*4;return texPix[o]===0x4f&&texPix[o+1]===0x8f&&texPix[o+2]===0xc4;};

// ── 3. 장면 · 지형 ──
const canvas=document.getElementById('c');
const renderer=new THREE.WebGLRenderer({canvas,antialias:true});renderer.setPixelRatio(Math.min(2,devicePixelRatio));renderer.shadowMap.enabled=true;
const scene=new THREE.Scene();const SKY_D=new THREE.Color('#cfe3f2'),SKY_N=new THREE.Color('#1c2742');scene.background=SKY_D.clone();scene.fog=new THREE.Fog('#cfe3f2',700,2600);
const camera=new THREE.PerspectiveCamera(45,1,.5,6000);const SKY_NIGHT=new THREE.Color('#24345c');
const hemi=new THREE.HemisphereLight('#ffffff','#7a8a60',.5),amb=new THREE.AmbientLight('#ffffff',.12);scene.add(hemi,amb);
const sun=new THREE.DirectionalLight('#fff6e0',.75);sun.castShadow=true;sun.shadow.mapSize.set(2048,2048);
Object.assign(sun.shadow.camera,{left:-80,right:80,top:80,bottom:-80,near:1,far:700});scene.add(sun,sun.target);
const moonL=new THREE.DirectionalLight('#a9bbff',0);scene.add(moonL,moonL.target);   // 달빛 (그림자 없음)
const moonTex=(()=>{const cv=document.createElement('canvas');cv.width=cv.height=128;const g=cv.getContext('2d'),gr=g.createRadialGradient(64,64,18,64,64,64);
  gr.addColorStop(0,'rgba(255,246,216,.55)');gr.addColorStop(1,'rgba(255,246,216,0)');g.fillStyle=gr;g.fillRect(0,0,128,128);return new THREE.CanvasTexture(cv);})();
const moon=new THREE.Group();moon.add(new THREE.Mesh(new THREE.SphereGeometry(26,20,14),new THREE.MeshBasicMaterial({color:'#fff4d6',fog:false})));
{const halo=new THREE.Sprite(new THREE.SpriteMaterial({map:moonTex,fog:false,depthWrite:false,blending:THREE.AdditiveBlending}));halo.scale.set(170,170,1);moon.add(halo);}
moon.visible=false;scene.add(moon);
const geo=new THREE.PlaneGeometry(sizeX/S,sizeZ/S,SEG,SEG);geo.rotateX(-Math.PI/2);
const pos=geo.attributes.position,GH=new Float32Array((SEG+1)*(SEG+1)),GH0=new Float32Array((SEG+1)*(SEG+1));
for(let k=0;k<pos.count;k++){const i=k%(SEG+1),j=Math.floor(k/(SEG+1)),u=i/SEG*(W-1),v=j/SEG*(W-1);
  let h=(hAtPix(u,v)-minH)/S;GH0[k]=h;
  if(isWaterPix(u,v)){let n=0;for(const[a,b]of[[3,0],[-3,0],[0,3],[0,-3]])if(isWaterPix(u+a,v+b))n++;h-=n===4?1.2:.5;}
  GH[k]=h;pos.setY(k,h);}
geo.computeVertexNormals();
const tex=new THREE.CanvasTexture(tc);tex.anisotropy=8;
const land=new THREE.Mesh(geo,new THREE.MeshStandardMaterial({map:tex,roughness:1}));land.receiveShadow=true;scene.add(land);
const HX=sizeX/S/2,HZ=sizeZ/S/2;
function gAt(A,x,z){const gx=(x+HX)/(2*HX)*SEG,gz=(z+HZ)/(2*HZ)*SEG;
  const i=Math.max(0,Math.min(SEG-1,Math.floor(gx))),j=Math.max(0,Math.min(SEG-1,Math.floor(gz))),fu=Math.min(1,Math.max(0,gx-i)),fv=Math.min(1,Math.max(0,gz-j));
  const a=A[j*(SEG+1)+i],b=A[j*(SEG+1)+i+1],c=A[(j+1)*(SEG+1)+i],e=A[(j+1)*(SEG+1)+i+1];
  return fu+fv<=1?a+(b-a)*fu+(c-a)*fv:e+(c-e)*(1-fu)+(b-e)*(1-fv);}
const groundAt=(x,z)=>gAt(GH,x,z),ground0=(x,z)=>gAt(GH0,x,z);
const toPix=(x,z)=>[(x/(2*HX)+.5)*W,(z/(2*HZ)+.5)*W];
const fromPix=(u,v)=>[(u/W-.5)*2*HX,(v/W-.5)*2*HZ];
const isWater=(x,z)=>{const[u,v]=toPix(x,z);return isWaterPix(u,v);};
const cx=i=>(i+.5)*CS,cz=j=>(j+.5)*CS,key=(i,j)=>i+','+j;
const cellOf=(x,z)=>[Math.floor(x/CS),Math.floor(z/CS)];
