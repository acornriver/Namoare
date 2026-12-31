# docs/live.html(9인 리허설)을 복사해 "세 대 맞대기" 제안 A(공명)를 넣은 시안 docs/huddle/index.html을 만든다.
# live.html은 건드리지 않는다. live.html이 바뀌면 이 스크립트를 다시 돌린다: python3 tools/huddle/make-sim.py
import os,sys
ROOT=os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','..')
s=open(os.path.join(ROOT,'docs','live.html'),encoding='utf-8').read()
def sub(old,new,count=1):
    global s
    assert s.count(old)==count, (s.count(old),old[:80])
    s=s.replace(old,new)

# 제목과 안내
sub('<title>나모아레 · 9인 리허설</title>','<title>나모아레 · 세 대 맞대기 시안</title>')
i=s.index('<div id="guide"'); j=s.index('</div>',s.index('</details>',i))+6
s=s[:i]+'''<div id="guide" style="display:flex;flex-wrap:wrap;gap:6px 22px;align-items:baseline;margin:0 0 14px;padding:0 0 12px;border-bottom:1px solid #7b8b8455;font-size:14px;line-height:1.7;word-break:keep-all"><a href="../huddle.html" style="color:inherit">← 세 대 맞대기 제안</a><details open style="flex:1;min-width:230px"><summary style="cursor:pointer;color:inherit;font-size:14px"><b>맞대기 시안</b>　9인 리허설에 제안 A(공명)를 넣었다. 확정이 아니라 제안이다.　<u>쓰는 법</u></summary><ol style="margin:8px 0;padding-left:1.5em"><li>05 소리 실험의 <b>소리 켜기</b>를 누른다. 지금 고른 관객은 H11(A팀)이다.</li><li>지도 아래 <b>맞대기</b>의 <b>A</b>를 누른다. A팀 세 사람이 1.5초에 걸쳐 0.12 m 안으로 모인다.</li><li>0.3 m 안이 1초 이어지면 조각 누락이 멈추고 세 대의 음이 모여 화음이 된다. 02의 상세 줄에 <b>공명</b>이 뜬다.</li><li>A를 다시 누르면 흩어진다. 0.45 m 밖이 1.5초 이어지면 화음이 2.5초에 걸쳐 잎으로 돌아간다.</li><li>맞댄 채 <b>수신 끊기</b>를 누르면 끊김이 이긴다. 1.5초 무음 뒤 파도가 들어온다.</li></ol><div>지도에서 맞댄 팀은 고리로, 04 공용 모니터에서는 번지는 동그라미로 보인다. 바람(팬 강도)은 세 대가 같은 6초 숨을 쉰다. 위치와 신호 세기는 가정한 값이다.</div></details></div>'''+s[j:]
sub('<span>04　/　실내 리허설　·　3팀 9명</span>','<span>맞대기 시안　/　실내 리허설　·　3팀 9명</span>')

# 맞대기 버튼, 간격 슬라이더 하한
sub('<nav><button id=block class=on>차폐 켬</button><button id=door>유리문 닫힘</button></nav>',
    '<nav><button id=block class=on>차폐 켬</button><button id=door>유리문 닫힘</button></nav>\n<nav>맞대기 <button id=t0>A</button><button id=t1>B</button><button id=t2>C</button><small id=hudstate></small></nav>')

# 규칙 한 줄
sub("const rule={far:2,close:.8,silence:1.5,rise:4,back:3,margin:3}",
    "// 맞대기 제안: 세 사람이 서로 touch m 안에 hold초 → 시작, 누구든 untouch m 밖에 release초 → 끝. bloom초에 피고 fade초에 지고, 바람은 breath초 숨.\nconst rule={far:2,close:.8,silence:1.5,rise:4,back:3,margin:3,touch:.3,untouch:.45,hold:1,release:1.5,bloom:3,fade:2.5,breath:6,squeeze:.12}")

# 팀별 간격
sub("let link=Array(9).fill(null),lines=new Map()",
    "let link=Array(9).fill(null),lines=new Map()\nlet press=[0,0,0],squeeze=[0,0,0],hud=[0,1,2].map(()=>({on:false,acc:0,at:-1e9,off:-1e9,last:0})),env=[0,0,0]\nconst ease=x=>{x=clamp(x,0,1);return x*x*(3-2*x)},teamSpread=k=>mix(spread,rule.squeeze,ease(squeeze[k]))")
sub("return at('s',clamp(s+((i%3-1)*spread+offsets[i])",
    "return at('s',clamp(s+((i%3-1)*teamSpread(Math.floor(i/3))+offsets[i])")
sub("let key=[room,cfg.n,cfg.block,cfg.open,cfg.limit,spread,i%3,offsets[i]].join()",
    "let key=[room,cfg.n,cfg.block,cfg.open,cfg.limit,teamSpread(Math.floor(i/3)).toFixed(2),i%3,offsets[i]].join()")

# decide: 끊김이 먼저, 연결돼 있으면 맞대기가 조각 누락보다 먼저
sub(" q.water=r.water;r.fan=.6*r.water\n}",
''' r.fan=.6*r.water
 let he=env[r.team],h=hud[r.team]
 if(q.on&&he>0){
 r.loss=h.on?0:r.loss*(1-he);r.water*=1-.7*he;r.leaf=mix(r.leaf,1,he);r.glitch*=1-he
 r.fan=mix(r.fan,.45+.15*Math.sin(2*pi*(now-h.at)/1000/rule.breath-pi/2),he)
 r.phase=h.on?(he<.99?'공명 피는 중':'공명'):'공명 풀림'
 }
 q.water=r.water
}''')

# simulate: 팀마다 세 사람의 가장 먼 쌍을 보고 맞댐을 판정한다 (실제 시간 기준, 50~100 ms마다)
sub(" let sum=0\n for(let r of rows)if(!r.active)link[r.i]=null",
''' for(let k=0;k<3;k++){
 let m=rows.slice(3*k,3*k+3),all=m.every(x=>x.active),h=hud[k],dt=clamp((now-h.last)/1000,0,.3)
 let far=all?Math.max(dist(m[0].p,m[1].p),dist(m[1].p,m[2].p),dist(m[0].p,m[2].p)):99
 h.last=now;h.far=far
 if(!h.on){h.acc=all&&far<rule.touch?h.acc+dt:0;if(h.acc>=rule.hold){h.on=true;h.at=now;h.acc=0}}
 else{h.acc=far>rule.untouch?h.acc+dt:0;if(h.acc>=rule.release||!all){h.on=false;h.off=now;h.acc=0}}
 env[k]=mode===2?ease((now-h.at)/1000/rule.bloom)*(h.on?1:1-ease((now-h.off)/1000/rule.fade)):0
 }
 let sum=0
 for(let r of rows)if(!r.active)link[r.i]=null''')

# 지도: 맞댄 팀에 고리
sub(" C.fillStyle='#cad9d4';C.fillText('OUT',190,628)\n}",
''' for(let k=0;k<3;k++)if(env[k]>.01){let m=frames.slice(3*k,3*k+3),c=xy(lerp(m[0].p,m[2].p,.5));C.beginPath();C.arc(c[0],c[1],34+10*Math.sin(performance.now()/1000*2*pi/rule.breath),0,2*pi);C.strokeStyle=colors[k];C.globalAlpha=env[k];C.lineWidth=2;C.stroke();C.globalAlpha=1}
 C.fillStyle='#cad9d4';C.fillText('OUT',190,628)
}''')

# 공용 모니터: 맞댄 팀마다 번지는 동그라미
sub("function monitor(t){\n M.fillStyle='#0b1012';M.fillRect(0,0,512,300)\n if(!shared)return",
'''function monitor(t){
 M.fillStyle='#0b1012';M.fillRect(0,0,512,300)
 for(let k=0;k<3;k++)if(env[k]>.01)for(let j=0;j<5;j++){let r=((t/rule.breath+j/5)%1)*170;M.beginPath();M.arc(128+128*k,150,r,0,2*pi);M.strokeStyle=colors[k];M.globalAlpha=env[k]*(1-r/170)*.8;M.lineWidth=2;M.stroke();M.globalAlpha=1}
 if(!shared)return''')

# 표시
sub(" $('stages').innerHTML=[0,1,2].map(i=>{let a=frames[3*i];return '<span style=\"color:'+colors[i]+'\">'+'ABC'[i]+'팀　'+",
    " $('stages').innerHTML=[0,1,2].map(i=>{let a=frames[3*i];return '<span style=\"color:'+colors[i]+'\">'+'ABC'[i]+'팀'+(hud[i].on?' · 맞댐':'')+'　'+")
sub(" $('play').textContent=playing?'Ⅱ 정지':'▶ 재생'",
''' $('play').textContent=playing?'Ⅱ 정지':'▶ 재생'
 ;[0,1,2].forEach(k=>$('t'+k).classList.toggle('on',!!press[k]))
 {let h=hud[r.team];$('hudstate').textContent=mode<2?'결정안에서만 작동':'ABC'[r.team]+'팀 가장 먼 두 사람 '+(h.far>50?'-':h.far.toFixed(2)+' m')+(h.on?' · 맞댐':h.acc>0?' · '+h.acc.toFixed(1)+'초':'')}''')
sub("'2 m 안에서 잎과 파도가 겹치고, 0.8 m 안에서는 소리 조각이 빠져. 비콘이 끊기면 1.5초 무음 뒤 파도가 들어와.'",
    "'2 m 안에서 잎과 파도가 겹치고, 0.8 m 안에서는 소리 조각이 빠져. 세 사람이 0.3 m 안에 1초 모이면 조각이 채워지고 세 대의 음이 화음이 돼. 비콘이 끊기면 1.5초 무음 뒤 파도가 들어와.'")

# 버튼 동작
sub("$('restore').onclick=()=>{cuts.clear();offsets.fill(0);render()}",
    "$('restore').onclick=()=>{cuts.clear();offsets.fill(0);render()}\nfor(let k=0;k<3;k++)$('t'+k).onclick=()=>{press[k]=press[k]?0:1;if(press[k]&&Math.floor(focusId/3)!==k)focusId=3*k;render()}")

# 소리: 세 대가 화음을 나눠 갖는다. 자기 몫은 그대로, 동료 몫은 거리만큼 작게 (스피커가 밖으로 들리므로)
sub("let ctx,master,chop,slot=0,gains=[],sources=[],names=['잎 효과음','파도 효과음'],listening=false",
    "let ctx,master,chop,slot=0,gains=[],sources=[],names=['잎 효과음','파도 효과음'],listening=false,tones=[]\nconst CHORD=[329.63,493.88,739.99,1108.73,1661.22],OWNER=[0,1,2,0,1]   // E4 B4 F#5 C#6 G#6. 한 대에 두 음, 두 음, 한 음")
sub(" for(let i=0;i<2;i++){let g=ctx.createGain();g.gain.value=0;g.connect(master);gains.push(g);load(i,effect(i))}\n}",
''' for(let i=0;i<2;i++){let g=ctx.createGain();g.gain.value=0;g.connect(master);gains.push(g);load(i,effect(i))}
 for(let f of CHORD){let o=ctx.createOscillator(),v=ctx.createOscillator(),d=ctx.createGain(),g=ctx.createGain();o.frequency.value=f;v.frequency.value=.13+Math.random()*.1;d.gain.value=f*.0015;v.connect(d);d.connect(o.frequency);g.gain.value=0;o.connect(g);g.connect(master);o.start();v.start();tones.push(g)}
}''')
sub(" gains[0].gain.setTargetAtTime(r.leaf,t,.08);gains[1].gain.setTargetAtTime(r.water,t,.08)\n}",
''' gains[0].gain.setTargetAtTime(r.leaf,t,.08);gains[1].gain.setTargetAtTime(r.water,t,.08)
 let e=r.on&&r.active?env[r.team]:0,h=hud[r.team],breath=.75+.25*Math.sin(2*pi*(performance.now()-h.at)/1000/rule.breath-pi/2)
 tones.forEach((g,v)=>{let mate=frames[3*r.team+OWNER[v]],near=mate.i===r.i?1:mate.active&&mate.on?.3/(.3+dist(mate.p,r.p)):0;g.gain.setTargetAtTime(.05*e*near*breath,t,.12)})
}''')

# 다시 그리기 조건: 모이는 중이거나 맞댐이 진행 중이면 계속 그린다
sub(" if(playing){time=Math.min(660+2*gap,time+dt*Number($('speed').value));if(time>=660+2*gap){playing=false;render()}}",
''' if(playing){time=Math.min(660+2*gap,time+dt*Number($('speed').value));if(time>=660+2*gap){playing=false;render()}}
 let moving=false;for(let k=0;k<3;k++){let v=clamp(squeeze[k]+(press[k]?1:-1)*dt/1.5,0,1);if(v!==squeeze[k]){squeeze[k]=v;moving=true}}
 if(moving||hud.some(h=>h.on||h.acc>0||now-h.off<rule.fade*1000+500))render()''')

open(os.path.join(ROOT,'docs','huddle','index.html'),'w',encoding='utf-8').write(s)
print('docs/huddle/index.html',len(s))
