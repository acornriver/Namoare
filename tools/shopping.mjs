import {execFileSync} from 'node:child_process';
import {writeFileSync} from 'node:fs';
import {fileURLToPath} from 'node:url';
const local=p=>fileURLToPath(new URL(p,import.meta.url));
const q=JSON.parse(execFileSync(process.execPath,[local('namoare.mjs'),'prototype'],{encoding:'utf8'}));
const esc=s=>String(s).replaceAll('&','&amp;').replaceAll('<','&lt;').replaceAll('"','&quot;');
const won=n=>n.toLocaleString('ko-KR');
const day=q.asOf.split('-').map(Number);
const groups=[
 ['1','무선 시험','보드 3개를 PC와 충전기에 연결해 신호 세기를 잰다. 납땜은 필요 없다.'],
 ['2','작동 손선풍기와 공구','소리가 나고 팬이 도는 시제품 1대를 만든다. 인두와 측정기도 여기에 들어 있다.'],
 ['3','헤드셋으로 바꿀 때','보류한 품목이다. 이번에는 사지 않는다. 수량은 0으로 두었다.'],
 ['4','점검 화면 (추가 주문)','12월 주문 뒤에 더 사는 품목이다. 시제품 1대에 붙여 시험 모드에서 신호 세기를 숫자로 본다. 공연 중에는 꺼져 있다.']];
const line=i=>`<tr data-stage="${i.stage}" data-shop="${esc(i.shop)}"><td><a href="${esc(i.link)}" target="_blank" rel="noopener">${esc(i.part)} ↗</a><small>${esc(i.why)}</small></td><td class="wait">${esc(i.wait)}${i.returns?`<b>${esc(i.returns)}</b>`:''}</td><td><input aria-label="${esc(i.part)} 수량" type="number" min="0" max="100" value="${i.stage<3?i.qty:0}" data-qty="${i.qty}"></td><td><input aria-label="${esc(i.part)} 단가" type="number" min="0" value="${i.unit}"></td><td><output>${won(i.stage<3?i.amount:0)}</output></td></tr>`;
// 아직 사지 않았고 지금 주문할 품목(4단계). 계산기와 따로 맨 위에 보여 준다
const need=q.items.filter(i=>i.stage===4);
const needSum=need.reduce((s,i)=>s+i.amount,0),needDevice=need.filter(i=>i.shop==='디바이스마트').reduce((s,i)=>s+i.amount,0);
const needFee=needDevice>0&&needDevice<66000?2700:0;
const needBox=need.length?`<section class="need"><h2>주문 필요</h2><p>12월 주문 뒤에 추가로 사야 하는 품목이다. 아직 주문하지 않았다.</p><ul>${need.map(i=>`<li><a href="${esc(i.link)}" target="_blank" rel="noopener">${esc(i.part)} ↗</a> · ${i.qty}개 · ${won(i.amount)}원 · ${esc(i.shop)} · 준비 ${esc(i.wait)}<small>${esc(i.why)}</small></li>`).join('')}</ul><p><b>${won(needSum+needFee)}원</b>${needFee?` (배송비 ${won(needFee)}원 포함. 디바이스마트 66,000원 미만이라 붙는다. 다른 부품과 함께 사면 줄어들 수 있다)`:''}. 주문 직전에 가격과 재고를 다시 본다.</p></section>`:'';
const body=groups.map(([n,name,about])=>`<tbody><tr class="group"><th colspan="4">${n}. ${name}<small>${about}</small></th><th><output data-sum="${n}"></output></th></tr>${q.items.filter(i=>i.stage===+n).map(line).join('')}</tbody>`).join('');
const html=`<!doctype html><html lang="ko"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>NAMOARE | 부품 구매표</title>
<style>*{box-sizing:border-box}body{background:#f5f5f0;color:#192927;font:15px/1.6 system-ui,'Malgun Gothic',sans-serif;max-width:980px;padding:4%;margin:auto;word-break:keep-all}header,footer{display:flex;align-items:center;justify-content:space-between;flex-wrap:wrap;gap:10px}h1{font-size:clamp(28px,6vw,52px);letter-spacing:-.05em;line-height:1.2;margin:18px 0 8px}h2{font-size:21px;margin:44px 0 8px}small{display:block;color:#58706e;font-weight:400}.sum{background:#13332e;color:#d4ffbc;padding:18px;margin:20px 0}strong{font-size:26px}table{width:100%;border-collapse:collapse}td,th{text-align:right;padding:10px 4px;border-bottom:1px solid #c4cbc8;vertical-align:top}td:first-child,th:first-child{text-align:left}.group th{padding-top:30px;font-size:18px;border-bottom:2px solid #13332e}.group small{font-size:13px}.wait{white-space:nowrap}.wait b{display:block;color:#a33a16;font-size:13px}input{width:5.6em;font:inherit;color:#125550;background:transparent;border:1px solid #acbdb9;text-align:right;padding:4px}td:nth-child(3) input{width:3.2em}a{color:inherit;text-decoration-color:#7a9992}button{font:inherit;padding:8px 16px;background:none;color:inherit;border:1px solid;border-radius:20px;cursor:pointer}button[aria-pressed=true]{background:#13332e;color:#d4ffbc}.pick{display:flex;gap:8px;flex-wrap:wrap}footer{margin-top:20px}li{margin:6px 0}.need{border:2px solid #a33a16;padding:6px 18px 14px;margin:20px 0;background:#fff8f2}.need h2{margin:10px 0 4px;color:#a33a16}.need ul{padding-left:1.2em}.need small{font-size:13px}@media(max-width:620px){body{font-size:13px}table,tbody{display:block}thead{display:none}tr{display:grid;grid-template-columns:1fr auto auto;gap:4px 10px;padding:12px 0;border-bottom:1px solid #c4cbc8}td,th{border:0!important;padding:0}td:first-child,.group th:first-child{grid-column:1/-1}.group th:last-child{grid-column:3}.wait{text-align:left;grid-column:1/-1}.wait b{display:inline;margin-left:8px}td:nth-child(3){text-align:left}.group{border-bottom:2px solid #13332e}}</style>
<header><a href="__HOME__">← 나모아레 홈</a><span>${day[0]}년 ${day[1]}월 ${day[2]}일 가격 확인</span></header>
<h1>부품 구매표</h1><p>손선풍기 1대를 만들어 시험하는 데 필요한 부품이다. 완성품 9대의 예산은 아니다. 2단계까지는 2026년 12월에 주문했다. 추가로 살 때는 가격과 재고를 다시 본다.</p>
${needBox}<div class="sum"><header><strong id="total">${won(q.total)}원</strong><span id="balance"></span></header><div id="delivery"></div></div>
<div class="pick"><button type="button" data-upto="1">1단계만</button><button type="button" data-upto="12" aria-pressed="true">2단계까지 (이번 주문)</button><button type="button" data-upto="124">점검 화면 추가</button><button type="button" data-upto="123">헤드셋 부품까지</button></div>
<form><table><thead><tr><th>부품과 쓰임</th><th>준비 기간</th><th>수량</th><th>단가 (원)</th><th>금액 (원)</th></tr></thead>${body}</table>
<footer><label>귀덮개 배송비 <input id="post" type="number" min="0" value="3000"> 원</label><button type="reset">처음 값으로</button></footer></form>
<h2>주문 직전에 확인할 것</h2><ul>
<li><b>보드 재고.</b> XIAO 3개 묶음은 해외에서 들어와 약 2주 걸린다. 같은 보드 낱개 두 상품은 모두 품절이다. 묶음까지 품절이면 핀이 납땜된 <a href="https://www.devicemart.co.kr/goods/view?no=15781779" target="_blank" rel="noopener">102010634 ↗</a>를 3개 산다. 개당 12,540원이고 역시 약 2주 걸린다.</li>
<li><b>묶음 발송.</b> 한 번에 주문하면 가장 늦은 보드에 맞춰 전부 늦게 올 수 있다. 판매처에 나눠 보내는지 확인한다. 연말에 주문하면 도착은 1월 중순 이후로 본다.</li>
<li><b>반품.</b> 앰프는 주문 후 취소와 반품이 안 된다고 적혀 있다. 품번과 수량을 한 번 더 본다.</li>
<li><b>담을 수량.</b> 보드는 3대 묶음이라 1개만 담는다. 저항, 다이오드, 콘덴서의 1은 한 봉지다. 상품 페이지에서는 10개, 100Ω 저항은 20개로 둔다.</li>
<li><b>옵션.</b> 핀헤더는 색상을 고른다. 팬은 5V 제품인지 본다. 같은 모양의 12V 제품은 제대로 돌지 않는다.</li>
<li><b>PC 단자.</b> 케이블은 네모난 USB-A다. 수신기 2대를 동시에 기록하려면 USB-A 단자 2개가 필요하다. USB-C만 있는 노트북이면 허브를 준비한다.</li>
<li><b>점퍼선과 소모품.</b> 2단계에 수-수(M/M) 40P 점퍼선, 0.1uF 세라믹 콘덴서, 절연테이프가 들어 있다. 그중 점퍼선 3가닥은 한쪽을 자르거나 반으로 잘라 버튼과 스피커 선으로 쓴다.</li>
<li><b>충전기.</b> 비콘과 손선풍기를 함께 시험할 수 있게 5V 2A 검정(SR2172)으로 잡았다. 상품 페이지에 출력이 2A 하나만 적혀 있어 두 포트를 합친 값으로 본다. 흰색(SR2171)은 12월 24일 현재 판매중지다.</li>
<li><b>버튼.</b> 이름 끝이 M인 W12N-M을 고른다. A는 눌린 채로 걸리는 제품이라 짧게 누르는 기능을 쓸 수 없다.</li></ul>
<h2>아직 사지 않는 것</h2><ul>
<li>PCB. 0.4는 헤드셋용 설계라 손선풍기에 맞지 않는다. 빵판 시험을 마친 뒤 새로 그린다.</li>
<li>손선풍기 나머지 10대 분량의 보드, 앰프, 팬. 1대로 소리와 바람을 확인한 뒤 정한다.</li>
<li>귀덮개와 블로워. 헤드셋이 필요하다고 판단하면 그때 산다.</li>
<li>보조배터리. 손선풍기를 들고 다닐 때 쓴다. 집에 있는 제품으로 먼저 시험한다. 케이블과 측정기가 USB-A라 USB-A 구멍이 있어야 한다. 전류가 작으면 저절로 꺼지는 제품이 있다.</li>
<li>출력용 PLA 필라멘트는 이 표에 없다. P2S에 남은 양을 먼저 확인한다.</li></ul>
<p><small>디바이스마트 상품 금액은 부가세 포함이며 66,000원 이상이면 기본 배송비가 없고, 미만이면 2,700원이다. 도서산간과 분할 배송은 따로 계산한다. 귀덮개는 가격비교 최저가라 판매처에 따라 다르다. 저항은 한 봉지 가격으로 적었다.</small></p>
<script>
const el=id=>document.getElementById(id),won=n=>n.toLocaleString('ko-KR')+'원';
function update(){
 let dm=0,h=0;const part={1:0,2:0,3:0,4:0};
 for(const row of document.querySelectorAll('tr[data-stage]')){
  const [n,u]=[...row.querySelectorAll('input')].map(x=>Math.max(0,Math.floor(+x.value)));
  row.querySelector('output').value=(n*u).toLocaleString('ko-KR');part[row.dataset.stage]+=n*u;
  if(row.dataset.shop==='디바이스마트')dm+=n*u;else h+=n*u;
 }
 for(const x of document.querySelectorAll('[data-sum]'))x.value=won(part[x.dataset.sum]);
 const fee=(dm>0&&dm<66000?2700:0)+(h?Math.max(0,Math.floor(+el('post').value)):0),sum=dm+h+fee;
 el('total').textContent=won(sum);el('balance').textContent='실험비 15만 원에서 '+won(Math.abs(150000-sum))+(sum>150000?' 초과':' 남음');
 el('delivery').textContent='디바이스마트 '+won(dm)+(h?'　·　귀덮개 '+won(h):'')+'　·　배송 '+won(fee);
}
const picks=[...document.querySelectorAll('[data-upto]')],mark=n=>picks.forEach(b=>b.setAttribute('aria-pressed',b.dataset.upto===n));
for(const b of picks)b.onclick=()=>{
 for(const row of document.querySelectorAll('tr[data-stage]')){const n=row.querySelector('input');n.value=b.dataset.upto.includes(row.dataset.stage)?n.dataset.qty:0}
 mark(b.dataset.upto);update();
};
document.oninput=()=>{mark('');update()};document.onreset=()=>setTimeout(()=>{mark('12');update()},0);update();
</script></html>`;
// 루트 사본과 공개 페이지 사본을 함께 만든다
writeFileSync(local('../NAMOARE-buy.html'),html.replace('__HOME__','docs/index.html'));
writeFileSync(local('../docs/buy.html'),html.replace('__HOME__','index.html'));
