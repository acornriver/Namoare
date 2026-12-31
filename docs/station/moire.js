// 거점 영상 시안: 세 사람의 무늬가 포개지는 모아레.
// 입력은 거점 보드가 넘기는 S 줄의 값뿐이다 (위치는 모른다). 브라우저와 node(render.cjs)가 같은 코드를 쓴다.
//
// 무엇이 무엇을 바꾸나 (시작값, 보고 고친다)
//  거점이 받은 세기 here      → 그 사람의 동심원이 얼마나 진한가. -88 dBm 0, -64 dBm 1
//  기기의 최강 비콘 세기 rssi → 무늬 중심이 얼마나 벌어지고 간격이 어긋나는가. -46 dBm 0, -66 dBm 1
//  loss ≥ 0.95 (끊김 직후 무음) → 그 사람의 무늬 전체가 사라진다
//  loss < 0.95 (아주 가까움)   → 무늬에서 조각(타일)이 0.1~0.3초씩 빠진다
//  water                      → 동심원이 파도처럼 일렁인다
//  near                       → 중심이 서로 당겨져 무늬가 포개진다
//  아무도 없음                → 거점 자신의 동심원 한 겹만 천천히 숨 쉰다 (기본 상태)
(function(g){'use strict'
const unit=x=>x<0?0:x>1?1:x,TAU=Math.PI*2
const ease=(cur,target,dt,tau)=>cur+(target-cur)*(1-Math.exp(-dt/Math.max(1e-3,tau)))
function hash(a,b,c,d){let h=(a*374761393+b*668265263+c*2246822519+d*3266489917)>>>0;h=Math.imul(h^(h>>>15),2246822519)>>>0;h=Math.imul(h^(h>>>13),3266489917)>>>0;return ((h^(h>>>16))>>>0)/4294967296}
const N=2048
function lineTable(n){const L=new Float32Array(N);for(let i=0;i<N;i++)L[i]=Math.pow(.5+.5*Math.cos(TAU*i/N),n);return L}
const K=N/TAU

const DEFAULT={hearFrom:-88,hearTo:-64,alignAt:-46,splitAt:-66,expire:.9,vanishAt:.95,slots:3,invert:true,sharp:8,pitch:40,ink:.78,light:.85,dark:[10,10,10],paper:[242,240,232],dim:1}

function create(opt={}){
 const o={...DEFAULT,...opt}
 const last=new Map(),LINE=lineTable(o.sharp)
 const slots=Array.from({length:o.slots},(_,k)=>({k,id:0,a:0,m:0,v:0,w:0,near:0,frag:0,data:null}))
 let mask=null,maskW=0,maskH=0
 function feed(list,now){for(const r of list)if(r)last.set(r.id,{r,at:now})}
 function step(dt,now){
  for(const [id,x] of last)if(now-x.at>o.expire)last.delete(id)
  const live=[...last.values()].map(x=>x.r).filter(r=>r.active&&r.here>o.hearFrom).sort((a,b)=>b.here-a.here)
  const ids=new Set(live.map(r=>r.id))
  for(const s of slots)if(s.id&&!ids.has(s.id)){s.data=null;if(s.a<.01){s.id=0}}
  for(const r of live){
   if(slots.some(s=>s.id===r.id))continue
   const free=slots.find(s=>!s.id)
   if(free){free.id=r.id;free.a=0}
  }
  for(const s of slots){
   const r=s.id?live.find(x=>x.id===s.id):null
   s.data=r||null
   const a=r?unit((r.here-o.hearFrom)/(o.hearTo-o.hearFrom)):0
   const m=r?unit((o.alignAt-r.rssi)/(o.alignAt-o.splitAt)):s.m
   const gone=r&&r.loss>=o.vanishAt?1:0
   s.a=ease(s.a,a,dt,.8)
   s.m=ease(s.m,m,dt,1.2)
   s.v=ease(s.v,gone,dt,gone?.06:.5)
   s.w=ease(s.w,r?r.water:0,dt,.25)
   s.near=ease(s.near,r?r.near:0,dt,.6)
   s.frag=r&&!gone?r.loss:0
  }
 }
 // buf: RGBA Uint8ClampedArray (w*h*4)
 function draw(buf,w,h,t){
  const cx=w/2,cy=h/2,P0=h/o.pitch,k0=TAU/P0
  const tile=Math.max(4,Math.round(h/22)),tw=Math.ceil(w/tile),th=Math.ceil(h/tile)
  if(!mask||maskW!==tw||maskH!==th){mask=new Uint8Array(tw*th*o.slots);maskW=tw;maskH=th}
  const ring=[]
  for(const s of slots){
   const c=o.ink*s.a*(1-s.v)
   if(c<.004)continue
   const th0=s.k*TAU/3+.04*t+.35*Math.sin(.07*t+s.k*1.7)
   const R=h*(.03+.34*s.m)*(1-.55*s.near)
   const pitch=P0*(1+.07*s.m*(s.k-1))
   const base=s.k
   if(s.frag>0){
    for(let y=0;y<th;y++)for(let x=0;x<tw;x++){
     const d=.1+.2*hash(x,y,base,7),c2=Math.floor((t+hash(x,y,base,9)*d)/d)
     mask[(base*th+y)*tw+x]=hash(x,y,base,c2&0xffff)<s.frag*.5?1:0
    }
   }
   ring.push({x:cx+R*Math.cos(th0),y:cy+R*Math.sin(th0),k:TAU/pitch,c,w:s.w,ph:s.k*2.1,frag:s.frag>0,base})
  }
  const c0=.3+.04*Math.sin(TAU*t/14)
  const kw=TAU/(h*.22),kv=TAU/(h*.37),wt=1.3*t,big=TAU*4096
  const dark=o.dark,light=o.paper.map((x,j)=>dark[j]+(x-dark[j])*o.light*o.dim)
  const vr=1/(.62*Math.hypot(cx,cy))
  let i=0
  for(let y=0;y<h;y++){
   const ty=Math.floor(y/tile)
   for(let x=0;x<w;x++,i+=4){
    let dx=x-cx,dy=y-cy,r=Math.sqrt(dx*dx+dy*dy)
    let T=1-c0*LINE[((r*k0+big)*K|0)&(N-1)]
    for(let j=0;j<ring.length;j++){
     const q=ring[j]
     if(q.frag&&mask[(q.base*th+ty)*tw+Math.floor(x/tile)])continue
     dx=x-q.x;dy=y-q.y;r=Math.sqrt(dx*dx+dy*dy)
     let ph=r*q.k
     if(q.w>.002)ph+=q.w*q.w*(2.6*Math.sin(r*kw-wt+q.ph)+1.2*Math.sin(y*kv+.8*t+q.ph))
     T*=1-q.c*LINE[((ph+big)*K|0)&(N-1)]
    }
    let v=o.invert?1-T:T
    const fall=unit(1.15-Math.hypot(x-cx,y-cy)*vr*.55)
    v*=fall
    buf[i]=dark[0]+(light[0]-dark[0])*v
    buf[i+1]=dark[1]+(light[1]-dark[1])*v
    buf[i+2]=dark[2]+(light[2]-dark[2])*v
    buf[i+3]=255
   }
  }
 }
 function info(){return slots.map(s=>({slot:s.k,id:s.id,show:+(s.a*(1-s.v)).toFixed(2),split:+s.m.toFixed(2),water:+s.w.toFixed(2),frag:+s.frag.toFixed(2),here:s.data?.here??null,rssi:s.data?.rssi??null,
  state:!s.id?'비어 있음':s.v>.5?'무음':s.frag>0?'조각':s.w>.85?'파도':s.w>.05?'일렁임':s.data?'보임':'멀어짐'}))}
 return {feed,step,draw,info,slots,options:o}
}
const api={create,DEFAULT}
if(typeof module!=='undefined')module.exports=api;else g.NamoareMoire=api
})(typeof window!=='undefined'?window:globalThis)
