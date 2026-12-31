// 거점 시안 03: 모터가 얇은 잎을 서로 부딪치게 하는 장치의 시뮬레이션.
// 입력은 거점 보드가 넘기는 S 줄의 값뿐이다 (위치는 모른다). 모아레·픽셀 시안과 같은 feed/step/draw/info 모양이다.
// 장치: 낮은 받침 위에 작은 서보 6개가 2개씩 짝을 짓는다. 서보마다 가는 막대가 서 있고 끝에 잎 모양 종이가 붙어 있다.
// 짝의 두 막대가 안쪽으로 기울면 잎 끝이 서로 부딪힌다. 화면은 3D로 그린 장치 모습이고, 실제 거점에는 화면이 없다.
//
// 무엇이 무엇을 바꾸나 (시작값, 보고 고친다)
//  아무도 없음                → 여섯 잎 모두 벌린 채 멈춰 있다 (기본 상태). 팀이 떠나면 천천히 이 자리로 돌아온다
//  거점이 받은 세기 here      → 그 사람 짝이 잎을 부딪친다. 가까울수록 자주(0.35→2회/초), 세게. -88 dBm 0, -64 dBm 1
//  기기의 최강 비콘 세기 rssi → 약할수록 짝의 두 박자가 어긋나 서로 빗나간다. -56 dBm 0, -72 dBm 1
//                              (모아레의 -46~-66보다 낮춘 것은, 리허설에서 흔한 -60 dBm대에 늘 빗나가 버리기 때문)
//  loss ≥ 0.95 (끊김 직후 무음) → 그 짝은 그 자리에서 멈춘다 (서보가 지금 각도를 붙잡는다)
//  끊김 뒤 water (파도)       → 두 잎이 함께 천천히 크게 흔들리며 서로 쓸린다
//  water 0.45~0.9 (겹침)      → 조금 느리고 살살 친다
//  loss < 0.95 (아주 가까움)   → 부딪힘이 0.1~0.3초씩 끊긴다
//  near (동행이 가까움)       → 세 짝의 박자가 서로 맞아 간다
(function(g){'use strict'
const unit=x=>x<0?0:x>1?1:x,TAU=Math.PI*2,D=Math.PI/180
const ease=(cur,target,dt,tau)=>cur+(target-cur)*(1-Math.exp(-dt/Math.max(1e-3,tau)))
function hash(a,b,c,d){let h=(a*374761393+b*668265263+c*2246822519+d*3266489917)>>>0;h=Math.imul(h^(h>>>15),2246822519)>>>0;h=Math.imul(h^(h>>>13),3266489917)>>>0;return ((h^(h>>>16))>>>0)/4294967296}

const DEFAULT={hearFrom:-88,hearTo:-64,alignAt:-56,splitAt:-72,expire:.9,vanishAt:.95,slots:3,
 rest:-22,       // 벌린 각도 (도). 바깥으로 기울어 있다
 hitAt:16,       // 두 잎 끝이 닿는 각도 (도). asin(0.08/0.29)
 push:5,         // 닿은 뒤 더 미는 각도 (가장 가까울 때)
 rateLo:.35,rateHi:2,   // 부딪히는 횟수 (회/초)
 vmax:520,       // 서보 최고 속도 (도/초). SG90급 0.12초/60도
 dark:[10,10,10],paper:[242,240,232],dim:1,ss:1}
const YC=Math.cos(-38*Math.PI/180),YS=Math.sin(-38*Math.PI/180)
const PAIRS=[-.56,0,.56],HALF=.08,PIV=.064,ROD=.2,LEAF0=.075,LEAF1=.29

function create(opt={}){
 const o={...DEFAULT,...opt}
 const last=new Map()
 const slots=Array.from({length:o.slots},(_,k)=>({k,id:0,a:0,m:0,v:0,w:0,near:0,frag:0,cutAt:-99,data:null,
  ph:hash(k,1,2,3),hold:0,arms:[{th:o.rest,vel:0,tg:o.rest},{th:o.rest,vel:0,tg:o.rest}],touch:false,press:0}))
 let gph=0,hits=[],clock=0
 function feed(list,now){for(const r of list)if(r)last.set(r.id,{r,at:now})}
 function step(dt,now){
  clock=now
  for(const [id,x] of last)if(now-x.at>o.expire)last.delete(id)
  const live=[...last.values()].map(x=>x.r).filter(r=>r.active&&r.here>o.hearFrom).sort((a,b)=>b.here-a.here)
  const ids=new Set(live.map(r=>r.id))
  for(const s of slots)if(s.id&&!ids.has(s.id)){s.data=null;if(s.a<.01){s.id=0}}
  for(const r of live){if(slots.some(s=>s.id===r.id))continue;const free=slots.find(s=>!s.id);if(free){free.id=r.id;free.a=0}}
  gph+=dt*1.1
  for(const s of slots){
   const r=s.id?live.find(x=>x.id===s.id):null
   s.data=r||null
   const a=r?unit((r.here-o.hearFrom)/(o.hearTo-o.hearFrom)):0
   const m=r?unit((o.alignAt-r.rssi)/(o.alignAt-o.splitAt)):s.m
   const gone=r&&r.loss>=o.vanishAt?1:0
   if(gone&&s.v<.5)s.cutAt=now
   s.a=ease(s.a,a,dt,.8);s.m=ease(s.m,m,dt,1.2)
   s.v=ease(s.v,gone,dt,gone?.03:.4)
   s.w=ease(s.w,r?r.water:0,dt,.25);s.near=ease(s.near,r?r.near:0,dt,.6)
   s.frag=r&&!gone?r.loss:0
   // 박자: 가까울수록 빠르다. 동행이 가까우면 세 짝이 같은 박자로 끌려간다
   const rate=o.rateLo+(o.rateHi-o.rateLo)*s.a
   let d=(gph-s.ph)%1;if(d>.5)d-=1;if(d<-.5)d+=1
   s.ph+=dt*(rate*(1-.25*s.w)+1.6*s.near*d)
   // 조각 누락: 0.1~0.3초씩 붙잡는다
   if(s.frag>0&&s.hold<=0){const tk=Math.floor(now*7);if(hash(s.k,tk,5,5)<s.frag*.45)s.hold=.1+.2*hash(s.k,tk,6,6)}
   s.hold-=dt
   const frozen=s.v>.5
   const wave=unit((s.w-.88)/.1)     // 끊김 뒤의 파도만. 함께 걸을 때의 겹침(0.45~0.9)은 살살 친다
   s.arms.forEach((arm,j)=>{
    let tg,vmax=o.vmax
    if(frozen||s.hold>0){arm.tg=arm.th;arm.vel=0;return}
    if(!s.id||s.a<.03){tg=o.rest;vmax=40}                                   // 기본 자리로 천천히
    else{
     const off=j?s.m*.38:0                                                  // 약한 신호: 두 박자가 어긋난다
     const f=((s.ph+off)%1+1)%1
     const close=f<.25
     const tap=close?o.hitAt+1+o.push*s.a*(1-.6*s.w):o.hitAt-(o.hitAt-o.rest)*(.45+.55*(1-s.a))  // 멀면 크게 벌렸다가 드물게, 가까우면 짧게 자주
     const sw=o.rest+(o.hitAt+1.5-o.rest)*(.5+.5*Math.sin(TAU*(now-s.cutAt)/6-Math.PI/2))
     tg=tap*(1-wave)+sw*wave;vmax=o.vmax*(1-wave)+60*wave
    }
    const err=tg-arm.th,want=Math.max(-vmax,Math.min(vmax,err*40))
    arm.vel=ease(arm.vel,want,dt,.025);arm.th+=arm.vel*dt;arm.tg=tg
   })
   // 닿음: 두 잎 끝의 x
   const tipL=-HALF+LEAF1*Math.sin(s.arms[0].th*D),tipR=HALF-LEAF1*Math.sin(s.arms[1].th*D)
   const over=tipL-tipR
   if(over>=-.002&&!s.touch){hits.push({k:s.k,v:unit((s.arms[0].vel+s.arms[1].vel)/900),at:now})}
   s.touch=over>=-.002;s.press=Math.max(0,over)
  }
 }
 function events(){const h=hits;hits=[];return h}

 // ---------- 3D (소프트웨어 래스터) ----------
 const cam=o.cam||{eye:[.16,.4,2.0],at:[0,.15,0],fov:28}
 const Ld=norm([.3,.8,.95])
 function norm(v){const l=Math.hypot(v[0],v[1],v[2]);return [v[0]/l,v[1]/l,v[2]/l]}
 function sub(a,b){return [a[0]-b[0],a[1]-b[1],a[2]-b[2]]}
 function cross(a,b){return [a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]]}
 function dot(a,b){return a[0]*b[0]+a[1]*b[1]+a[2]*b[2]}
 function box(T,c,s,mat){const [x,y,z]=c,[a,b,d]=s.map(v=>v/2)
  const P=[[x-a,y-b,z-d],[x+a,y-b,z-d],[x+a,y+b,z-d],[x-a,y+b,z-d],[x-a,y-b,z+d],[x+a,y-b,z+d],[x+a,y+b,z+d],[x-a,y+b,z+d]]
  for(const f of [[0,3,2,1],[4,5,6,7],[0,4,7,3],[1,2,6,5],[3,7,6,2],[0,1,5,4]]){T.push([P[f[0]],P[f[1]],P[f[2]],mat]);T.push([P[f[0]],P[f[2]],P[f[3]],mat])}}
 const STATIC=[]
 STATIC.push([[-3,0,-3],[3,0,3],[3,0,-3],'floor'],[[-3,0,-3],[-3,0,3],[3,0,3],'floor'])
 box(STATIC,[0,.02,0],[1.86,.04,.3],'plinth')
 for(const cx of PAIRS)for(const sx of [-1,1]){
  box(STATIC,[cx+sx*HALF,.04+.016,-.003],[.024,.032,.024],'servo')    // 서보 몸통. 축이 앞(관객 쪽)을 본다
  box(STATIC,[cx+sx*HALF,.04+.003,-.003],[.034,.006,.03],'servo')
 }
 function armTris(T,cx,sx,th,press,vel,k){
  // sx -1: 왼쪽(오른쪽으로 기울면 안쪽), +1: 오른쪽
  const piv=[cx+sx*HALF,PIV,.012],ang=sx*th*D,c=Math.cos(ang),s=Math.sin(ang)
  const R=(x,y,z)=>[piv[0]+x*c-y*s,piv[1]+x*s+y*c,piv[2]+z]
  // 잎의 면은 관객 쪽으로 38도 돌려 붙인다 (마주 보는 면은 그대로 평행)
  const RL=(x,y,z)=>R(x*YC+z*YS,y,-x*YS+z*YC)
  // 서보 혼과 막대
  const r=.0022
  for(const [a,b,w] of [[-.006,ROD,r],[-.01,.012,.007]]){const q=[R(-w,a,-w),R(w,a,-w),R(w,b,-w),R(-w,b,-w),R(-w,a,w),R(w,a,w),R(w,b,w),R(-w,b,w)]
   for(const f of [[0,3,2,1],[4,5,6,7],[0,4,7,3],[1,2,6,5],[3,7,6,2]]){T.push([q[f[0]],q[f[1]],q[f[2]],'rod']);T.push([q[f[0]],q[f[2]],q[f[3]],'rod'])}}
  // 잎: 막대를 잎맥으로 삼는 얇은 종이. 끝은 관성과 눌림으로 휜다
  const NU=12,NW=7,grid=[]
  const mid=cx
  const lag=-sx*Math.max(-1,Math.min(1,vel/600))*.012
  for(let i=0;i<=NU;i++){const u=i/NU,y=LEAF0+(LEAF1-LEAF0)*u,hw=.05*Math.pow(Math.sin(Math.PI*Math.pow(u,.75)),.85)
   const row=[]
   for(let j=0;j<=NW;j++){const wv=(j/NW*2-1)*hw
    let bx=lag*u*u   // 관성 휨
    bx+=-.003*u*(wv/.05)*(wv/.05)                         // 종이가 살짝 오목하다
    let p=RL(bx,y,wv)
    // 닿은 쪽: 가운데 선을 넘지 못하고 눌린다
    if(sx<0&&p[0]>mid-.0015){const e=p[0]-(mid-.0015);p=[mid-.0015-e*.15,p[1]-e*.3,p[2]]}
    if(sx>0&&p[0]<mid+.0015){const e=(mid+.0015)-p[0];p=[mid+.0015+e*.15,p[1]-e*.3,p[2]]}
    row.push(p)}
   grid.push(row)}
  for(let i=0;i<NU;i++)for(let j=0;j<NW;j++){const a=grid[i][j],b=grid[i][j+1],cc=grid[i+1][j+1],d=grid[i+1][j]
   T.push([a,b,cc,'leaf'],[a,cc,d,'leaf'])}
 }
 function scene(){const T=STATIC.slice()
  slots.forEach((s,k)=>{armTris(T,PAIRS[k],-1,s.arms[0].th,s.press,s.arms[0].vel,k);armTris(T,PAIRS[k],1,s.arms[1].th,s.press,s.arms[1].vel,k)})
  return T}
 // 행렬
 function lookAt(eye,at){const f=norm(sub(at,eye)),r=norm(cross(f,[0,1,0])),u=cross(r,f);return {eye,f,r,u}}
 const SM=256;let smap=new Float32Array(SM*SM)
 const LV=(()=>{const f=[-Ld[0],-Ld[1],-Ld[2]],r=norm(cross(f,[0,0,1])),u=cross(r,f);return {f,r,u,c:[0,.12,0],s:1.25}})()
 function toLight(p){const d=sub(p,LV.c);return [(dot(d,LV.r)/LV.s*.5+.5)*SM,(dot(d,LV.u)/LV.s*.5+.5)*SM,dot(d,LV.f)]}
 function raster(W,H,proj,tris,onPix){
  // tris → 화면 삼각형, 무게중심 보간. onPix(i, b0,b1,b2, tri, z)
  for(const tr of tris){
   const P=tr.slice(0,3).map(proj);if(P.some(p=>!p))continue
   const [a,b,c]=P,area=(b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0]);if(Math.abs(area)<1e-9)continue
   const x0=Math.max(0,Math.floor(Math.min(a[0],b[0],c[0]))),x1=Math.min(W-1,Math.ceil(Math.max(a[0],b[0],c[0])))
   const y0=Math.max(0,Math.floor(Math.min(a[1],b[1],c[1]))),y1=Math.min(H-1,Math.ceil(Math.max(a[1],b[1],c[1])))
   const inv=1/area
   for(let y=y0;y<=y1;y++){const py=y+.5
    for(let x=x0;x<=x1;x++){const px=x+.5
     let w0=((b[0]-px)*(c[1]-py)-(b[1]-py)*(c[0]-px))*inv,w1=((c[0]-px)*(a[1]-py)-(c[1]-py)*(a[0]-px))*inv,w2=1-w0-w1
     if(w0<0||w1<0||w2<0)continue
     onPix(y*W+x,w0,w1,w2,tr,P)
    }}
  }
 }
 let zb=null,col=null,BW=0,BH=0
 function draw(buf,w,h,t){
  const ss=o.ss,W=w*ss,H=h*ss
  if(!zb||BW!==W||BH!==H){zb=new Float32Array(W*H);col=new Float32Array(W*H*3);BW=W;BH=H}
  const tris=scene()
  // 1. 그림자 지도
  smap.fill(1e9)
  raster(SM,SM,toLight,tris.filter(t=>t[3]!=='floor'&&t[3]!=='plinth'),(i,b0,b1,b2,tr,P)=>{const z=P[0][2]*b0+P[1][2]*b1+P[2][2]*b2;if(z<smap[i])smap[i]=z})
  // 2. 카메라
  const C=lookAt(cam.eye,cam.at),fl=H/2/Math.tan(cam.fov*D/2)
  const proj=p=>{const d=sub(p,C.eye),z=dot(d,C.f);if(z<.05)return null;return [W/2+dot(d,C.r)/z*fl,H/2-dot(d,C.u)/z*fl,z]}
  zb.fill(1e9);col.fill(0)
  const dark=o.dark.map(x=>x/255),paper=o.paper.map(x=>x/255)
  const ALB={floor:[.04,.04,.04],plinth:[.085,.083,.08],servo:[.05,.05,.055],rod:[.5,.49,.46],leaf:paper}
  raster(W,H,proj,tris,(i,b0,b1,b2,tr,P)=>{
   // 원근 보정
   const iz=b0/P[0][2]+b1/P[1][2]+b2/P[2][2],z=1/iz
   if(z>=zb[i])return;zb[i]=z
   const q0=b0/P[0][2]*z,q1=b1/P[1][2]*z,q2=b2/P[2][2]*z
   const A=tr[0],B=tr[1],Cc=tr[2]
   const pos=[A[0]*q0+B[0]*q1+Cc[0]*q2,A[1]*q0+B[1]*q1+Cc[1]*q2,A[2]*q0+B[2]*q1+Cc[2]*q2]
   let n=norm(cross(sub(B,A),sub(Cc,A)))
   const toEye=norm(sub(C.eye,pos))
   if(dot(n,toEye)<0)n=[-n[0],-n[1],-n[2]]
   const mat=tr[3],alb=ALB[mat]
   // 그림자
   const lp=toLight(pos);let lit=1
   const sx=Math.floor(lp[0]),sy=Math.floor(lp[1])
   if(sx>=0&&sy>=0&&sx<SM&&sy<SM){let c=0;for(let j=-1;j<=1;j++)for(let k=-1;k<=1;k++){const xx=Math.min(SM-1,Math.max(0,sx+k)),yy=Math.min(SM-1,Math.max(0,sy+j));if(smap[yy*SM+xx]<lp[2]-.006)c++}lit=1-c/9*.82}
   // 스포트라이트: 받침 가운데로 둥글게
   const rr=Math.hypot(pos[0]/1.25,pos[2]/.75),spot=unit(1.25-rr)*(mat==='floor'?.55:1)
   const nd=dot(n,Ld)
   let L=.03+1.45*Math.max(0,nd)*lit*spot
   if(mat==='leaf')L+=.32*Math.max(0,-nd)*spot+.06   // 종이는 뒤에서 비친 빛이 조금 통과한다
   if(mat==='rod'){const hv=norm([Ld[0]+toEye[0],Ld[1]+toEye[1],Ld[2]+toEye[2]]);L+=.6*Math.pow(Math.max(0,dot(n,hv)),24)*lit}
   const j=i*3;col[j]=alb[0]*L;col[j+1]=alb[1]*L;col[j+2]=alb[2]*L
  })
  // 3. 내려 담기 (ss×ss 평균), 검은 바탕과 미색 사이
  const dim=o.dim,inv=1/(ss*ss)
  for(let y=0;y<h;y++)for(let x=0;x<w;x++){let r=0,gC=0,b=0
   for(let j=0;j<ss;j++)for(let k=0;k<ss;k++){const q=((y*ss+j)*W+x*ss+k)*3;r+=col[q];gC+=col[q+1];b+=col[q+2]}
   const i=(y*w+x)*4,tone=v=>{v=v*inv;v=v/(1+v*.35);return Math.pow(unit(v),1/2.2)}
   buf[i]=255*(dark[0]+(1-dark[0])*tone(r)*dim);buf[i+1]=255*(dark[1]+(1-dark[1])*tone(gC)*dim);buf[i+2]=255*(dark[2]+(1-dark[2])*tone(b)*dim);buf[i+3]=255}
 }
 function info(){return slots.map(s=>({slot:s.k,id:s.id,show:+(s.a*(1-s.v)).toFixed(2),split:+s.m.toFixed(2),water:+s.w.toFixed(2),frag:+s.frag.toFixed(2),here:s.data?.here??null,rssi:s.data?.rssi??null,
  angle:[Math.round(s.arms[0].th),Math.round(s.arms[1].th)],
  state:!s.id?'비어 있음':s.v>.5?'멈춤':s.hold>0?'끊김':s.w>.9?'쓸림':s.w>.05?'살살 부딪힘':s.a>.03?'부딪힘':'멀어짐'}))}
 return {feed,step,draw,info,events,slots,options:o}
}
const api={create,DEFAULT}
if(typeof module!=='undefined')module.exports=api;else g.NamoareMotor=api
})(typeof window!=='undefined'?window:globalThis)
