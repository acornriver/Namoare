const assert=require('node:assert/strict'),fs=require('node:fs'),vm=require('node:vm'),udp=require('node:dgram'),{once}=require('node:events'),{names,start}=require('./osc.cjs')
const ui={},ctx=new Proxy({},{get:()=>()=>{}})
function el(id){return ui[id]??={value:({vol:8,speed:20})[id]||0,classList:{toggle(){}},append(b){ui[b.id]=b},getContext:()=>ctx}}
const js=fs.readFileSync(__dirname+'/../NAMOARE-Live.html','utf8').split('<script>')[1].split('</script>')[0]
const env={document:{getElementById:el,createElement:()=>({classList:{toggle(){}}})},location:{hostname:'127.0.0.1'},setInterval(){},performance,assert,console}
const frame=vm.runInNewContext(js+`
for(let k=0;k<3;k++){
 layout(k)
 for(let g of [120,180,240]){
 gap=g
 for(let t=0;t<=660+2*g;t+=5){
 frames=simulate(t,t*1000)
 assert.equal(vector().length,84);assert(vector().every(Number.isFinite))
 for(let r of frames){
 assert(r.loss>=0&&r.loss<=1&&r.fan>=0&&r.fan<=1)
 if(!r.active)assert.equal(r.fan+r.loss+r.water+r.glitch,0)
 }}
 seek(600);assert.equal(frames[0].stage,3)
 seek(660+g*2);assert.equal(shared,0)
 }}
layout(0);seek(510);assert.equal(frames.filter(x=>x.active).length,9)
cuts.add(0);render();assert.equal(frames[0].loss,1);cuts.clear()
// 결정안: 겹침, 조각 누락, 무음 뒤 파도, 복귀
link.fill(null);assert.equal(mode,2);assert.equal(cfg.limit,-63)
const near=(a,b)=>assert(Math.abs(a-b)<1e-6,a+' != '+b)
const probe=(d,now)=>{let r={i:0,rx:true,rssi:-50};decide(r,d,now);return r}
let x=probe(3,0);assert.equal(x.phase,'잎');near(x.leaf,1);near(x.water,0)
x=probe(1.4,0);assert.equal(x.phase,'겹침');near(x.water,.45);assert.equal(x.loss,0)
x=probe(.5,0);assert.equal(x.phase,'조각 누락');assert(x.loss>0&&x.loss<1);probe(3,0)
const signal=(rssi,now)=>{let r={i:0,rx:true,rssi};decide(r,3,now);return r}
assert(signal(-62,0).on);x=signal(-64,1000);assert.equal(x.phase,'무음');near(x.leaf+x.water+x.fan,0)
assert.equal(signal(-64,2400).phase,'무음');x=signal(-64,4500);assert.equal(x.phase,'파도');near(x.water,.5);near(signal(-64,6500).water,1)
assert.equal(signal(-61,7000).on,false);x=signal(-60,8000);assert(x.on);near(x.water,1);near(x.leaf,0)
x=signal(-60,9500);assert.equal(x.phase,'복귀');near(x.water,.5);near(x.leaf,.5);near(signal(-60,11000).leaf,1)
link.fill(null)
for(let k=0;k<3;k++){layout(k);let off=0;for(let t=0;t<575;t+=.5)off+=!connected(1,t);let share=off/1150;assert(share>.05&&share<.5);console.log('room',k,'cut',Math.round(share*100)+'%')}
layout(0);link.fill(null)
liveRx={id:null,data:new Map()};receive('42,11,1,1,255,-55',100)
assert.equal(simulate(510,999)[0].rssi,-55);assert.equal(simulate(510,1000)[0].seen.length,0)
receive('43,11,12,0,0,-70',1001);assert.equal(simulate(510,1001)[0].seen.length,0)
liveRx=null;cfg.limit=-72;spread=.45;mode=0;render();let a=frames[0];mode=1;render();assert(frames[0].loss>a.loss);assert(frames[0].water<a.water)
console.log('A/B',a.loss,frames[0].loss)
let level
ctx={sampleRate:44100,currentTime:0,createBuffer:(channels,n)=>({getChannelData:()=>new Float32Array(n)})}
for(let i=0;i<2;i++)effect(i)
master={gain:{setTargetAtTime:v=>level=v}}
gains=[0,1].map(()=>({gain:{setTargetAtTime(){}}}));listening=true
audio(frames[0]);assert(level>=0&&level<=.08)
mode=2;link.fill(null);audio(simulate(600,0)[0]);assert.equal(level,0)
vector()
`,env)
;(async()=>{
 const rx=udp.createSocket('udp4');rx.bind(0,'127.0.0.1');await once(rx,'listening')
 const srv=start(rx.address().port,false)
 try{
 await once(srv,'listening')
 let origin='http://127.0.0.1:'+srv.address().port,packets=[]
 rx.on('message',b=>{assert.equal(b.length%4,0);assert.equal(b.toString('ascii',b.length-8,b.length-6),',f');packets.push([b.toString('ascii',0,b.indexOf(0)),b.readFloatBE(b.length-4)])})
 assert.equal((await fetch(origin)).status,200)
 assert.equal((await fetch(origin+'/frame',{method:'POST'})).status,403)
 let r=await fetch(origin+'/frame',{method:'POST',headers:{origin,'Content-Type':'application/json'},body:JSON.stringify(frame)})
 assert.equal(r.status,204)
 await new Promise(done=>setTimeout(done,1250))
 assert.equal(packets.length,168)
 for(let i=0;i<84;i++){assert.equal(packets[i][0],names[i]);assert(Math.abs(packets[i][1]-frame[i])<.0001);assert.equal(packets[84+i][1],names[i].endsWith('rssi')?-120:0)}
 console.log('PASS 3 rooms, 9 listeners, USB timeout, OSC 84 float channels + reset')
 }finally{rx.close();srv.close()}
})().catch(e=>{console.error(e);process.exitCode=1})
