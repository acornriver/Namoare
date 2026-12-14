from pathlib import Path
import base64, csv, json
root=Path(__file__).resolve().parents[1]
s=root/'hardware/simulation'
source=json.loads((s/'summary.json').read_text('utf8'))
def png(name):
    return 'data:image/png;base64,'+base64.b64encode((root/'hardware/generated'/name).read_bytes()).decode()
cases=[]
for row in source['results']:
    with (s/(row['case']+'.csv')).open() as io:
        data=list(csv.reader(io))[1:]
        row['points']=[[round(float(t)*1000,6),round(float(v),6)] for t,v,_ in data]
        assert abs(min(x[1] for x in row['points'])-row['min_V'])<1e-5
    cases.append(row)
doc="""<!doctype html><html lang="ko"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>NAMOARE 03 · 전원 시험</title><style>
*{box-sizing:border-box}body{margin:0;background:#f4f4ec;color:#153731;font:15px/1.65 system-ui,sans-serif}main{width:min(1050px,94%);margin:32px auto}header,nav{display:flex;flex-wrap:wrap;align-items:center;justify-content:space-between;gap:12px}h1{font:normal clamp(38px,7vw,80px)/1.1 monospace;margin:0;letter-spacing:-.07em}h2{margin:20px 0 6px;font-size:22px}article{background:#103631;color:#f5f6f0;padding:20px;margin:16px 0}small{color:#477069}button{cursor:pointer;font:inherit;border:1px solid currentColor;padding:6px 14px;color:inherit;background:transparent;border-radius:30px}button[aria-pressed=true]{background:#d4ffba;color:#103631}svg,img{display:block;width:100%;height:auto}svg{min-height:180px}input{accent-color:#8dd799}table{border-collapse:collapse;width:100%;font-variant-numeric:tabular-nums}td,th{padding:10px 3px;text-align:right;border-bottom:1px solid #c4d0c7}td:first-child,th:first-child{text-align:left}summary{cursor:pointer;padding:12px 0}label{cursor:pointer}p{margin:6px 0 16px}nav{justify-content:flex-start}a{color:inherit}@media(max-width:600px){body{font-size:12px}article{padding:9px}table{font-size:11px}h2{font-size:18px}}
</style><main>
<header><h1>NAMOARE</h1><small>03　/　BENCH　　2026.12.13</small></header>
<h2>팬이 켜질 때 앰프 전원은 얼마나 떨어질까?</h2>
<p>5 V 외부 전원에서 팬과 좌우 앰프가 함께 전류를 끌어 쓰는 상황을 가정했다. XIAO는 별도 USB 전원을 사용한다. 아래 그래프는 ngspice 46의 계산 결과다.</p>
<article><header><b>J1 전압 (V)</b><button id="zoom" aria-pressed="false">팬 기동 구간 확대</button></header>
<svg viewBox="0 0 920 310" role="img" aria-label="네 가지 전원 조건의 시간별 전압 변화"></svg>
<nav></nav></article>
<table><thead><tr><th>부하 조건</th><th>배선 Ω</th><th>C1 µF</th><th>기동 100 µs 후</th><th>최저 전압</th></tr></thead><tbody></tbody></table>
<h2>실험에서 확인할 것</h2>
<p>전원선 왕복 저항을 0.18 Ω에서 0.50 Ω으로 늘리면 최저 전압이 약 0.336 V 더 떨어진다. 470 µF는 47 µF보다 첫 100 µs에 약 40 mV 더 유지하지만 2 ms 기동 구간의 최저치는 거의 같다. 먼저 J1 전압과 실제 팬 기동전류를 함께 측정한다.</p>
<details><summary>부하 가정과 해석 한계</summary>
<p>앰프 합산 50 mA에서 1.8 ms에 450 mA로, 7 ms에 복귀한다. 팬은 2 ms에 600 mA로 시작해 4 ms에 300 mA, 9 ms에 0으로 바뀐다. 각 전환에는 20 µs가 걸린다. 팬 단독 조건도 앰프 대기전류 50 mA를 포함한다. C1의 ESR은 80 mΩ이다. 소스 전류 제한, 배선 인덕턴스, 스위칭 잡음, 실제 모터와 앰프 모델은 포함하지 않았다. 합격 기준이나 실측값으로 사용할 수 없다.</p></details>
<details open><summary>KiCad 3D 미리보기 · 66 × 42 mm</summary><img alt="외부 모듈용 헤더와 저측 팬 스위치가 있는 기판" src="ANGLE"></details>
<details><summary>핀과 부품 위치 · 윗면</summary><img alt="기판 부품 위치" src="TOPIMG"></details>
<p>J2는 USB로 구동하는 XIAO에 연결한다. J3 및 J4는 케이블 연결용이다. 앰프 모듈을 바로 꽂지 않는다. G는 접지, GA는 앰프 이득 설정이다. 팬은 켜기와 끄기만 시험한다.</p>
</main>
<script>
const rows=DATAHERE,labels=['팬 기동','동시 부하','배선 저항 증가','작은 커패시터'],colors=['#a0cfee','#c4ff8d','#ffac8c','#f1cbff'];
const nav=document.querySelector('nav'),chart=document.querySelector('svg'),button=document.querySelector('button');
let zoom=false;
rows.forEach((r,i)=>{
 const tr=document.querySelector('tbody').insertRow();
 for(const v of [labels[i],r.ohm.toFixed(2),r.uF,r.after100us_V.toFixed(3)+' V',r.min_V.toFixed(3)+' V'])tr.insertCell().textContent=v;
 nav.insertAdjacentHTML('beforeend','<label style="color:'+colors[i]+'"><input type="checkbox" checked> '+labels[i]+'</label>');
});
function draw(){
 const a=zoom?1.75:0,b=zoom?2.5:10,x=t=>65+820*(t-a)/(b-a),y=v=>26+(5-v)*400;
 let s='';
 for(let j=0;j<=6;j++){const v=5-j/10;s+='<path stroke="#426157" d="M65 '+y(v)+'h820"/><text fill="white" x="12" y="'+(y(v)+5)+'">'+v.toFixed(1)+'</text>'}
 for(let j=0;j<=5;j++){const t=a+(b-a)*j/5;s+='<text fill="white" text-anchor="middle" x="'+x(t)+'" y="298">'+(zoom?t.toFixed(2):t)+' ms</text>'}
 rows.forEach((r,i)=>{if(!nav.querySelectorAll('input')[i].checked)return;
 const p=r.points.filter(([t])=>t>=a&&t<=b).map(([t,v])=>x(t).toFixed(2)+','+y(v).toFixed(2)).join(' ');
 s+='<polyline fill="none" stroke="'+colors[i]+'" stroke-width="2.6" '+(i===3?'stroke-dasharray="6 6"':'')+' points="'+p+'"/>'});
 chart.innerHTML=s
}
button.onclick=()=>{zoom=!zoom;button.setAttribute('aria-pressed',zoom);button.textContent=zoom?'전체 구간 보기':'팬 기동 구간 확대';draw()};
nav.onchange=draw;draw();
</script></html>"""
(root/'NAMOARE-rail.html').write_text(doc.replace('ANGLE',png('angle.png')).replace('TOPIMG',png('board.png')).replace('DATAHERE',json.dumps(cases,separators=(',',':'))),encoding='utf8')
