// 거점 시안 02(픽셀 잎)·03(모터 장치)을 가상 리허설 데이터로 영상으로 굽는다. 모아레(render.cjs)와 같은 구간·같은 데이터를 쓴다.
//   node render-candidate.cjs pixel plain    → out/pixel.mp4      관객이 보는 화면 그대로 (소리 없음)
//   node render-candidate.cjs pixel explain  → out/pixel-explain-video.mp4 + .ass + -timeline.json (설명 영상 재료)
//   node render-candidate.cjs motor ...      → 같은 방식, 모터 장치 시뮬레이션
//   --still 150,205  → 그 sim 시각의 한 장면만 out/<look>-<t>.png 로 (확인용)
// 옵션: --w 1280  --station 4  --room 0
const fs=require('fs'),path=require('path'),{spawn}=require('child_process')
const sim=require('../../docs/station/sim.js'),station=require('../../docs/station/station.js')
const argv=process.argv.slice(2),opt=(k,d)=>{const i=argv.indexOf('--'+k);return i>=0?argv[i+1]:d}
const look=argv[0]==='motor'?'motor':'pixel',kind=argv[1]==='explain'?'explain':'plain'
const Look=require('../../docs/station/'+look+'.js'),TEXT=require('./captions.cjs')[look]
const stills=opt('still','')?opt('still').split(',').map(Number):null
const OUT=path.join(__dirname,'out');fs.mkdirSync(OUT,{recursive:true})
const W=+opt('w',1280),H=Math.round(W*9/16),FPS=30
const st=+opt('station',4)-1,room=+opt('room',0)

// 영상에 쓰는 구간. sim 시각(초)으로 적는다. 0~1분은 아직 아무도 비콘 4에 닿지 않는다.
const WINDOWS=kind==='plain'
 ?[{a:30,b:36,part:'idle'},{a:140,b:230,part:'pass'},{a:300,b:322,part:'leave'}]
 :[{a:24,b:30,dim:.35,part:'title'},{a:30,b:44,dim:.55,part:'idea'},{a:44,b:54,dim:.55,part:'rules'},
   {a:140,b:230,map:1,part:'pass'},{a:300,b:322,map:1,part:'leave'},{a:330,b:338,dim:.4,part:'end'}]
// 팀 안 간격(m). 리허설 기본 1.1 m에서는 0.8 m 미만이 생기지 않으므로 비콘 4 옆에서 잠깐 0.55 m로 좁힌다.
const spreadAt=t=>t<196?1.1:t<200?1.1-.55*(t-196)/4:t<212?.55:t<217?.55+.55*(t-212)/5:1.1
const phase=x=>x.loss>=.95?'무음':x.loss>0?'조각 누락':x.water>.92?'파도':x.water>.02?'겹침':'잎'
const ev=TEXT&&TEXT.event

sim.layout(room);sim.reset()
// 설명 영상에서는 오른쪽 위 평면도와 겹치지 않게 장치를 화면 아래쪽으로 내린다 (카메라를 위로 같은 거리만큼 옮김)
const m=Look.create(look==='motor'?{ss:+opt('ss',2),...(kind==='explain'?{cam:{eye:[.16,.6,2.0],at:[0,.35,0],fov:28}}:{})}:{})
const buf=new Uint8ClampedArray(W*H*4)
let rows=[],reports=[]
function* run(){
 let next=0
 const end=stills?Math.max(...stills)+.01:Math.max(...WINDOWS.map(w=>w.b))
 for(let f=0;;f++){
  const t=f/FPS;if(t>end)break
  if(t>=next-1e-9){
   sim.spread=spreadAt(t)
   rows=sim.simulate(t,t*1000)
   reports=station.lines(sim,rows,st).map(station.parse)
   m.feed(reports,t);next+=.1
  }
  m.step(1/FPS,t)
  if(stills){const k=stills.findIndex(x=>Math.abs(x-t)<.5/FPS);if(k>=0)yield {t,w:{part:'still',dim:1}};continue}
  const w=WINDOWS.find(w=>t>=w.a&&t<w.b)
  if(w)yield {t,w}
 }
}

// 자막 뒤를 어둡게: 밝은 픽셀·잎 위에서도 회색 글자가 읽히도록 왼쪽 위·왼쪽 아래를 부드럽게 눌러 준다
function shade(a){for(let y=0;y<H;y++){const top=Math.min(1,Math.max(0,(H*.17-y)/(H*.06))),bot=Math.min(1,Math.max(0,(y-H*.74)/(H*.06)));const v=Math.min(1,Math.max(top,bot));if(v<=0)continue
 for(let x=0;x<W*.6;x++){const e=Math.min(1,(W*.6-x)/(W*.18))*v*.8*a;const i=(y*W+x)*4;for(let k=0;k<3;k++)buf[i+k]+=(10-buf[i+k])*e}}}
// 작은 평면도 (오른쪽 위). 방 24 × 22 m.
function px(x,y,c,a=1){x|=0;y|=0;if(x<0||y<0||x>=W||y>=H)return;const i=(y*W+x)*4;for(let k=0;k<3;k++)buf[i+k]+=(c[k]-buf[i+k])*a}
function line(x0,y0,x1,y1,c,a){const n=Math.ceil(Math.hypot(x1-x0,y1-y0));for(let i=0;i<=n;i++)px(x0+(x1-x0)*i/n,y0+(y1-y0)*i/n,c,a)}
function disc(x,y,r,c,a=1,hollow=false){for(let j=-r-2;j<=r+2;j++)for(let i=-r-2;i<=r+2;i++){const d=Math.hypot(i,j);const e=hollow?Math.max(0,1-Math.abs(d-r)/1.1):Math.max(0,Math.min(1,r+.5-d));if(e>0)px(x+i,y+j,c,a*e)}}
const MAP={s:Math.round(H/60)}
MAP.x=W-Math.round(W*.035)-24*MAP.s;MAP.y=Math.round(H*.06)
function drawMap(t,a){
 const {s,x:ox,y:oy}=MAP,P=p=>[ox+p[0]*s,oy+p[1]*s],ink=[242,240,232]
 for(let y=oy-10;y<oy+22*s+10;y++)for(let x=ox-10;x<ox+24*s+10;x++)px(x,y,[10,10,10],.8*a)
 for(const w of sim.walls){const p=P(w.a),q=P(w.b);line(p[0],p[1],q[0],q[1],ink,(w.glass?.25:.45)*a)}
 for(let i=1;i<sim.path.length;i++){if(sim.path[i].time>575)break;const p=P(sim.path[i-1].p),q=P(sim.path[i].p);line(p[0],p[1],q[0],q[1],ink,.14*a)}
 sim.bs.slice(0,sim.cfg.n).forEach((b,i)=>{const [x,y]=P(b);if(i===st){disc(x,y,Math.round(s*.9),ink,.9*a,true);disc(x,y,2,ink,a)}else for(let j=-2;j<=2;j++)for(let k=-2;k<=2;k++)px(x+j,y+k,ink,.5*a)})
 for(const r of rows){if(!r.active)continue;const [x,y]=P(r.p);const rep=reports.find(q=>q.id===11+r.i)
  if(!rep){disc(x,y,3,ink,.3*a);continue}
  const ph=phase(rep);if(ph==='무음')disc(x,y,4,ink,.7*a,true);else{disc(x,y,4,ink,a);if(ph==='파도'||ph==='겹침')disc(x,y,Math.round(7+2*Math.sin(t*3)),ink,.35*a,true)}}
}

// 자막 (ASS). 작은 회색 메타 줄과 큰 흰 제목.
const caps=[],timeline=[]
const ts=x=>{const mi=Math.floor(x/60),se=(x%60).toFixed(2).padStart(5,'0');return '0:'+String(mi).padStart(2,'0')+':'+se}
const mmss=t=>String(Math.floor(t/60)).padStart(2,'0')+':'+String(Math.floor(t%60)).padStart(2,'0')
const cap=(a,b,style,text,fade=true)=>caps.push({a,b,style,text,fade})

function ffmpeg(args){return spawn('ffmpeg',['-loglevel','error','-y','-f','rawvideo','-pix_fmt','rgba','-s',W+'x'+H,'-r',String(FPS),'-i','-',...args],{stdio:['pipe','inherit','inherit']})}
const file=stills?path.join(OUT,look+'-%03d.png'):path.join(OUT,kind==='plain'?look+'.mp4':look+'-explain-video.mp4')
const p=stills?ffmpeg(['-start_number','0',file]):ffmpeg(['-c:v','libx264','-pix_fmt','yuv420p','-crf','20','-preset','medium','-movflags','+faststart',file])
let n=0,t0=Date.now(),lastPart='',partStart=0,prevPh=new Map(),events=[]
;(async()=>{
 for(const {t,w} of run()){
  const v=n/FPS
  if(w.part!==lastPart){lastPart=w.part;partStart=v}
  // 구간 사이는 0.6초씩 어둡게 이어 붙인다 (plain은 그대로)
  const fade=kind==='plain'?1:Math.max(0,Math.min(1,(v-partStart)/.6,(w.b-t)/.6))
  m.options.dim=(w.dim??1)*fade
  m.draw(buf,W,H,t)
  if(w.map){shade(fade);drawMap(t,fade)}
  const now=reports.map(r=>({id:r.id,ph:phase(r),here:r.here,rssi:r.rssi}))
  if(w.map){for(const r of now){const old=prevPh.get(r.id);if(old&&old!==r.ph&&(r.ph==='무음'||r.ph==='조각 누락'))events.push({v,text:'H'+r.id+'   '+(r.ph==='무음'?ev.cut:ev.frag)});prevPh.set(r.id,r.ph)}}
  else prevPh.clear()
  if(n%15===0&&w.map){
   const list=now.slice().sort((a,b)=>a.id-b.id).map(r=>'H'+r.id+'    '+r.ph+'    거점 '+r.here+' dBm    비콘 '+r.rssi+' dBm')
   cap(v,v+.5,'Meta','가상 리허설 '+mmss(t)+'   ·   D-Cave 모형   ·   비콘 '+(st+1)+' 거점   ·   팀 간격 '+spreadAt(t).toFixed(2)+' m',false)
   cap(v,v+.5,'Small',list.length?list.join('\\N'):'거점이 받은 기기 없음   ·   기본 상태',false)
  }
  timeline.push({v:+v.toFixed(3),t:+t.toFixed(2),part:w.part,fade:+fade.toFixed(3),slots:m.info().map(s=>({id:s.id,show:s.show,split:s.split,water:s.water,frag:s.frag,state:s.state})),...(m.events?{hits:m.events().map(e=>[e.k,+e.v.toFixed(2)])}:{})})
  n++;if(!p.stdin.write(Buffer.from(buf)))await new Promise(r=>p.stdin.once('drain',r))
 }
 p.stdin.end()
})()
p.on('close',c=>{
 if(kind==='explain'){
  const part=name=>{const xs=timeline.filter(x=>x.part===name);return [xs[0].v,xs[xs.length-1].v+1/FPS]}
  let [a,b]=part('title');cap(a+.8,b-.3,'Meta',TEXT.meta);cap(a+.8,b-.3,'Title','NAMOARE');cap(a+.8,b-.3,'Lead',TEXT.lead)
  ;[a,b]=part('idea');cap(a+.5,b-.4,'Meta','거점');cap(a+.5,b-.4,'Body',TEXT.idea)
  ;[a,b]=part('rules');cap(a+.4,b-.3,'Meta',TEXT.rulesMeta);cap(a+.4,b-.3,'Body',TEXT.rules)
  ;[a,b]=part('pass');cap(a+.3,a+5,'Event','A팀 세 명이 비콘 4 쪽으로 다가온다')
  ;[a,b]=part('leave');cap(a+.3,a+5,'Event',TEXT.leave)
  ;[a,b]=part('end');cap(a+.6,b-.2,'Meta',TEXT.endMeta);cap(a+.6,b-.2,'Title','NAMOARE');cap(a+.6,b-.2,'Lead','NAMOARE 팀  ·  졸업작품')
  for(const e of events)cap(e.v,e.v+3.2,'Event',e.text)
  const f=Math.round(H/42),big=Math.round(H/7),lead=Math.round(H/26),body=Math.round(H/30),small=Math.round(H/42),L=Math.round(W*.035),B=Math.round(H*.07),T=Math.round(H*.06)
  const st_=(name,font,size,col,align,mv,sp=0,ol=0)=>`Style: ${name},${font},${size},${col},${col},&H600A0A0A,&H00000000,0,0,0,0,100,100,${sp},0,1,${ol},0,${align},${L},${L},${mv},1`
  const WHITE='&H00E8F0F2',GREY='&H00868A8A',SOFT='&H00C4C8C8'
  const ass=['[Script Info]','ScriptType: v4.00+','PlayResX: '+W,'PlayResY: '+H,'WrapStyle: 2','','[V4+ Styles]',
   'Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding',
   st_('Title','Pretendard SemiBold',big,WHITE,1,B+lead+Math.round(H*.02),-3),
   st_('Lead','Pretendard',lead,WHITE,1,B),
   st_('Meta','Pretendard',f,GREY,7,T,0,2.2),
   st_('Body','Pretendard Light',body,WHITE,1,B),
   st_('Small','Pretendard',small,SOFT,1,B,0,2.2),
   st_('Event','Pretendard Medium',lead,WHITE,7,T+f*2,0,2.2),
   '','[Events]','Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text',
   ...caps.map(c=>`Dialogue: 0,${ts(c.a)},${ts(c.b)},${c.style},,0,0,0,,${c.fade?'{\\fad(400,400)}':''}${c.text}`)]
  fs.writeFileSync(path.join(OUT,look+'-explain.ass'),ass.join('\n'))
  fs.writeFileSync(path.join(OUT,look+'-explain-timeline.json'),JSON.stringify({fps:FPS,frames:timeline}))
 }
 console.log(file,n,'frames',(n/FPS).toFixed(1)+'s',((Date.now()-t0)/1000).toFixed(0)+'s','exit',c)
})
