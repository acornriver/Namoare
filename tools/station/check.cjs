// node check.cjs : 데이터 형식과 무늬 상태가 기획 결정의 규칙대로 바뀌는지 확인한다. 화면 품질은 눈으로 본다.
const assert=require('node:assert/strict'),fs=require('fs'),vm=require('vm')
const sim=require('../../docs/station/sim.js'),St=require('../../docs/station/station.js'),M=require('../../docs/station/moire.js')
// 1. 페이지 스크립트 문법
new vm.Script(fs.readFileSync(__dirname+'/../../docs/station/index.html','utf8').split('<script>\n')[1].split('</script>')[0])
// 2. S 줄 왕복
const r=St.parse('S,12,1,-58,3,128,64,255,10,200,4,-61')
assert.deepEqual([r.id,r.active,r.rssi,r.count,r.station,r.here],[12,true,-58,3,4,-61]);assert(Math.abs(r.loss-1)<1e-9&&Math.abs(r.near-128/255)<1e-9)
assert.equal(St.parse('42,11,1,1,255,-55'),null)
// 3. 가상 리허설: D-Cave 비콘 4, A팀이 지나가는 동안 S 줄이 나오고 끊김(loss=1)이 섞인다
sim.layout(0);sim.reset()
let seen=new Set(),silent=0,maxHere=-200
for(let t=0;t<=330;t+=.1){const ls=St.lines(sim,sim.simulate(t,t*1000),3).map(St.parse);for(const x of ls){seen.add(x.id);if(x.loss>.99)silent++;maxHere=Math.max(maxHere,x.here)}}
assert(seen.has(11)&&seen.has(12)&&seen.has(13));assert(silent>0);assert(maxHere>-50)
console.log('비콘 4가 들은 관객',[...seen].join(','),'· 무음 보고',silent,'개 · 최강',maxHere,'dBm')
// 4. 무늬 상태
const m=M.create(),rep=(o)=>({id:11,active:true,rssi:-48,count:3,near:0,overlap:0,loss:0,fan:0,water:0,station:4,here:-55,...o})
let now=0;const run=(sec,o)=>{for(let k=0;k<sec*30;k++){now+=1/30;if(o)m.feed([rep(o)],now);m.step(1/30,now)}}
run(1);assert.equal(m.info()[0].state,'비어 있음')
run(3,{});let s=m.info()[0];assert.equal(s.id,11);assert(s.show>.8,'가까우면 진하게 '+s.show);assert(s.split<.2,'강하면 정렬')
run(3,{rssi:-66});assert(m.info()[0].split>.85,'약하면 어긋남')
run(.4,{loss:1});assert.equal(m.info()[0].state,'무음');assert(m.info()[0].show<.05,'무음이면 무늬 전체가 빔')
run(3,{loss:0,water:1});assert.equal(m.info()[0].state,'파도');assert(m.info()[0].show>.8)
run(1,{loss:.6,water:.8,near:1});assert.equal(m.info()[0].state,'조각')
run(6);assert.equal(m.info()[0].state,'비어 있음','떠나면 기본 상태로')
// 5. 그리기
const w=160,h=90,b=new Uint8ClampedArray(w*h*4);m.draw(b,w,h,now);assert(b.every(Number.isFinite))
console.log('통과')
