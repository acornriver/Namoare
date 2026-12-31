// 자동 생성: make-sim.cjs가 docs/live.html (c563bab)에서 떼어 냄. 직접 고치지 말고 live.html을 고친 뒤 다시 만든다.
(function(g){'use strict'
const $=id=>document.getElementById(id),pi=Math.PI,clamp=(v,l,h)=>Math.max(l,Math.min(h,v)),mix=(a,b,t)=>a+(b-a)*t,dist=(a,b)=>Math.hypot(a[0]-b[0],a[1]-b[1]),lerp=(a,b,t)=>a.map((x,i)=>mix(x,b[i],t))
let path,bs,L,walls,blocks,slab,room=0,free=false,person,heading=0
function layout(k){
 room=k;free=false
 let routes=[
 [[3,19],[3,11],[4,4],[12,4],[21,4],[21,12],[14,12],[11,16],[12,20]],
 [[3,19],[2,14],[2,6],[6,4.8],[12,4.8],[21,5],[22.9,14],[20,18],[12,20]],
 [[3,19],[3,10],[3,4],[11,4],[11,17],[20,17],[20,4],[20,19],[12,20]]]
 path=routes[k].map((p,i)=>({p,time:[0,46,110,184,258,335,410,486,560][i]}))
 path.push({p:[12,22],time:575},{p:[12,26],time:600},{p:[12,26],time:660})
 L=0;path.forEach((a,i)=>a.s=L+=i?dist(a.p,path[i-1].p):0)
 bs=[[2,18],[4,2],[21,2],[15,5],[23,13],[14,19],[1,11],[3,18,5.1]].map(([x,y,z=1.7])=>[x,y,z])
 blocks=[[[0,0],[24,0],[24,22],[0,22]]]
 walls=[];let add=(a,b,h=7,glass=false)=>walls.push({a,b,h,glass})
 add([0,0],[24,0]);add([24,0],[24,22]);add([24,22],[14,22]);add([14,22],[10,22],7,true);add([10,22],[0,22]);add([0,22],[0,0])
 function box(poly,h){blocks.push(poly);poly.forEach((a,i)=>add(a,poly[(i+1)%poly.length],h))}
 if(!k){box([[7,8],[10,8],[10,14],[7,14]],3);box([[15,7],[18,7],[18,9],[15,9]],2.8)}
 if(k===1){box([[5,0.2],[19,0.2],[19,2.5],[15,2.5],[14,3.5],[10,3.5],[9,2.5],[5,2.5]],.78)
 for(let i=0;i<7;i++)for(let j=0;j<12;j++){
 let pt=(r,a)=>[12+r*Math.sin(a),2+r*Math.cos(a)]
 let a=(j-6)*.13+.012,b=a+.108,r=6+i*1.2
 box([pt(r,a),pt(r,b),pt(r+.82,b),pt(r+.82,a)],.72+i*.13)
 }}
 if(k===2){add([7,7],[7,22],3.2);add([16,0],[16,14],3.2)}
 slab=[[0,0],[4.5,0],[4.5,22],[0,22]]
}
function at(key,n){let i=path.findIndex(a=>a[key]>=n);if(i<=0)return path[i===0?0:path.length-1];let a=path[i-1],b=path[i],f=(n-a[key])/(b[key]-a[key]);return {time:mix(a.time,b.time,f),p:lerp(a.p,b.p,f),s:mix(a.s,b.s,f)}}
const cross=(x,y,u,v)=>x*v-y*u
function cut(a,b,c,d){let x=b[0]-a[0],y=b[1]-a[1],u=d[0]-c[0],v=d[1]-c[1],m=cross(x,y,u,v);if(Math.abs(m)<1e-9)return -1;let i=c[0]-a[0],j=c[1]-a[1],t=cross(i,j,u,v)/m,q=cross(i,j,x,y)/m;return q>=0&&q<1&&t>0&&t<1?t:-1}
function inside([x,y],poly){let yes=false;poly.forEach(([u,v],i)=>{let [a,b]=poly[(i+1)%poly.length];if((v>y)!=(b>y)&&x<u+(y-v)*(a-u)/(b-v))yes=!yes});return yes}
let cfg={};const defaults={wall:10,glass:4,floor:16,limit:-63}
function radio(p,b){
 let w=0,g=0,f=0
 for(let face of walls){let t=cut(p,b,face.a,face.b);if(t<0)continue;let z=mix(1.6,b[2],t);if(z>face.h)continue;if(face.glass&&z<2.8){if(!cfg.open)g++}else w++}
 if(b[2]>3.5&&inside(lerp(p,b,1.9/(b[2]-1.6)),slab))f++
 let raw=-45-24*Math.log10(Math.max(1,Math.hypot(dist(p,b),b[2]-1.6)))
 return {raw,v:raw-(cfg.block?w*cfg.wall+g*cfg.glass+f*cfg.floor:0),w,g,f}
}
const sample=p=>bs.slice(0,cfg.n).map(b=>radio(p,b))
let time=510,gap=240,focusId=0,mode=2,playing=false,spread=1.1,offsets=Array(9).fill(0),cuts=new Set(),frames=[],liveRx=null,shared=0
cfg={...defaults,n:6,block:true,open:false}
const colors=['#cbf894','#ffb893','#96cbff'],pct=x=>Math.round(100*x)+'%',clock=t=>[Math.floor(t/60),Math.floor(t%60)].map(x=>String(x).padStart(2,'0')).join(':'),unit=x=>clamp(x,0,1)
// 결정안 시작값: 거리 m, 시간 초, 세기 dB. 실측 후 조정한다.
const rule={far:2,close:.8,silence:1.5,rise:4,back:3,margin:3}
let link=Array(9).fill(null),lines=new Map()
function place(i,age){
 let s=at('time',clamp(age,0,600)).s
 return at('s',clamp(s+((i%3-1)*spread+offsets[i])*Math.min(1,s/4,(L-s)/6,Math.abs(age-575)/15),age>=575?at('time',575).s:0,age<575?at('time',575).s:L)).p
}
// 같은 시각으로 돌아오면 같은 상태가 되도록 동선 전체의 연결 상태를 0.5초 간격으로 미리 구한다.
function connected(i,age){
 let key=[room,cfg.n,cfg.block,cfg.open,cfg.limit,spread,i%3,offsets[i]].join()
 if(!lines.has(key)){
 if(lines.size>40)lines.clear()
 let on=true,row=[]
 for(let k=0;k<=1200;k++){let v=Math.max(...sample(place(i,k/2)).map(o=>o.v));on=v>=cfg.limit+(on?0:rule.margin);row.push(on)}
 lines.set(key,row)
 }
 return lines.get(key)[clamp(Math.floor(age*2),0,1200)]
}
function follow(r,now){
 let old=link[r.i],best=r.rssi
 let on=r.rx?best>=cfg.limit+(old&&!old.on?rule.margin:0):!cuts.has(r.i)&&connected(r.i,r.age)
 if(!old)link[r.i]={on,at:-1e9,from:0,water:0}
 else if(old.on!==on)link[r.i]={on,at:now,from:old.water,water:old.water}
 return link[r.i]
}
function decide(r,d,now){
 let q=follow(r,now),e=(now-q.at)/1000,close=unit((rule.far-d)/(rule.far-rule.close))
 r.on=q.on
 if(!q.on){
 r.leaf=0;r.water=unit((e-rule.silence)/rule.rise);r.loss=e<rule.silence?1:0;r.glitch=1
 r.phase=e<rule.silence?'무음':'파도'
 }else{
 let k=unit(e/rule.back)
 r.leaf=k*(1-.35*close);r.water=mix(q.from,.9*close,k)
 r.loss=d<rule.close?.35+.5*unit((rule.close-d)/.5):0
 r.glitch=unit(.3*close+.7*r.loss);r.phase=k<1?'복귀':r.loss?'조각 누락':close?'겹침':'잎'
 }
 q.water=r.water;r.fan=.6*r.water
}
function simulate(t,now){
 let rows=Array.from({length:9},(_,i)=>{
 let team=Math.floor(i/3),age=t-team*gap,active=age>=0&&age<600,stage=age<0?0:age<575?1:age<600?2:age<660?3:4
 let p=place(i,age)
 let rx=liveRx?.id===i+11
 let vals=rx?bs.map((_,j)=>{let q=liveRx.data.get(j+1);return q&&now-q.time<900?q.r:-120}):sample(p).map(o=>o.v)
 if(cuts.has(i)||!active)vals=vals.map(()=>-120)
 let seen=vals.map((v,j)=>v>=(rx&&mode<2?-119:cfg.limit)?j:-1).filter(j=>j>=0)
 return {i,team,p,age,stage,active,rx,seen,rssi:Math.max(...vals),near:0,loss:0,fan:0,overlap:0,glitch:0,water:0,leaf:0,on:false,phase:''}
 })
 let sum=0
 for(let r of rows)if(!r.active)link[r.i]=null
 else{
 let d=Math.min(...rows.filter(x=>x!==r&&x.active).map(x=>dist(x.p,r.p)))
 r.near=unit(1-d/3.6)
 r.on=r.seen.length>0;r.overlap=unit((r.seen.length-1)/3);r.gap=d
 if(mode===2)decide(r,d,now)
 else if(!r.on){r.loss=1;r.glitch=1}
 else{
 let hit=.65*r.near+.35*r.overlap,weak=unit((-r.rssi-49)/27)
 r.loss=unit(weak*.53+(mode?.69*hit:.08*(1-hit)))
 r.water=mode?.22+.32*hit:.09+.86*hit
 r.leaf=1-.44*r.water;r.fan=unit(hit*(1-r.loss*.65));r.glitch=unit(.67*r.loss+.33*r.overlap)
 }
 sum+=r.glitch
 }
 shared=sum/9
 return rows
}

const api={layout,simulate,radio,place,decide,rule,cuts,link,
 get bs(){return bs},get path(){return path},get walls(){return walls},get cfg(){return cfg},get gap(){return gap},set gap(v){gap=v},get spread(){return spread},set spread(v){spread=v},
 reset(){link.fill(null);cuts.clear()}}
if(typeof module!=='undefined')module.exports=api;else g.NamoareSim=api
})(typeof window!=='undefined'?window:globalThis)
