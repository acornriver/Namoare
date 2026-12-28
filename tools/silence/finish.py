# design.py가 만든 세 파일을 삐 소리 1/2/3번으로 이어 붙이고, 작은 스피커 하나로 들을 때를 흉내 낸 파일을 만든다.
import numpy as np, wave
from scipy.signal import butter, sosfilt
R=48000
def load(p):
    w=wave.open(p); return (np.frombuffer(w.readframes(w.getnframes()),'<i2').reshape(-1,w.getnchannels()).T/32768).astype(np.float64)
def write(p,x):
    x=np.clip(x,-1,1); o=wave.open(p,'wb'); o.setnchannels(x.shape[0]); o.setsampwidth(2); o.setframerate(R); o.writeframes((x.T*32767).astype('<i2').tobytes()); o.close()
names=['0.5s','1.5s','3s']; X=[load(f'out2/namoare-silence-{n}.wav') for n in names]
def beeps(k):
    t=np.arange(int(.12*R))/R; b=.18*np.sin(2*np.pi*880*t)*np.minimum(1,np.minimum(t,t[::-1])/.01)
    seq=np.concatenate(sum([[b,np.zeros(int(.18*R))] for _ in range(k)],[])); return np.stack([seq,seq])
parts=[]
for k,x in enumerate(X,1): parts+=[beeps(k),np.zeros((2,int(1.5*R))),x,np.zeros((2,int(2.5*R)))]
write('out2/namoare-silence-all.wav',np.concatenate(parts,axis=1))
# small speaker preview: mono, no lows below ~300 Hz, small-cone presence bump, soft top
def speaker(x):
    m=x.mean(0)
    m=sosfilt(butter(4,320,'highpass',fs=R,output='sos'),m)
    m=sosfilt(butter(2,9000,'lowpass',fs=R,output='sos'),m)
    pres=sosfilt(butter(2,[2000,4500],'bandpass',fs=R,output='sos'),m); m=m+pres*.6
    m=np.tanh(m*2.2)/2.2; m*=.89/np.abs(m).max(); return np.stack([m,m])
write('out2/namoare-silence-1.5s-small-speaker.wav',speaker(X[1]))
