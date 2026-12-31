import {createInterface} from 'node:readline';
import {spawnSync} from 'node:child_process';
import {existsSync,readdirSync,mkdtempSync,readFileSync,rmSync} from 'node:fs';
import {tmpdir} from 'node:os';
import {join,dirname} from 'node:path';
import {fileURLToPath} from 'node:url';
const root=fileURLToPath(new URL('../',import.meta.url));
const bin=process.env.ProgramFiles+'\\KiCad';
const candidates=existsSync(bin)?readdirSync(bin).map(v=>join(bin,v,'bin','kicad-cli.exe')):[];
const k=process.env.KICAD_CLI||candidates.sort((a,b)=>b.localeCompare(a,'en',{numeric:true})).find(existsSync)||'kicad-cli';
const p=join(root,'.venv','Scripts','pio.exe');
function run(exe,args){
 const r=spawnSync(exe,args,{cwd:root,encoding:'utf8',windowsHide:true,timeout:30000});
 return {code:r.status,output:(r.error?.message||r.stdout+r.stderr).trim().slice(0,3000)};
}
function check(mode,demo=false,rev='03'){
 const is04=rev==='04';
 const base=demo?join(dirname(k),'..','share','kicad','demos','ecc83','ecc83-pp_v2'):is04?join(root,'hardware','rev04','namoare04'):join(root,'hardware','namoare');
 const isPCB=mode==='drc',file=base+'.kicad_'+(isPCB?'pcb':'sch');
 if(!existsSync(file))throw Error('설계 파일 없음 '+file);
 const folder=mkdtempSync(join(tmpdir(),'namo-')),out=join(folder,'report.json');
 try{
 const r=run(k,[isPCB?'pcb':'sch',mode,...(isPCB&&!demo?['--schematic-parity','--refill-zones']:[]),'--format','json','--exit-code-violations','-o',out,file]);
 r.file=file;
 if(!existsSync(out))throw Error(r.output||'KiCad report missing');
 const json=JSON.parse(readFileSync(out,'utf8'));
 const issues=isPCB?[...json.violations,...json.unconnected_items,...(json.schematic_parity||[])]:json.sheets.flatMap(s=>s.violations);
 r.count=issues.length;
 r.issues=issues.slice(0,25);
 return r;
 }finally{rmSync(folder,{recursive:true,force:true})}
}
function estimate({form='handfan',units=11,beacons=6,fan=form==='headset'?7150:3520,amp=10769,shell=form==='headset'?25000:5000}={}){
 if(!['handfan','headset'].includes(form))throw Error('form은 handfan 또는 headset');
 for(const x of [units,beacons,fan,amp,shell])if(!Number.isSafeInteger(x)||x<0||x>1000000)throw Error('정수 범위 오류');
 if(units<1||units>30)throw Error('1~30대 선택');
 if(beacons<1||beacons>20)throw Error('비콘 1~20대 선택');
 // 보드, 전원, PCB, 기타, 보호소자는 같다. 헤드셋은 귀덮개와 좌우 앰프·스피커, 손선풍기는 누름 버튼이 든다
 const each=10560+13000+8000+5000+3000+fan+shell+(form==='headset'?22990+2*(1430+amp):1100+1430+amp);
 const common=693000+beacons*30000;
 const total=units*each+common;
 return {form,each,units,beacons,common,total,remaining250:2500000-total,remaining200:2000000-total};
}
const actions={status:()=>({node:process.version,kicad:run(k,['version']),pio:run(existsSync(p)?p:'pio',['--version'])}),estimate,erc:({rev='03'}={})=>check('erc',false,rev),drc:({rev='03'}={})=>check('drc',false,rev)};
actions.kicad_demo=()=>{
 const erc=check('erc',true),drc=check('drc',true);
 return {target:'KiCad ecc83-pp_v2 demo only',erc,drc,code:[erc,drc].every(r=>[0,5].includes(r.code))?0:1};
};
actions.prototype=()=>{
 const items=readFileSync(join(root,'docs','prototype.csv'),'utf8').trim().split(/\r?\n/).slice(1).map(row=>{
  const [part,q,u,shop,link,stage,wait,returns,why]=row.split(',');
  if(!/^\d+$/.test(q)||!/^\d+$/.test(u)||!link?.startsWith('https://')||!/^[1234]$/.test(stage))throw Error('Invalid BOM entry');
  return {part,qty:+q,unit:+u,shop,link,amount:q*u,stage:+stage,wait,returns,why};
 });
 const order=items.filter(i=>i.stage<3);  // 3단계는 헤드셋 보류안, 4단계는 12월 주문 뒤 추가하는 점검 화면이라 뺀다
 const sum=order.reduce((s,i)=>s+i.amount,0);
 const device=order.filter(i=>i.shop==='디바이스마트').reduce((s,i)=>s+i.amount,0);
 const shipping=(device>=66000?0:2700)+(sum>device?3000:0);
 const radioItems=items.filter(i=>i.stage===1);
 const radioSubtotal=radioItems.reduce((s,i)=>s+i.amount,0);
 return {asOf:'2026-12-24',currency:'KRW',items,device,shipping,total:sum+shipping,remaining:150000-sum-shipping,radioTotal:radioSubtotal+(radioSubtotal<66000?2700:0)};
};
const names=['설치 상태 확인','전체 예산 계산 (원). form은 handfan(기본, 앰프 1개) 또는 headset(보류안, 앰프 2개). shell은 케이스 값','KiCad 회로 전기 규칙 검사','KiCad PCB 설계 규칙 검사','KiCad 번들 예제로만 ERC 및 DRC 연결 점검','1차 실험 부품 구매 링크와 배송비 포함 예산'];
function engineering(script,args=[]){
 const py=join(dirname(k),'python.exe');
 if(!existsSync(py))throw Error('KiCad 10 Windows Python missing. Set KICAD_CLI to its absolute path.');
 const r=spawnSync(py,['-B',join(root,'tools',script),...args],{cwd:root,encoding:'utf8',windowsHide:true,timeout:90000,env:{...process.env,KICAD_CLI:k,PYTHONUTF8:'1'}});
 if(r.status!==0)throw Error(r.error?.message||r.stderr.slice(-1800)||'KiCad worker failed');
 return JSON.parse(r.stdout);
}
const bounds={rail:[4.75,5.25],resistance:[.03,.8],fan:[.30,1.5],audio:[.05,1.2]};
actions.generate=({rev='03'}={})=>{
 const result=rev==='04'?engineering('design04.py',['--force']):engineering('design.py');
 return {...result,rev,code:Object.values(result.checks).some(Boolean)?1:0};
};
actions.rail_sim=(args={})=>{
 const flags=[];
 for(const [key,x] of Object.entries(args)){
  if(key==='rev'){
   if(x!=='03'&&x!=='04'&&x!=='3'&&x!=='4')throw Error('Invalid rev '+x);
   flags.push('--rev',String(x).slice(-1));
   continue;
  }
  if(!Object.hasOwn(bounds,key)||!Number.isFinite(x)||x<bounds[key][0]||x>bounds[key][1])throw Error('Invalid parameter '+key);
  flags.push('--'+key,String(x));
 }
 return engineering('rail.py',flags);
};
names.push('고정 설계 템플릿에서 회로도와 배치·배선, PDF, 3D 미리보기를 재생성. rev "03"(기본, hardware/generated) 또는 "04"(hardware/rev04)','ngspice 전원부 과도 해석. rev("03"|"04"), rail 전압 V, resistance 전원선 왕복 Ω, fan 기동 A, audio 두 앰프 합산 A. 파일 변경 없음');
const revProp={rev:{type:'string',enum:['03','04']}};
const tools=Object.keys(actions).map((name,i)=>({name,description:names[i],inputSchema:{type:'object',additionalProperties:false,properties:i===1?{form:{type:'string',enum:['handfan','headset']},...Object.fromEntries(['units','beacons','fan','amp','shell'].map(x=>[x,{type:'integer',minimum:0}]))}:name==='rail_sim'?{...Object.fromEntries(Object.entries(bounds).map(([k,[minimum,maximum]])=>[k,{type:'number',minimum,maximum}])),...revProp}:['erc','drc','generate'].includes(name)?revProp:{}}}));
if(process.argv[2]){
 console.log(JSON.stringify(actions[process.argv[2]](JSON.parse(process.argv[3]||'{}')),null,2));
}else for await(const line of createInterface({input:process.stdin})){
 let id=null;
 try{
 const m=JSON.parse(line);if(m.id===undefined)continue;id=m.id;
 let result;
 if(m.method==='initialize')result={protocolVersion:['2024-11-05','2025-03-26','2025-06-18','2025-11-25'].includes(m.params?.protocolVersion)?m.params.protocolVersion:'2025-06-18',capabilities:{tools:{}},serverInfo:{name:'namoare',version:'0.3.0'}};
 else if(m.method==='ping')result={};
 else if(m.method==='tools/list')result={tools};
 else if(m.method==='tools/call'&&Object.hasOwn(actions,m.params?.name)){
 try{const r=actions[m.params.name](m.params.arguments||{});result={content:[{type:'text',text:JSON.stringify(r)}],isError:!!(r.code!==undefined&&r.code!==0)}}
 catch(e){result={isError:true,content:[{type:'text',text:e.message}]}}
 }else throw Error('Unknown method or tool');
 console.log(JSON.stringify({jsonrpc:'2.0',id,result}));
 }catch(e){console.log(JSON.stringify({jsonrpc:'2.0',id,error:{code:id===null?-32700:-32601,message:e.message}}))}
}
