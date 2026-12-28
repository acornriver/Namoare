# 무음 길이 비교 샘플(음향 작업 버전)을 만든다. docs/silence.html에서 듣는 소리.
# 실행: cd tools/silence && mkdir -p out2 && python3 design.py && python3 finish.py   (numpy, scipy 필요)
# 잎 9초 -> 무음 0.5/1.5/3초 -> 파도 13초. 48 kHz 스테레오 WAV를 out2/에 쓴다. 펌웨어 소리가 아니라 방향을 잡기 위한 시안이다.
# NAMOARE silence-length samples, sound-design version. 48 kHz stereo.
import numpy as np, wave, sys
from scipy.signal import butter, sosfilt, fftconvolve, lfilter
R=48000
rng=np.random.default_rng(20261229)

def bp(x,lo,hi,o=2): return sosfilt(butter(o,[lo,hi],'bandpass',fs=R,output='sos'),x,axis=-1)
def lp(x,f,o=2): return sosfilt(butter(o,f,'lowpass',fs=R,output='sos'),x,axis=-1)
def hp(x,f,o=2): return sosfilt(butter(o,f,'highpass',fs=R,output='sos'),x,axis=-1)
def noise(n,ch=1): return rng.standard_normal((ch,n))
def smooth_rand(n,rate,lo=0,hi=1):
    # slow random curve: random points every 1/rate s, cosine interpolation
    k=int(n/R*rate)+3; pts=rng.uniform(lo,hi,k); t=np.arange(n)/R*rate; i=t.astype(int); f=t-i
    f=(1-np.cos(np.pi*f))/2; return pts[i]*(1-f)+pts[i+1]*f
def pan(p): # p -1..1 -> (L,R) constant power
    a=(p+1)*np.pi/4; return np.cos(a),np.sin(a)
def db(x): return 20*np.log10(np.sqrt(np.mean(x**2))+1e-12)

def reverb_ir(rt60,dur,bright):
    n=int(dur*R); t=np.arange(n)/R; env=10**(-3*t/rt60)
    ir=noise(n,2)*env
    # darken the tail over time: blend toward lowpassed copy
    dark=lp(ir,bright*0.25); w=np.clip(t/rt60,0,1)
    ir=ir*(1-w)+dark*w; ir=lp(ir,bright)
    # a few early reflections
    for d,g in [(.011,.5),(.017,.4),(.023,.35),(.031,.3),(.043,.22)]:
        j=int(d*R); ir[0,j]+=g*rng.choice([-1,1]); ir[1,j+int(.002*R)]+=g*rng.choice([-1,1])
    ir[:, :int(.004*R)]*=np.linspace(0,1,int(.004*R))
    return ir/np.sqrt((ir**2).sum(axis=1,keepdims=True))

def resonate(x,freqs,q):
    # bank of resonant bandpasses (two-pole), the "tuned space" motif
    y=np.zeros_like(x)
    for f,g in freqs:
        w=2*np.pi*f/R; r=1-w/(2*q); b=[(1-r*r)/2,0,-(1-r*r)/2]; a=[1,-2*r*np.cos(w),r*r]
        y+=g*lfilter(b,a,x,axis=-1)
    return y

CHORD=[(329.63,1.0),(493.88,.85),(739.99,.7),(1108.73,.5),(1661.22,.35)]  # E4 B4 F#5 C#6 G#6, stacked fifths

# ---------------- leaves ----------------
def shimmer(n,drive,partials,q=360):
    # each partial of the chord breathes on its own, and only blooms when drive is high
    y=np.zeros((2,n))
    for f,g in partials:
        p=resonate(noise(n,2),[(f,1)],q); p/=np.sqrt(np.mean(p**2))
        own=smooth_rand(n,rng.uniform(.12,.3),0,1)**2
        y+=p*g*own*drive
    return y/np.sqrt(np.mean(y**2)+1e-12)

def grains(n,sec,gust,bank,rate_fn,amp_fn,spread,cluster):
    out=np.zeros((2,n)); t=0.0
    while t<sec:
        g=gust[min(int(t*R),n-1)]
        t+=rng.exponential(1/rate_fn(g))
        i0=int(t*R)
        if i0>=n: break
        # a leaf flutter: a short burst of a few touches, slightly falling in pitch and level
        k=rng.integers(1,cluster+1) if rng.random()<.35+.5*g else 1
        band=int(np.clip(rng.normal(1.5+4.5*g,1.4),0,len(bank)-1)); p=np.clip(rng.normal(0,spread),-1,1)
        base=amp_fn(g)*rng.random()**1.6
        for j in range(k):
            i=i0+int(j*R*rng.uniform(.008,.03)); 
            if i>=n: break
            L=int(R*rng.uniform(.004,.022)); src=bank[max(0,band-(j>1))]
            s=rng.integers(0,len(src)-L); seg=src[s:s+L].copy()
            att=max(4,int(L*.1)); env=np.exp(-np.arange(L)/(L*rng.uniform(.18,.32))); env[:att]*=np.linspace(0,1,att)
            e=min(n,i+L); seg=seg[:e-i]*env[:e-i]*base*(.85**j)
            l,r_=pan(np.clip(p+rng.normal(0,.08),-1,1))
            out[0,i:e]+=seg*l; out[1,i:e]+=seg*r_
    return out

def leaves(sec):
    n=int(sec*R)
    gust=smooth_rand(n,.28,0,1.0)*.75+smooth_rand(n,1.1,0,1)*.25
    gust=.04+.96*gust**2.2
    gust=np.convolve(np.pad(gust,R//4,'edge'),np.ones(R//4)/(R//4),'same')[R//4:-R//4]
    lag=np.concatenate([np.full(int(.6*R),gust[0]),gust[:-int(.6*R)]])   # far trees answer a moment later
    bank=[bp(noise(R*2)[0],c/1.3,c*1.3) for c in np.geomspace(1400,7600,9)]
    near=grains(n,sec,gust,bank,lambda g:6+420*g**2,lambda g:.12+.88*g,.6,6)
    far=grains(n,sec,lag,bank,lambda g:20+500*lag.mean()*g,lambda g:.05+.3*g,.9,4)
    far=lp(far,4200)
    # swish: the whole crown moving, a soft band that opens with the gust
    sw=noise(n,2); swish=bp(sw,700,2600)*(.01+.22*gust**1.6)+bp(sw,2600,6000)*(.005+.08*gust**2)
    air=lp(bp(noise(n,2),400,3000),2600)*(.012+.15*gust**1.3)
    near=near+swish*.55+air*.3
    # tilt: keep the top airy but not hissy
    near=hp(near,200); near=near-.35*hp(near,7500,1); far=hp(far,250)
    drive=(.15+.85*gust)
    tone=shimmer(n,drive,CHORD)*np.sqrt(np.mean(near**2))*10**(-19/20)
    return near,far,tone,gust

# ---------------- sea ----------------
def sweep_lp(x,fc):
    # two cascaded one-pole lowpasses with a cutoff that moves per sample (updated every 32 samples)
    y=np.zeros_like(x); z1=np.zeros(x.shape[0]); z2=np.zeros(x.shape[0]); B=32
    for i in range(0,x.shape[1],B):
        a=1-np.exp(-2*np.pi*fc[i]/R)
        for j in range(i,min(i+B,x.shape[1])):
            z1+=a*(x[:,j]-z1); z2+=a*(z1-z2); y[:,j]=z2
    return y

def sea(sec,fade_in):
    n=int(sec*R); t=np.arange(n)/R
    bands={k:noise(n,2) for k in ['sub','low','mid','high','air']}
    sub=lp(bands['sub'],90,4)
    low=bp(bands['low'],90,380)
    mid=bp(bands['mid'],380,1500)
    high=bp(bands['high'],1500,5500)
    air=bp(bands['air'],5500,12000)
    E={k:np.zeros(n) for k in ['sub','low','mid','high','air','foam']}
    PAN=np.zeros(n)
    # wave events: first one starts approaching right as the fade-in begins
    first=True; start=0
    while start<sec:
        T=rng.uniform(6.6,8.2)          # period
        rise=rng.uniform(2.4,3.0); back=T-rise+rng.uniform(.8,1.8)
        big=rng.uniform(.7,1.0)
        if first: start=3.8-rise; big=.85; first=False   # first break lands as the fade-in ends
        u=t-start
        a=np.clip(u/rise,0,1); a=a**2.2*(u>=0)                 # approach
        d=np.where(u>rise,np.exp(-(u-rise)/(back*.38)),1.0)    # break and backwash
        env=a*d*big
        crest=np.exp(-((u-rise-.15)/.35)**2)*big                # the break itself
        wash=np.where(u>rise,np.clip((u-rise)/.4,0,1)*np.exp(-(u-rise)/(back*.5)),0)*big
        E['sub']+=env*1.2; E['low']+=env*1.3; E['mid']+=env*.6+crest*.8
        E['high']+=crest*.9+wash*.35; E['air']+=crest*.5+wash*.3; E['foam']+=wash
        p0=rng.uniform(-.6,.6); PAN+=np.where((u>=0)&(u<T),p0+np.clip(u/T,0,1)*rng.uniform(-.5,.5),0)
        start+=T
    bed=.24+.05*smooth_rand(n,.15)   # distant sea, never fully empty
    for k in ['sub','low','mid']: E[k]=E[k]+bed*(1 if k!='mid' else .4)
    body=sub*E['sub']*1.3+low*E['low']*1.1+mid*E['mid']*.75+high*E['high']*.4+air*E['air']*.12
    # foam: tiny bubble crackle in the backwash
    foam=np.zeros((2,n)); bank=[bp(noise(R)[0],c/1.3,c*1.3) for c in np.geomspace(2500,9000,6)]
    k=0.0
    while k<sec:
        dens=E['foam'][min(int(k*R),n-1)]
        k+=rng.exponential(1/(5+900*dens))
        i=int(k*R)
        if i>=n: break
        L=int(R*rng.uniform(.0015,.006)); src=bank[rng.integers(6)]; s=rng.integers(0,len(src)-L)
        seg=src[s:s+L]*np.exp(-np.arange(L)/(L*.25))*rng.random()**2*.35
        l,r_=pan(rng.uniform(-.8,.8)); e=min(n,i+L)
        foam[0,i:e]+=seg[:e-i]*l; foam[1,i:e]+=seg[:e-i]*r_
    # gentle per-wave panning of the upper layers
    l,r_=pan(np.clip(PAN,-1,1)); upper=np.stack([body[0]*l*1.2,body[1]*r_*1.2])
    lowpart=sub*E['sub']*1.3+low*E['low']*1.1
    mix=lowpart+(upper-lowpart*np.stack([l*1.2,r_*1.2]))+lp(foam,7000)
    # the roar of the break: broadband noise through a lowpass that opens with the wave
    curve=np.clip(E['mid']/E['mid'].max(),0,1)
    fc=280+5200*curve**1.6
    mix=mix+sweep_lp(noise(n,2),fc)*(curve**1.2)[None]*.9
    # backwash: pebbles and shells rolled back by the water
    peb=np.zeros((2,n)); pb=[bp(noise(R)[0],c/1.25,c*1.25) for c in np.geomspace(900,3200,5)]
    wsh=np.concatenate([np.zeros(int(.5*R)),E['foam'][:-int(.5*R)]]); k=0.0
    while k<sec:
        d=wsh[min(int(k*R),n-1)]; k+=rng.exponential(1/(3+260*d**1.5)); i=int(k*R)
        if i>=n: break
        L=int(R*rng.uniform(.002,.01)); src=pb[rng.integers(5)]; s0=rng.integers(0,len(src)-L)
        seg=src[s0:s0+L]*np.exp(-np.arange(L)/(L*.2))*rng.random()**1.8*.6
        l2,r2=pan(rng.uniform(-.7,.7)); e=min(n,i+L); peb[0,i:e]+=seg[:e-i]*l2; peb[1,i:e]+=seg[:e-i]*r2
    mix=mix+peb*.5
    spray=np.clip(E['high']/E['high'].max(),0,1)
    tone=shimmer(n,.2+.8*spray,CHORD)*np.sqrt(np.mean(mix**2))*10**(-20/20)  # the same chord, caught in the spray
    # fade-in: smooth ease over fade_in seconds
    f=np.clip(t/fade_in,0,1)**.4   # sea is there from the first moment, then grows
    return mix*f,tone*f

def master(x):
    x=x/np.max(np.abs(x))*.98
    return np.tanh(x*1.1)/np.tanh(1.1)

def write(path,x):
    x=np.clip(x,-1,1); o=wave.open(path,'wb'); o.setnchannels(x.shape[0]); o.setsampwidth(2); o.setframerate(R)
    o.writeframes((x.T*32767).astype('<i2').tobytes()); o.close()


# ---------------- glitch ----------------
grng=np.random.default_rng(1229)
def ramp(L,ms=2.5):
    w=np.ones(L); r=min(L//2,int(ms/1000*R)); 
    if r>0: w[:r]=np.linspace(0,1,r); w[-r:]=np.linspace(1,0,r)
    return w
def put(x,i,seg):
    # crossfade a replacement segment into x at i
    L=min(seg.shape[1],x.shape[1]-i)
    if L<=8: return
    w=ramp(L); x[:,i:i+L]=x[:,i:i+L]*(1-w)+seg[:,:L]*w
def g_drop(x,i,L): put(x,i,np.zeros((2,L)))
def g_stutter(x,i,L):
    seg=x[:,i:i+int(R*grng.uniform(.02,.07))].copy(); k=int(np.ceil(L/max(1,seg.shape[1])))
    seg=seg*ramp(seg.shape[1],1.5); rep=np.concatenate([seg*(.92**j) for j in range(k)],axis=1)[:,:L]; put(x,i,rep)
def g_crush(x,i,L):
    seg=x[:,i:i+L].copy(); h=int(grng.choice([4,6,8,12,16])); bits=grng.choice([4,5,6])
    seg=np.repeat(seg[:,::h],h,axis=1)[:,:seg.shape[1]]; q=2**(bits-1); seg=np.round(seg*q)/q; put(x,i,seg*1.1)
def g_freeze(x,i,L):
    g=int(R*grng.uniform(.006,.016)); grain=x[:,i:i+g].copy()*np.hanning(g)
    hop=g//2; out=np.zeros((2,L+g))
    for j in range(0,L,hop): out[:,j:j+g]+=grain
    put(x,i,out[:,:L]*.8)
def g_flip(x,i,L): put(x,i,x[:,i:i+L][::-1].copy())
def g_reverse(x,i,L): put(x,i,x[:,i:i+L][:,::-1].copy())
def glitch(x,rate_fn,len_fn,kinds,weights,until):
    t=.3
    while True:
        t+=grng.exponential(1/rate_fn(t))
        if t>=until: break
        i=int(t*R); L=int(len_fn(t)*R)
        if i+L>=x.shape[1]: continue
        k=grng.choice(len(kinds),p=np.array(weights)/sum(weights)); kinds[k](x,i,L)

LEAF=9.0; SEA=13.0; WAVE_IN=4.0
lnear,lfar,ltone,_=leaves(LEAF)
irL=reverb_ir(1.1,2.0,7000); irS=reverb_ir(2.4,4.0,6000)
lwet=np.stack([fftconvolve(lnear[c]*.6+lfar[c]*1.6+ltone[c]*1.8,irL[c])[:lnear.shape[1]] for c in range(2)])
leafmix=lnear+lfar*.5+ltone+lwet*.33
# fade in at the very start, and the cut: everything (dry + reverb) goes in 60 ms
leafmix[:,:int(1.2*R)]*=np.linspace(0,1,int(1.2*R))
# the signal weakens: the leaves start to break up, rarely at first, then more and more before the cut
glitch(leafmix,lambda t:.35+7*(t/LEAF)**3,lambda t:grng.uniform(.03,.09)+.12*(t/LEAF)**2*grng.random(),
       [g_drop,g_stutter,g_crush,g_freeze,g_flip],[.32,.3,.2,.1,.08],LEAF-.3)
# last breath: the final fragment repeats, quieter each time, then everything goes
tail=int(.3*R); frag=leafmix[:,-tail-int(.045*R):-tail].copy()*ramp(int(.045*R),1.5)
rep=np.concatenate([frag*(.78**j) for j in range(8)],axis=1)[:,:tail]; leafmix[:,-tail:]=rep
cut=int(.02*R); leafmix[:,-cut:]*=np.cos(np.linspace(0,np.pi/2,cut))**2
smix,stone=sea(SEA,WAVE_IN)
swet=np.stack([fftconvolve(smix[c]+stone[c],irS[c])[:smix.shape[1]] for c in range(2)])
seamix=smix+stone+swet*.38
# residue of the loss: a few digital scars in the sea, most near its start, thinning out
glitch(seamix,lambda t:.2+1.4*np.exp(-((t-3)/2.2)**2),lambda t:grng.uniform(.05,.16),
       [g_crush,g_reverse,g_stutter,g_drop,g_freeze],[.3,.25,.2,.15,.1],SEA-3)
on=int(.15*R); seamix[:,:on]*=(1-np.cos(np.linspace(0,np.pi,on)))/2   # no click as the sea comes in
seamix[:,-int(2.5*R):]*=np.linspace(1,0,int(2.5*R))**1.5
# levels: leaves and full sea sit close together, sea a touch fuller
leafmix*=10**((-23-db(leafmix[:,int(2*R):]))/20)
seamix*=10**((-21-db(seamix[:,int(6*R):int(11*R)]))/20)
peak=max(np.abs(leafmix).max(),np.abs(seamix).max())
g=.89/peak if peak>.89 else 1
leafmix*=g; seamix*=g
np.save('leaf.npy',leafmix); np.save('sea.npy',seamix)
for s,name in [(.5,'0.5s'),(1.5,'1.5s'),(3.0,'3s')]:
    x=np.concatenate([leafmix,np.zeros((2,int(s*R))),seamix],axis=1)
    write(f'out2/namoare-silence-{name}.wav',master(x) if False else x)
    print(name,f"{x.shape[1]/R:.1f}s peak {20*np.log10(np.abs(x).max()):.1f} leaf {db(leafmix[:,2*R:]):.1f} sea {db(seamix[:,6*R:11*R]):.1f}")
