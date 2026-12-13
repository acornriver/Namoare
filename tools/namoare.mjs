import {createInterface} from 'node:readline';
import {spawnSync} from 'node:child_process';
import {existsSync,readdirSync,mkdtempSync,readFileSync,rmSync} from 'node:fs';
import {tmpdir} from 'node:os';
import {join} from 'node:path';
import {fileURLToPath} from 'node:url';
const root=fileURLToPath(new URL('../',import.meta.url));
const bin=process.env.ProgramFiles+'\\KiCad';
const candidates=existsSync(bin)?readdirSync(bin).map(v=>join(bin,v,'bin','kicad-cli.exe')):[];
const k=candidates.find(existsSync)||'kicad-cli';
const p=join(root,'.venv','Scripts','pio.exe');
function run(exe,args){
 const r=spawnSync(exe,args,{cwd:root,encoding:'utf8',windowsHide:true,timeout:30000});
 return {code:r.status,output:(r.error?.message||r.stdout+r.stderr).trim().slice(0,3000)};
}
function check(mode){
 const isPCB=mode==='drc',file=join(root,'hardware','namoare.kicad_'+(isPCB?'pcb':'sch'));
 if(!existsSync(file))throw Error('설계 파일 없음 '+file);
 const folder=mkdtempSync(join(tmpdir(),'namo-')),out=join(folder,'report.txt');
 try{
 const r=run(k,[isPCB?'pcb':'sch',mode,'--exit-code-violations','-o',out,file]);
 if(existsSync(out))r.report=readFileSync(out,'utf8').slice(0,12000);
 return r;
 }finally{rmSync(folder,{recursive:true,force:true})}
}
function estimate({units=11,fan=6500,amp=16390,shell=25000}={}){
 for(const x of [units,fan,amp,shell])if(!Number.isSafeInteger(x)||x<0||x>1000000)throw Error('정수 범위 오류');
 if(units<1||units>30)throw Error('1~30대 선택');
 const each=29480+16555+2860+2*amp+fan+shell+13000+8000+5000+3000;
 return {each,units,total:units*each+823000,remaining250:2500000-units*each-823000};
}
const actions={status:()=>({node:process.version,kicad:run(k,['version']),pio:run(existsSync(p)?p:'pio',['--version'])}),estimate,erc:()=>check('erc'),drc:()=>check('drc')};
const names=['설치 상태 확인','헤드셋과 공통비 예산 계산 (원, 팬 1개, 앰프 2개)','KiCad 회로 전기 규칙 검사','KiCad PCB 설계 규칙 검사'];
const tools=Object.keys(actions).map((name,i)=>({name,description:names[i],inputSchema:{type:'object',additionalProperties:false,properties:i===1?Object.fromEntries(['units','fan','amp','shell'].map(x=>[x,{type:'integer',minimum:0}])):{}}}));
if(process.argv[2]){
 console.log(JSON.stringify(actions[process.argv[2]](),null,2));
}else for await(const line of createInterface({input:process.stdin})){
 let id=null;
 try{
 const m=JSON.parse(line);if(m.id===undefined)continue;id=m.id;
 let result;
 if(m.method==='initialize')result={protocolVersion:['2024-11-05','2025-03-26','2025-06-18','2025-11-25'].includes(m.params?.protocolVersion)?m.params.protocolVersion:'2025-06-18',capabilities:{tools:{}},serverInfo:{name:'namoare',version:'0.1.0'}};
 else if(m.method==='ping')result={};
 else if(m.method==='tools/list')result={tools};
 else if(m.method==='tools/call'&&Object.hasOwn(actions,m.params?.name)){
 try{const r=actions[m.params.name](m.params.arguments||{});result={content:[{type:'text',text:JSON.stringify(r)}],isError:!!(r.code!==undefined&&r.code!==0)}}
 catch(e){result={isError:true,content:[{type:'text',text:e.message}]}}
 }else throw Error('Unknown method or tool');
 console.log(JSON.stringify({jsonrpc:'2.0',id,result}));
 }catch(e){console.log(JSON.stringify({jsonrpc:'2.0',id,error:{code:id===null?-32700:-32601,message:e.message}}))}
}
