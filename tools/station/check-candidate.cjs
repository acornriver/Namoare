// node check-candidate.cjs : 픽셀(02)·모터(03) 시안이 기획 결정의 규칙대로 상태를 바꾸는지, 페이지가 가짜 화면에서 돌아가는지 확인한다.
// 화면 품질은 눈으로 본다.
const assert=require('node:assert/strict'),fs=require('fs'),vm=require('vm'),path=require('path')
const DOCS=path.join(__dirname,'../../docs/station')
const P=require(DOCS+'/pixel.js'),M=require(DOCS+'/motor.js')
const rep=o=>({id:11,active:true,rssi:-48,count:3,near:0,overlap:0,loss:0,fan:0,water:0,station:4,here:-55,...o})
function runner(m){let now=0;return (sec,o)=>{for(let k=0;k<sec*30;k++){now+=1/30;if(o)m.feed([rep(o)],now);m.step(1/30,now)}return now}}

// 픽셀
{const m=P.create(),run=runner(m)
 run(1);assert.equal(m.info()[0].state,'비어 있음')
 run(3,{});let s=m.info()[0];assert.equal(s.id,11);assert(s.show>.8,'가까우면 빛이 고임 '+s.show)
 run(3,{rssi:-66});assert(m.info()[0].split>.85,'약하면 부서짐')
 run(.4,{loss:1});assert.equal(m.info()[0].state,'무음');assert(m.info()[0].show<.05,'무음이면 그 자리가 빔')
 run(1.2,{loss:1});run(2.5,{loss:0,water:1});s=m.info()[0];assert.equal(s.state,'틈이 번짐');assert(s.spread>.5,'끊김 뒤 틈이 번짐 '+s.spread)
 run(8,{loss:0,water:1});assert(m.info()[0].spread<.1,'번짐은 잦아든다')
 run(1,{loss:.6,water:.8,near:1});assert.equal(m.info()[0].state,'조각')
 const now=run(12);assert.equal(m.info()[0].state,'비어 있음','떠나면 기본 상태로')
 const w=160,h=90,b=new Uint8ClampedArray(w*h*4);m.draw(b,w,h,now);assert(b.every(Number.isFinite))
 console.log('픽셀 상태 통과')}

// 모터
{const m=M.create(),run=runner(m),D=M.DEFAULT
 run(1);let s=m.info()[0];assert.equal(s.state,'비어 있음');assert.deepEqual(s.angle,[D.rest,D.rest],'기본 상태는 벌린 채')
 m.events();run(6,{});let hits=m.events().filter(e=>e.k===0).length
 assert(hits>=8,'가까우면 자주 부딪힘 '+hits)
 run(2,{here:-84});m.events();run(6,{here:-84});const far=m.events().filter(e=>e.k===0).length
 assert(far<hits/2,'멀면 드물게 '+far+' < '+hits)
 run(3,{});const before=m.slots[0].arms.map(a=>a.th)
 run(.3,{loss:1});const a1=m.slots[0].arms.map(a=>a.th);run(1,{loss:1});const a2=m.slots[0].arms.map(a=>a.th)
 assert.equal(m.info()[0].state,'멈춤');assert.deepEqual(a1,a2,'끊기면 그 자리에서 멈춤');m.events()
 run(1,{loss:1});assert.equal(m.events().length,0,'멈춘 동안 부딪힘 없음')
 run(4,{loss:0,water:1});assert.equal(m.info()[0].state,'쓸림')
 const v=Math.max(...m.slots[0].arms.map(a=>Math.abs(a.vel)));assert(v<80,'파도 때는 천천히 '+v.toFixed(0))
 run(14);s=m.info()[0];assert.equal(s.state,'비어 있음');assert(Math.abs(s.angle[0]-D.rest)<=1,'떠나면 벌린 자리로 '+s.angle)
 const w=160,h=90,b=new Uint8ClampedArray(w*h*4);m.draw(b,w,h,1);assert(b.every(Number.isFinite))
 void before
 console.log('모터 상태 통과')}

// 페이지: 가짜 DOM에서 스크립트를 몇 프레임 돌린다
for(const [page,glob] of [['pixel.html','NamoarePixel'],['motor.html','NamoareMotor']]){
 const html=fs.readFileSync(path.join(DOCS,page),'utf8')
 const el=()=>({value:'0',textContent:'',innerHTML:'',classList:{add(){},remove(){},toggle(){}},width:0,height:0,
  getContext:()=>({createImageData:(w,h)=>({data:new Uint8ClampedArray(w*h*4)}),putImageData(){}}),requestFullscreen(){}})
 const els={}
 const doc={getElementById:id=>{if(!els[id]){els[id]=el();if(id==='res')els[id].value=html.includes('value="360" selected')?'360':'720';if(id==='spread')els[id].value='1.1';if(id==='speed')els[id].value='1';if(id==='station')els[id].value='3'}return els[id]}}
 let frames=0,queue=[]
 const ctx={document:doc,navigator:{},performance:{now:()=>frames*33},console,Math,Set,Map,Array,Number,String,JSON,Uint8ClampedArray,Float32Array,Uint8Array,
  requestAnimationFrame:f=>queue.push(f),setInterval:()=>0,AudioContext:function(){}}
 ctx.window=ctx;vm.createContext(ctx)
 for(const src of html.match(/<script src="([^"]+)"><\/script>/g).map(s=>s.match(/src="([^"]+)"/)[1]))vm.runInContext(fs.readFileSync(path.join(DOCS,src),'utf8'),ctx)
 vm.runInContext(html.split('<script>\n')[1].split('</script>')[0],ctx)
 assert(ctx[glob],glob)
 for(let i=0;i<20&&queue.length;i++){frames++;const f=queue.shift();f(frames*33)}
 assert(els.lines.textContent.length>0);console.log(page,'가짜 화면에서 20프레임 통과')
}
console.log('통과')
