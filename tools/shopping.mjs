import {execFileSync} from 'node:child_process';
import {writeFileSync} from 'node:fs';
import {fileURLToPath} from 'node:url';
const local=p=>fileURLToPath(new URL(p,import.meta.url));
const q=JSON.parse(execFileSync(process.execPath,[local('namoare.mjs'),'prototype'],{encoding:'utf8'}));
const esc=s=>s.replaceAll('&','&amp;').replaceAll('<','&lt;').replaceAll('"','&quot;');
const rows=q.items.map(i=>`<tr data-shop="${esc(i.shop)}"><td><a href="${esc(i.link)}" target="_blank" rel="noopener">${esc(i.part)} ↗</a><small>${esc(i.shop)}</small></td><td><input aria-label="${esc(i.part)} 수량" type="number" min="0" max="100" value="${i.qty}"></td><td><input aria-label="${esc(i.part)} 단가" type="number" min="0" value="${i.unit}"></td><td><output>${i.amount.toLocaleString('ko-KR')}</output></td></tr>`).join('');
writeFileSync(local('../NAMOARE-buy.html'),`<!doctype html><html lang="ko"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>NAMOARE | 01 부품 구매표</title>
<style>body{background:#f5f5f0;color:#192927;font:15px/1.6 system-ui,sans-serif;max-width:870px;padding:4%;margin:auto}header,footer{display:flex;align-items:center;justify-content:space-between;flex-wrap:wrap;gap:10px}h1{font-size:clamp(30px,7vw,62px);letter-spacing:-.06em;margin:0}small{display:block;color:#58706e}section{background:#13332e;color:#d4ffbc;padding:18px;margin:20px 0}strong{font-size:26px}table{width:100%;border-collapse:collapse}td,th{text-align:right;padding:10px 3px;border-bottom:1px solid #c4cbc8}td:first-child,th:first-child{text-align:left}input{width:6em;font:inherit;color:#125550;background:transparent;border:1px solid #acbdb9;text-align:right;padding:4px}td:nth-child(2) input{width:3em}a{color:inherit;text-decoration-color:#7a9992}button{font:inherit;padding:5px 12px;background:none;border:1px solid;border-radius:20px}footer{margin-top:20px}p{font-size:14px}@media(max-width:550px){body{font-size:12px}input{width:4.7em}td:nth-child(2) input{width:2em}}</style>
<header><h1>NAMOARE</h1><span>01　책상 실험 · ${q.asOf}</span></header>
<section><header><strong id="total">95,254원</strong><span id="balance">예산 잔액 4,746원</span></header><div id="delivery"></div></section>
<form><table><thead><tr><th>판매처 열기</th><th>수량</th><th>단가 (원)</th><th>금액 (원)</th></tr></thead><tbody>${rows}</tbody></table>
<footer><label>귀덮개 배송비 <input id="post" type="number" min="0" value="3000"> 원</label><button type="reset">처음 값으로</button></footer></form>
<p>수량과 단가는 직접 수정할 수 있습니다. 디바이스마트는 기본 묶음배송 66,000원 이상 무료, 미만 2,700원으로 계산합니다. 도서산간·분할 배송은 별도입니다. 귀덮개는 H9A 헤드밴드형 옵션을 선택하세요. 판매가와 재고는 변동될 수 있습니다.</p>
<p>보드 3개는 비콘 1대와 수신기 2대에 사용합니다. 음향은 1대분이며 두 모노 앰프의 좌우 채널 설정은 별도로 필요합니다. 60mm 팬은 외부 음색 실험용입니다. USB-C 데이터선과 전원, 브레드보드, 점퍼선, 납땜 공구는 보유한 것으로 가정했습니다. 배터리·모터 제어·PCB 제작은 제외했습니다.</p>
<script>
const el=id=>document.getElementById(id),won=n=>n.toLocaleString('ko-KR')+'원';
function update(){
let dm=0,h=0;
for(const row of document.querySelectorAll('tbody tr')){
const [n,u]=[...row.querySelectorAll('input')].map(x=>Math.max(0,Math.floor(+x.value)));
row.querySelector('output').value=(n*u).toLocaleString('ko-KR');
if(row.dataset.shop==='디바이스마트')dm+=n*u;else h+=n*u;
}
const fee=(dm>0&&dm<66000?2700:0)+(h?Math.max(0,Math.floor(+el('post').value)):0),sum=dm+h+fee;
el('total').textContent=won(sum);el('balance').textContent=(sum>100000?'예산 초과 ':'예산 잔액 ')+won(Math.abs(100000-sum));
el('delivery').textContent='디바이스마트 '+won(dm)+'　·　귀덮개 '+won(h)+'　·　배송 '+won(fee);
}
document.oninput=update;document.onreset=()=>setTimeout(update,0);update();
</script></html>`);
