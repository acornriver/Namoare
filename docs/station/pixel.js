// 거점 영상 시안 02: 잎 사이의 빛이 픽셀로 부서지는 영상.
// 입력은 거점 보드가 넘기는 S 줄의 값뿐이다 (위치는 모른다). 모아레 시안(moire.js)과 같은 feed/step/draw/info 모양이라
// 페이지와 영상(tools/station/render-candidate.cjs)이 같은 코드를 쓴다.
//
// 무엇이 무엇을 바꾸나 (시작값, 보고 고친다)
//  아무도 없음                → 굵은 픽셀로 된 어두운 잎 그늘이 천천히 흔들린다 (기본 상태)
//  거점이 받은 세기 here      → 그 사람 자리에 빛이 고이고, 픽셀이 잘게 나뉘어 잎이 또렷해진다. -88 dBm 0, -64 dBm 1
//  기기의 최강 비콘 세기 rssi → 약할수록 그 자리의 픽셀이 제자리에서 밀려나고 줄이 어긋난다 (부서짐). -46 dBm 0, -66 dBm 1
//  loss ≥ 0.95 (끊김 직후 무음) → 그 사람 자리의 픽셀이 0.1초 안에 통째로 빠진다
//  끊김 뒤 water (파도)       → 빠진 틈이 고리 모양으로 화면 끝까지 번져 나가고, 가운데부터 다시 채워진다
//  loss < 0.95 (아주 가까움)   → 흩어진 픽셀이 0.1~0.3초씩 빠진다
//  water 0.45~0.9 (겹침)      → 빛이 잔물결처럼 일렁인다
(function(g){'use strict'
const unit=x=>x<0?0:x>1?1:x,TAU=Math.PI*2
const ease=(cur,target,dt,tau)=>cur+(target-cur)*(1-Math.exp(-dt/Math.max(1e-3,tau)))
function hash(a,b,c,d){let h=(a*374761393+b*668265263+c*2246822519+d*3266489917)>>>0;h=Math.imul(h^(h>>>15),2246822519)>>>0;h=Math.imul(h^(h>>>13),3266489917)>>>0;return ((h^(h>>>16))>>>0)/4294967296}
function rnd(seed){let s=seed>>>0;return()=>{s=(s+0x6D2B79F5)>>>0;let x=Math.imul(s^(s>>>15),1|s);x^=x+Math.imul(x^(x>>>7),61|x);return((x^(x>>>14))>>>0)/4294967296}}

const DEFAULT={hearFrom:-88,hearTo:-64,alignAt:-46,splitAt:-66,expire:.9,vanishAt:.95,slots:3,
 cells:36,      // 화면 높이를 굵은 픽셀 몇 줄로 나누나
 levels:6,      // 빛 밝기 단계 수
 idle:.55,      // 기본 상태의 밝기
 waveSpeed:.3,  // 틈이 번지는 빠르기 (화면 높이/초)
 dark:[10,10,10],paper:[242,240,232],dim:1}
// 세 자리의 중심 (화면 비율). 거점은 위치를 모르므로 자리는 들어온 순서로 고정된다.
const SEATS=[[.3,.42],[.7,.36],[.52,.72]]

function create(opt={}){
 const o={...DEFAULT,...opt}
 const last=new Map()
 const slots=Array.from({length:o.slots},(_,k)=>({k,id:0,a:0,m:0,v:0,w:0,near:0,frag:0,cutAt:-99,cutW:0,data:null}))
 // 잎: 세 겹. 멀수록 작고 옅다.
 const R=rnd(20261231),leaves=[]
 const LAYERS=[{n:150,size:.08,op:.55,sway:.8},{n:95,size:.12,op:.8,sway:1},{n:48,size:.19,op:.96,sway:1.25}]
 LAYERS.forEach((L,li)=>{for(let i=0;i<L.n;i++){
  const bx=R()*1.9-.15,by=R()*1.15-.08
  leaves.push({li,x:bx,y:by,len:L.size*(.7+.6*R()),wid:.36+.16*R(),ang:R()*TAU,ph:R()*TAU,f:.11+.09*R(),amp:.08+.1*R(),op:L.op,sway:L.sway})
 }})
 let F=null,FW=0,FH=0   // 고운 격자(굵은 픽셀의 2배)의 빛
 function feed(list,now){for(const r of list)if(r)last.set(r.id,{r,at:now})}
 function step(dt,now){
  for(const [id,x] of last)if(now-x.at>o.expire)last.delete(id)
  const live=[...last.values()].map(x=>x.r).filter(r=>r.active&&r.here>o.hearFrom).sort((a,b)=>b.here-a.here)
  const ids=new Set(live.map(r=>r.id))
  for(const s of slots)if(s.id&&!ids.has(s.id)){s.data=null;if(s.a<.01&&now-s.cutAt>8){s.id=0}}
  for(const r of live){
   if(slots.some(s=>s.id===r.id))continue
   const free=slots.find(s=>!s.id)
   if(free){free.id=r.id;free.a=0;free.cutAt=-99}
  }
  for(const s of slots){
   const r=s.id?live.find(x=>x.id===s.id):null
   s.data=r||null
   const a=r?unit((r.here-o.hearFrom)/(o.hearTo-o.hearFrom)):0
   const m=r?unit((o.alignAt-r.rssi)/(o.alignAt-o.splitAt)):s.m
   const gone=r&&r.loss>=o.vanishAt?1:0
   if(gone&&s.v<.5&&now-s.cutAt>2)s.cutAt=now          // 끊긴 순간
   s.a=ease(s.a,a,dt,.8)
   s.m=ease(s.m,m,dt,1.2)
   s.v=ease(s.v,gone,dt,gone?.06:.5)
   s.w=ease(s.w,r?r.water:0,dt,.25)
   s.near=ease(s.near,r?r.near:0,dt,.6)
   s.frag=r&&!gone?r.loss:0
   // 끊김 뒤 번지는 틈의 세기: 무음(1.5초) 동안은 가운데 틈, 그 뒤 7.5초에 걸쳐 잦아든다
   const since=now-s.cutAt
   const env=since<1.5?s.v:since<9?1-Math.pow((since-1.5)/7.5,2):0
   s.cutW=ease(s.cutW,s.id?env:0,dt,.15)
  }
 }
 function light(t,fw,fh){
  // 하늘빛(배경)에 잎 세 겹이 그늘을 드리운다
  if(!F||FW!==fw||FH!==fh){F=new Float32Array(fw*fh);FW=fw;FH=fh}
  for(let y=0;y<fh;y++){const yy=y/fh;for(let x=0;x<fw;x++){const xx=x/fh
   // 하늘의 밝기 얼룩이 천천히 흘러간다
   F[y*fw+x]=.72+.18*Math.sin(xx*3.1+.05*t)*Math.sin(yy*2.3-.04*t+1.3)+.1*Math.sin((xx+yy)*7.7+.21*t)}}
  const gust=.6+.4*Math.sin(.083*t)+.25*Math.sin(.31*t+1)
  for(const L of leaves){
   const sw=L.amp*L.sway*(Math.sin(TAU*L.f*t+L.ph)*gust+.35*Math.sin(TAU*L.f*2.3*t+L.ph*2))
   const ang=L.ang+sw,c=Math.cos(ang),s=Math.sin(ang)
   const drift=.012*L.sway*Math.sin(.17*t+L.ph)
   const ax=(L.x+drift)*fh,ay=L.y*fh   // 줄기 끝 (고운 격자 좌표)
   const len=L.len*fh,half=len*L.wid*.5
   const ex=ax+c*len,ey=ay+s*len
   const x0=Math.max(0,Math.floor(Math.min(ax,ex)-half)),x1=Math.min(fw-1,Math.ceil(Math.max(ax,ex)+half))
   const y0=Math.max(0,Math.floor(Math.min(ay,ey)-half)),y1=Math.min(fh-1,Math.ceil(Math.max(ay,ey)+half))
   for(let y=y0;y<=y1;y++)for(let x=x0;x<=x1;x++){
    const dx=x+.5-ax,dy=y+.5-ay,u=(dx*c+dy*s)/len,v=(-dx*s+dy*c)
    if(u<=0||u>=1)continue
    const hw=half*Math.pow(Math.sin(Math.PI*Math.pow(u,.85)),.9)
    if(Math.abs(v)<hw){const vein=Math.abs(v)<hw*.12?.75:1;F[y*fw+x]*=1-L.op*vein}
   }
  }
 }
 // buf: RGBA Uint8ClampedArray (w*h*4)
 function draw(buf,w,h,t){
  const cs=Math.max(4,Math.round(h/o.cells)),gw=Math.ceil(w/cs),gh=Math.ceil(h/cs)
  const fw=gw*2,fh=gh*2
  light(t,fw,fh)
  const dark=o.dark,paper=o.paper,lv=o.levels-1
  const seat=slots.map(s=>({s,x:SEATS[s.k][0]*w,y:SEATS[s.k][1]*h,R:h*.36}))
  const sumA=slots.reduce((q,s)=>q+s.a*(1-s.v),0)
  const base=o.idle+.12*Math.min(1.5,sumA)
  buf.fill(0)
  for(let i=0;i<buf.length;i+=4){buf[i]=dark[0];buf[i+1]=dark[1];buf[i+2]=dark[2];buf[i+3]=255}
  const tick=Math.floor(t*10)
  function block(px,py,size,fx,fy,shift){
   // fx,fy: 고운 격자 좌표 (빛을 어디서 읽나)
   let gain=base,miss=0,jit=0,ripple=0,crest=0
   const cx=px+size/2,cy=py+size/2
   for(const q of seat){const s=q.s;if(!s.id&&s.cutW<.01)continue
    const d=Math.hypot(cx-q.x,cy-q.y)/h,fall=Math.exp(-(d*d)/(.34*.34))
    gain+=1.3*s.a*(1-s.v)*fall
    jit=Math.max(jit,s.m*s.a*fall)
    if(s.w>.02)ripple+=s.w*s.w*fall*Math.sin(d*38-2.6*t+s.k*2)
    // 끊김: 가운데 틈 + 번지는 고리
    if(s.v>.02&&d<.2+.06*hash(px,py,s.k,3))miss=Math.max(miss,s.v)
    if(s.cutW>.01){const since=t-s.cutAt
     // 틈의 바깥 끝이 번져 나가고, 안쪽은 뒤따라 다시 채워진다 (두 겹)
     for(let n=0;n<2;n++){const front=.2+o.waveSpeed*Math.max(0,since-1.5-n*1.6),trail=.07+.05*Math.min(1,Math.max(0,since-1.5)/2)
      if(n&&since<3.1)continue
      const e=d>front?Math.exp(-Math.pow((d-front)/.025,2)):unit(1-(front-d)/trail)
      miss=Math.max(miss,s.cutW*e*(n?.7:1))
      if(since>1.5)crest=Math.max(crest,s.cutW*(n?.6:1)*Math.exp(-Math.pow((d-front-.045)/.03,2)))}}
    // 조각 누락
    if(s.frag>0&&fall>.15){const dd=.1+.2*hash(px,py,s.k,7),c2=Math.floor((t+hash(px,py,s.k,9)*dd)/dd)
     if(hash(px,py,s.k,c2&0xffff)<s.frag*.55*fall)miss=1}
   }
   if(miss>0&&hash(px,py,tick>>1,11)<miss)return
   gain+=1.6*crest   // 번지는 틈의 바깥 끝은 물마루처럼 밝다
   // 부서짐: 빛을 엉뚱한 자리에서 읽는다
   let sx=fx,sy=fy
   if(jit>.05){const hj=hash(px,py,tick>>2,5);if(hj<jit*.7){sx+=Math.round((hash(px,py,tick,6)-.5)*10*jit);sy+=Math.round((hash(px,py,tick,8)-.5)*4*jit)}}
   sx=Math.min(fw-1,Math.max(0,sx+shift));sy=Math.min(fh-1,Math.max(0,sy))
   let v=Math.pow(F[sy*fw+sx],2.1)*gain*(1+.35*ripple)
   v=Math.round(unit(v)*lv)/lv*o.dim
   if(v<=0)return
   const r=dark[0]+(paper[0]-dark[0])*v,gC=dark[1]+(paper[1]-dark[1])*v,b=dark[2]+(paper[2]-dark[2])*v
   const gap=size>=8?1:0
   for(let y=py;y<Math.min(h,py+size-gap);y++){let i=(y*w+px)*4
    for(let x=px;x<Math.min(w,px+size-gap);x++,i+=4){buf[i]=r;buf[i+1]=gC;buf[i+2]=b}}
  }
  for(let gy=0;gy<gh;gy++){
   // 줄 어긋남: 신호가 약한 사람이 있으면 몇 줄이 옆으로 밀린다
   let shift=0
   for(const q of seat){const s=q.s;if(!s.id)continue
    const dy=Math.abs((gy+.5)*cs-q.y)/h
    if(dy<.3&&s.m*s.a>.25&&hash(gy,s.k,tick>>1,13)<.12*s.m*s.a)shift=Math.round((hash(gy,s.k,tick,14)-.5)*16*s.m)}
   for(let gx=0;gx<gw;gx++){
    const px=gx*cs,py=gy*cs,cx=px+cs/2,cy=py+cs/2
    let focus=0
    for(const q of seat){const s=q.s;if(!s.id)continue;const d=Math.hypot(cx-q.x,cy-q.y)/h;focus=Math.max(focus,s.a*(1-s.v)*Math.exp(-(d*d)/(.22*.22)))}
    if(focus>.45){const hs=cs/2
     for(let j=0;j<2;j++)for(let i=0;i<2;i++)block(px+i*hs,py+j*hs,hs,gx*2+i,gy*2+j,shift)}
    else block(px,py,cs,gx*2,gy*2,shift)
   }
  }
 }
 function info(){return slots.map(s=>({slot:s.k,id:s.id,show:+(s.a*(1-s.v)).toFixed(2),split:+s.m.toFixed(2),water:+s.w.toFixed(2),frag:+s.frag.toFixed(2),spread:+s.cutW.toFixed(2),here:s.data?.here??null,rssi:s.data?.rssi??null,
  state:!s.id?'비어 있음':s.v>.5?'무음':s.frag>0?'조각':s.cutW>.15&&s.w>.5?'틈이 번짐':s.w>.85?'파도':s.w>.05?'일렁임':s.data?'보임':'멀어짐'}))}
 return {feed,step,draw,info,slots,options:o}
}
const api={create,DEFAULT}
if(typeof module!=='undefined')module.exports=api;else g.NamoarePixel=api
})(typeof window!=='undefined'?window:globalThis)
