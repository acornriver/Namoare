# 손선풍기 세 대를 맞댔을 때의 이벤트 소리 시안. docs/huddle.html에서 듣는 소리.
# 실행: cd tools/huddle && python3 sound.py        (numpy, scipy 필요. 몇 분 걸린다)
# tools/silence/design.py의 잎·파도·잔향 함수를 그대로 불러 쓴다. 펌웨어 소리가 아니라 방향을 잡기 위한 시안이다.
#
# 세 안 모두 같은 장면에서 시작한다. 한 팀 세 사람이 떨어져 걷다가(잎) 다가오고(겹침) 아주 가까워지고(조각 누락)
# 셋이 손선풍기 머리를 맞댄다. 맞댄 뒤가 안마다 다르다.
#   A 공명   세 대가 화음을 한 음씩 나눠 갖고 있다가, 셋이 모이면 화음이 완성된다
#   B 돌림   잎 조각 하나가 세 손선풍기를 차례로 돌며 점점 빨라지고 울림이 쌓인다
#   C 한 물결 잎이 한꺼번에 들려 올라가다가 세 대에서 같은 파도가 한 번 부서진다
# 듣는 자리는 H11을 든 사람의 귀다. 자기 손선풍기는 가운데, 나머지 둘은 좌우에서 거리만큼 작게 들린다.
# 출력: out/huddle-A.wav, huddle-B.wav, huddle-C.wav, huddle-A-one.wav(H11 한 대만), huddle-A-small-speaker.wav, timeline.json
import numpy as np, wave, json, os, sys
from scipy.signal import fftconvolve

HERE=os.path.dirname(os.path.abspath(__file__))
src=open(os.path.join(HERE,'..','silence','design.py'),encoding='utf-8').read()
cut=src.find('\nLEAF=9.0'); assert cut>0, 'design.py의 함수 부분 끝(LEAF=9.0 줄)을 찾지 못했다'
D={}; exec(compile(src[:cut],'design.py','exec'),D)       # 함수만 불러온다. 샘플을 만드는 아래쪽은 실행하지 않는다
R=D['R']; noise,bp,lp,hp,resonate,grains,shimmer,smooth_rand,pan,db=[D[k] for k in
  'noise bp lp hp resonate grains shimmer smooth_rand pan db'.split()]
D['rng']=np.random.default_rng(20261231); rng=D['rng']
OUT=os.path.join(HERE,'out'); os.makedirs(OUT,exist_ok=True)

# ---------------- 규칙 시작값 (docs/huddle/index.html의 rule과 같다) ----------------
RULE=dict(far=2,close=.8,touch=.3,untouch=.45,hold=1.0,release=1.5)
CHORD=D['CHORD']                          # E4 B4 F#5 C#6 G#6
SPLIT=[[CHORD[0],CHORD[3]],[CHORD[1],CHORD[4]],[(CHORD[2][0],1.0)]]   # 한 대에 두 음, 두 음, 한 음

# ---------------- 장면: 세 사람 사이의 거리 (m) ----------------
SEC=31.0; n=int(SEC*R); t=np.arange(n)/R
def keys(pts):
    xs,ys=zip(*pts); return np.interp(t,xs,ys)
dist=keys([(0,2.6),(5,2.6),(9,.8),(11.5,.62),(12.6,.15),(25,.15),(27.5,1.4),(SEC,1.4)])

def huddle_state(d):
    # 맞댐 판정: 0.3 m 안이 1초 이어지면 시작, 0.45 m 밖이 1.5초 이어지면 끝. 50 ms마다 본다(펌웨어 상태 태스크 주기).
    on=False; acc=0.0; out=np.zeros(n,bool); step=int(.05*R); edges=[]
    for i in range(0,n,step):
        x=d[i]
        if not on: acc=acc+.05 if x<RULE['touch'] else 0
        else: acc=acc+.05 if x>RULE['untouch'] else 0
        if not on and acc>=RULE['hold']: on=True; acc=0; edges.append(('start',i/R))
        elif on and acc>=RULE['release']: on=False; acc=0; edges.append(('end',i/R))
        out[i:i+step]=on
    return out,edges
HUD,EDGES=huddle_state(dist)
H0=[e[1] for e in EDGES if e[0]=='start'][0]; H1=[e[1] for e in EDGES if e[0]=='end'][0]
print('맞댐',f'{H0:.2f}s ~ {H1:.2f}s')

def ease(x): x=np.clip(x,0,1); return x*x*(3-2*x)
def unit(x): return np.clip(x,0,1)
# 결정안 규칙 그대로 (docs/live.html decide): 2 m 안에서 겹침, 0.8 m 안에서 조각 누락
close=unit((RULE['far']-dist)/(RULE['far']-RULE['close']))
LEAF=1-.35*close; WATER=.9*close
LOSS=np.where(dist<RULE['close'],.35+.5*unit((RULE['close']-dist)/.5),0)

# ---------------- 소리 재료 ----------------
def leaves_g(gust,partials,seed):
    # design.leaves와 같은 구성. 돌풍 곡선을 밖에서 받고, 옅은 화음은 그 손선풍기 몫의 음만 쓴다.
    D['rng']=np.random.default_rng(seed)
    m=len(gust); sec=m/R
    lag=np.concatenate([np.full(int(.6*R),gust[0]),gust[:-int(.6*R)]])
    bank=[bp(noise(R*2)[0],c/1.3,c*1.3) for c in np.geomspace(1400,7600,9)]
    near=grains(m,sec,gust,bank,lambda g:6+420*g**2,lambda g:.12+.88*g,.6,6)
    far=lp(grains(m,sec,lag,bank,lambda g:20+500*lag.mean()*g,lambda g:.05+.3*g,.9,4),4200)
    sw=noise(m,2); swish=bp(sw,700,2600)*(.01+.22*gust**1.6)+bp(sw,2600,6000)*(.005+.08*gust**2)
    air=lp(bp(noise(m,2),400,3000),2600)*(.012+.15*gust**1.3)
    near=hp(near+swish*.55+air*.3,200); near=near-.35*hp(near,7500,1); far=hp(far,250)
    tone=shimmer(m,.15+.85*gust,partials)*np.sqrt(np.mean(near**2))*10**(-19/20)
    return near+far*.5,tone

def gust_curve(seed):
    D['rng']=np.random.default_rng(seed)
    g=smooth_rand(n,.28,0,1.0)*.75+smooth_rand(n,1.1,0,1)*.25; g=.04+.96*g**2.2
    k=R//4; return np.convolve(np.pad(g,k,'edge'),np.ones(k)/k,'same')[k:-k]

def gate(loss,seed):
    # live.html fragment()와 같다: 0.6초마다 loss 확률로 0.1~0.3초 조각을 비운다. 8 ms 경사.
    r=np.random.default_rng(seed); g=np.ones(n); s=0.0; e=int(.008*R)
    while s<SEC-.6:
        i=int(s*R)
        if r.random()<loss[i]:
            L=.1+.2*r.random(); a=int((s+.05+r.random()*(.5-L))*R); b=a+int(L*R)
            g[a:a+e]=np.minimum(g[a:a+e],np.linspace(1,0,e)); g[a+e:b-e]=0; g[b-e:b]=np.minimum(g[b-e:b],np.linspace(0,1,e))
        s+=.6
    return g

print('파도 재료...'); D['rng']=np.random.default_rng(7)
SEA,SEATONE=D['sea'](SEC+12,.01)                   # 한 번 만든 바다를 손선풍기마다 다른 위치에서 잘라 쓴다
def sea_for(k): o=int((3+4*k)*R); return SEA[:,o:o+n]+SEATONE[:,o:o+n]

print('잎 재료...')
FANS=[]
for k in range(3):
    lg,tone=leaves_g(gust_curve(100+k),SPLIT[k],200+k)
    FANS.append(dict(leaf=lg,tone=tone,sea=sea_for(k),gate=gate(LOSS,300+k)))
lvl=np.sqrt(np.mean(FANS[0]['leaf'][:,2*R:5*R]**2)); lvl_sea=np.sqrt(np.mean(FANS[0]['sea']**2))
for f in FANS: f['sea']*=lvl/lvl_sea*10**(1.5/20)   # 파도가 잎보다 조금 꽉 차게 (silence 시안과 같은 차이)

HUDENV=ease((t-H0)/3)*(1-ease((t-H1)/2.5))          # 이벤트가 피고 지는 곡선. 3초에 피고 2.5초에 진다
def fan_base(f,huddle_fill=True):
    # 평소 규칙대로의 한 대 소리. 맞댐 동안에는 조각 누락이 멈추고(채워지고) 파도가 물러난다.
    g=f['gate'];
    if huddle_fill: g=g+(1-g)*ease((t-H0)/.4)*(1-ease((t-H1)/.4))
    water=WATER*(1-.7*HUDENV)
    return (f['leaf']*LEAF+f['tone']*LEAF+f['sea']*water)*g

def bowed(freqs,q,seed):
    D['rng']=np.random.default_rng(seed); y=resonate(noise(n,2),[(fr,1) for fr,_ in freqs],q)
    return y/np.sqrt(np.mean(y**2))

# ---------------- A 공명 ----------------
def event_A(k,f):
    base=fan_base(f)
    # 잎 알갱이가 자기 음에 걸려 울리고(공명기), 활로 켠 듯한 긴 음이 그 위에 핀다
    rung=resonate(f['leaf'],[(fr,1) for fr,_ in SPLIT[k]],180); rung*=lvl/np.sqrt(np.mean(rung**2)+1e-12)
    breath=.75+.25*np.sin(2*np.pi*(t-H0)/6.0-np.pi/2)                  # 세 대가 같은 6초 숨으로 (바람도 같은 곡선)
    tone=bowed(SPLIT[k],1400,400+k)*lvl*10**(-4/20)*breath
    return base*(1-.45*HUDENV)+(rung*.55+tone)*HUDENV

# ---------------- B 돌림 ----------------
def event_B(k,f,hops):
    base=fan_base(f)*(1-.5*HUDENV)
    y=np.zeros((2,n)); r=np.random.default_rng(500+k)
    for j,(when,who,lap) in enumerate(hops):
        if who!=k: continue
        i=int(when*R); L=int(R*r.uniform(.05,.09))
        if i+L>=n: continue
        s=f['leaf'][:,i:i+L].copy()*np.hanning(L)
        # 한 바퀴 돌 때마다 공명이 깊어진다: 되먹임이 쌓이는 소리
        q=60+lap*55; ring=resonate(np.pad(s,((0,0),(0,int(.9*R)))),[(fr,1) for fr,_ in SPLIT[k]],q)
        ring*=lvl*2.2/ (np.abs(ring).max()+1e-12)*min(1,.35+.08*lap)
        e=min(n,i+ring.shape[1]); y[:,i:e]+=ring[:,:e-i]
    return base+y

def hop_times():
    # 맞댐 시작부터 0.55초 간격으로 시작해 7초에 걸쳐 0.14초까지 빨라진다. 끝나면 마지막 조각이 네 번 메아리친다.
    out=[]; w=H0; j=0
    while w<H1:
        u=(w-H0)/7; dt=.55*(.14/.55)**min(1,u); out.append((w,j%3,j//3)); w+=dt; j+=1
    last=out[-1]
    for e in range(1,5): out.append((last[0]+.18*e,(last[1]+e)%3,max(0,last[2]-3*e)))
    return out

# ---------------- C 한 물결 ----------------
D['rng']=np.random.default_rng(9)
WAVE,WAVETONE=D['sea'](9.0,3.4)                      # 첫 파도가 3.8초에 부서지도록 만들어진 바다
def event_C(k,f):
    base=fan_base(f)
    lift=ease((t-H0)/3.2)*(1-ease((t-H0-3.6)/.25))   # 3.2초 동안 들려 올라가다가 부서지는 순간 꺼진다
    D['rng']=np.random.default_rng(600+k)
    up=D['sweep_lp'](noise(n,2),600+5400*lift**2)*lift**1.5*lvl*1.8
    w=np.zeros((2,n)); i=int((H0-.2)*R); m=min(WAVE.shape[1],n-i)
    one=(WAVE+WAVETONE)[:,:m]*np.exp(-np.maximum(0,np.arange(m)/R-7.0)/1.2)
    w[:,i:i+m]=one*lvl/np.sqrt(np.mean(WAVE**2))*.5
    duck=1-.85*ease((t-H0)/2.8)*(1-ease((t-H0-6.5)/3))  # 잎은 물결 아래로 잠겼다가 돌아온다
    return base*duck+up+w

# ---------------- 듣는 자리와 공간 ----------------
irRoom=D['reverb_ir'](1.3,2.4,6500)
def air(stems,listen=0):
    # H11 귀 기준. 자기 손선풍기는 0.3 m, 남은 둘은 0.3 m + 사람 사이 거리. 거리만큼 작아지고 좌우로 놓인다.
    out=np.zeros((2,n)); pans=[0,-.55,.55]
    for k,s in enumerate(stems):
        gain=np.ones(n) if k==listen else .3/(.3+dist)
        l,r_=pan(pans[k]); m=s.mean(0)*.6; st=np.stack([s[0]*.4+m*l,s[1]*.4+m*r_])
        out+=st*gain
    wet=np.stack([fftconvolve(out[c],irRoom[c])[:n] for c in range(2)])
    out=out+wet*.22
    out[:,:int(1.5*R)]*=np.linspace(0,1,int(1.5*R)); out[:,-int(2*R):]*=np.linspace(1,0,int(2*R))**1.5
    return out

def norm(x,ref):
    x=x*10**((-22-db(ref))/20); p=np.abs(x).max(); return x*(.89/p if p>.89 else 1)

def write(path,x):
    x=np.clip(x,-1,1); o=wave.open(path,'wb'); o.setnchannels(x.shape[0]); o.setsampwidth(2); o.setframerate(R)
    o.writeframes((x.T*32767).astype('<i2').tobytes()); o.close()

def speaker(s):
    # finish.py의 작은 스피커 흉내를 한 대씩 따로 건다 (스피커는 손선풍기마다 하나)
    from scipy.signal import butter,sosfilt
    m=s.mean(0); m=sosfilt(butter(4,320,'highpass',fs=R,output='sos'),m); m=sosfilt(butter(2,9000,'lowpass',fs=R,output='sos'),m)
    m=m+sosfilt(butter(2,[2000,4500],'bandpass',fs=R,output='sos'),m)*.6; return np.stack([m,m])

print('A...'); A=[event_A(k,f) for k,f in enumerate(FANS)]
print('B...'); HOPS=hop_times(); B=[event_B(k,f,HOPS) for k,f in enumerate(FANS)]
print('C...'); C=[event_C(k,f) for k,f in enumerate(FANS)]
ref=air([fan_base(f) for f in FANS])[:,2*R:5*R]        # 모든 파일을 같은 잎 크기에 맞춘다
gain=10**((-22-db(ref))/20)
def save(name,x):
    x=x*gain
    # 잎 알갱이의 짧은 피크만 부드럽게 누른다. -6 dBFS 위에서만 작동해서 소리 크기는 파일끼리 같게 남는다
    k=.5; a=np.abs(x); x=np.where(a>k,np.sign(x)*(k+(1-k)*np.tanh((a-k)/(1-k))),x)*.89
    write(os.path.join(OUT,name),x); print('  ',name,f'{x.shape[1]/R:.1f}s 잎 {db(x[:,2*R:5*R]):.1f} 맞댐 {db(x[:,int((H0+3)*R):int((H1-1)*R)]):.1f} dB')
save('huddle-A.wav',air(A)); save('huddle-B.wav',air(B)); save('huddle-C.wav',air(C))
save('huddle-A-one.wav',air([A[0],A[1]*0,A[2]*0]))
sm=air([speaker(s) for s in A]); sm=np.tanh(sm*gain*2.2)/2.2/gain; save('huddle-A-small-speaker.wav',sm)
def cross(x,sign):
    i=np.argmax(dist<x) if sign>0 else int(H0*R)+np.argmax(dist[int(H0*R):]>x); return round(i/R,2)
json.dump(dict(sec=SEC,huddle=[round(H0,2),round(H1,2)],rule=RULE,
  marks=[[0,'잎'],[5,'다가옴, 겹침'],[9,'0.8 m 안, 조각 누락'],[cross(RULE['touch'],1),'0.3 m 안, 맞댐'],[round(H0,2),'이벤트 시작'],
         [cross(RULE['untouch'],-1),'0.45 m 밖, 떨어짐'],[round(H1,2),'이벤트 끝']]),
  open(os.path.join(OUT,'timeline.json'),'w'),ensure_ascii=False,indent=1)
