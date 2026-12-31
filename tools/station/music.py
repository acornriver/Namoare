# 설명 영상 음악. 새로 합성한 곡이다 (샘플, 기존 곡 없음).
# 결: 사인파·클릭·짧은 높은 음의 데이터 음향 + 드문 피아노와 긴 드론의 앰비언스.
# 영상의 explain-timeline.json을 읽어 무늬 상태에 맞춰 움직인다.
#   거점이 받은 사람 수와 진하기 → 드론과 데이터 층의 크기
#   누가 끊겨 무음이 되면 → 음악 전체를 갑자기 비운다 (1.5초)
#   조각 누락 → 데이터 층이 0.1~0.3초 단위로 끊기고 비트가 거칠어진다
#   파도(water) → 걸러진 잡음이 밀려온다
# 사용: python3 music.py out/explain-timeline.json out/explain-music.wav
import json, sys
import numpy as np

SR = 48000
rng = np.random.default_rng(20261231)
tl = json.load(open(sys.argv[1]))
fr = tl['frames']; FPS = tl['fps']
dur = len(fr) / FPS + 1.0
N = int(dur * SR)
t = np.arange(N) / SR

def ctrl(fn):
    """프레임별 값을 오디오 길이로 늘린다."""
    v = np.array([fn(f) for f in fr] + [fn(fr[-1])], dtype=float)
    x = np.arange(len(v)) / FPS
    return np.interp(t, x, v)

def smooth(x, sec):
    a = 1 - np.exp(-1 / (SR * sec))
    # 다운샘플해서 한 극 저역 통과 후 다시 늘린다 (빠르게)
    step = 64; y = x[::step].copy(); out = np.empty_like(y); s = y[0]
    for i, v in enumerate(y):
        s += (v - s) * (1 - (1 - a) ** step); out[i] = s
    return np.interp(np.arange(len(x)), np.arange(len(out)) * step, out)

part = [f['part'] for f in fr]
def in_part(names): return ctrl(lambda f: 1.0 if f['part'] in names else 0.0)
fade = ctrl(lambda f: f['fade'])
presence = ctrl(lambda f: sum(s['show'] for s in f['slots']) / 3)
water = ctrl(lambda f: max([s['water'] for s in f['slots'] if s['id']] or [0]))
frag = ctrl(lambda f: max([s['frag'] for s in f['slots']] or [0]))
split = ctrl(lambda f: np.mean([s['split'] for s in f['slots'] if s['id']] or [0]))
intro = smooth(in_part({'title', 'idea', 'rules', 'end'}), .8)
data_on = smooth(in_part({'pass', 'leave'}), 1.5)

# 무음: 어떤 자리가 '무음'으로 바뀐 순간부터 1.5초 동안 전부 비운다
mute = np.ones(N)
prev = {}
for i, f in enumerate(fr):
    for s in f['slots']:
        if s['id'] and s['state'] == '무음' and prev.get(s['id']) != '무음':
            a = int(i / FPS * SR); b = a + int(1.5 * SR)
            mute[a:b] = 0
        prev[s['id']] = s['state']
mute_s = mute.copy()
# 들어갈 때는 즉시(5 ms), 나올 때는 0.3초
k_in = int(.005 * SR)
edges = np.flatnonzero(np.diff(mute) != 0)
for e in edges:
    if mute[e] == 1 and mute[e + 1] == 0:
        mute_s[max(0, e - k_in):e + 1] = np.linspace(1, 0, min(k_in, e) + 1)
    else:
        n = int(.3 * SR); seg = np.linspace(0, 1, n); mute_s[e + 1:e + 1 + n] = seg[:len(mute_s[e + 1:e + 1 + n])]

def mtof(m): return 440 * 2 ** ((m - 69) / 12)

# 1. 드론: A-E-B-F#-C# (잎 소리의 화음과 같은 줄), 느린 맥놀이
drone = np.zeros((N, 2))
for j, (m, amp) in enumerate([(33, .5), (40, .38), (47, .3), (54, .2), (61, .12), (68, .06)]):
    f0 = mtof(m)
    for ch, det in enumerate((-.11, .13)):
        lfo = .6 + .4 * np.sin(2 * np.pi * (.031 + .007 * j) * t + j)
        drone[:, ch] += amp * lfo * np.sin(2 * np.pi * (f0 + det * (1 + j * .3)) * t + rng.uniform(0, 6))
drone *= (.22 + .5 * presence)[:, None] * (.55 + .45 * (1 - split))[:, None]

# 2. 피아노: 드문 음, 부드러운 타건
def piano_note(f0, vel, length=7.0):
    n = int(length * SR); tt = np.arange(n) / SR; y = np.zeros(n)
    B = .00035
    for k in range(1, 10):
        fk = f0 * k * np.sqrt(1 + B * k * k)
        if fk > SR / 2.2: break
        dec = 2.8 / (1 + .55 * (k - 1)) * (220 / max(f0, 110)) ** .3
        y += (1 / k ** 1.5) * np.exp(-tt / dec) * np.sin(2 * np.pi * fk * tt + rng.uniform(0, 6))
    att = np.minimum(1, tt / .006)
    hammer = rng.normal(0, 1, n) * np.exp(-tt / .012) * .02
    return (y * att + hammer) * vel

scale = [57, 61, 64, 66, 68, 69, 71, 73, 76, 78, 80]   # A 리디안에 가까운 음들
piano = np.zeros((N, 2))
tp = 1.2
while tp < dur - 4:
    dens = float(np.interp(tp, t[::SR // 10], intro[::SR // 10]))
    gap = rng.uniform(2.2, 4.2) if dens > .5 else rng.uniform(4.5, 8.0)
    notes = [rng.choice(scale)]
    if rng.random() < .35: notes.append(notes[0] - rng.choice([5, 7, 12]))
    for k, mnote in enumerate(notes):
        y = piano_note(mtof(mnote), (.5 if dens > .5 else .28) * rng.uniform(.7, 1.0))
        a = int((tp + k * rng.uniform(.0, .09)) * SR); b = min(N, a + len(y))
        pan = rng.uniform(-.5, .5)
        piano[a:b, 0] += y[:b - a] * (1 - pan) * .5
        piano[a:b, 1] += y[:b - a] * (1 + pan) * .5
    tp += gap

# 3. 데이터 층: 10 Hz 보고마다 작은 클릭, 높은 사인 신호, 낮은 맥박
data = np.zeros((N, 2))
for i, f in enumerate(fr):
    if i % 3: continue                       # 10 Hz
    ids = [s for s in f['slots'] if s['id'] and s['show'] > .05]
    a = int(i / FPS * SR)
    for s in ids:
        pan = (s['id'] - 15) / 6
        L = int(.0016 * SR); click = rng.normal(0, 1, L) * np.exp(-np.arange(L) / (L / 5)) * .12 * s['show']
        b = min(N, a + L)
        data[a:b, 0] += click[:b - a] * (1 - pan); data[a:b, 1] += click[:b - a] * (1 + pan)
# 높은 사인: 120 BPM 16분 격자, 신호 세기가 약할수록 음이 높고 촘촘해진다
step = 60 / 120 / 4
for k in range(int(dur / step)):
    tk = k * step; i = min(len(fr) - 1, int(tk * FPS)); f = fr[i]
    ids = [s for s in f['slots'] if s['id'] and s['show'] > .1]
    if not ids or f['part'] not in ('pass', 'leave'): continue
    sp = np.mean([s['split'] for s in ids])
    if rng.random() > .25 + .55 * sp: continue
    fhz = rng.choice([9600, 10800, 12000, 14400]) * (1 + .5 * sp * rng.random())
    L = int(rng.choice([.012, .025, .05]) * SR); tt = np.arange(L) / SR
    y = np.sin(2 * np.pi * fhz * tt) * np.minimum(1, np.minimum(tt, tt[::-1]) / .0015) * .05
    a = int(tk * SR); b = min(N, a + L); ch = rng.integers(0, 2)
    data[a:b, ch] += y[:b - a]
# 낮은 맥박 (2초마다 45 Hz)
for k in range(int(dur / 2)):
    a = int(k * 2 * SR); L = int(.6 * SR); tt = np.arange(L) / SR
    y = np.sin(2 * np.pi * 45 * tt) * np.exp(-tt / .18) * .35
    b = min(N, a + L); data[a:b] += y[:b - a, None]
data *= (data_on * (.25 + .75 * presence))[:, None]

# 조각 누락: 데이터 층과 드론을 0.1~0.3초 조각으로 끊고 거칠게
gate = np.ones(N); tg = 0.0
while tg < dur:
    d = rng.uniform(.1, .3); a = int(tg * SR); b = min(N, int((tg + d) * SR))
    fv = frag[a] if a < N else 0
    if fv > 0 and rng.random() < fv * .7: gate[a:b] = 0
    tg += d
gate = smooth(gate, .004)
crush = np.round(data * 24) / 24
data = data * (1 - (frag > 0)[:, None] * .6) + crush * ((frag > 0)[:, None] * .6)
data *= gate[:, None]; drone *= (1 - (1 - gate) * .7)[:, None]

# 4. 파도: 걸러진 잡음이 밀려온다
def band_noise(lo, hi, n):
    X = np.fft.rfft(rng.normal(0, 1, n)); fq = np.fft.rfftfreq(n, 1 / SR)
    X *= np.exp(-.5 * ((np.log(np.maximum(fq, 1)) - np.log(np.sqrt(lo * hi))) / (np.log(hi / lo) / 2)) ** 2)
    y = np.fft.irfft(X, n); return y / np.abs(y).max()
waves = np.stack([band_noise(180, 2400, N), band_noise(180, 2400, N)], 1)
swell = (.5 + .5 * np.sin(2 * np.pi * t / 7.0 - np.pi / 2)) ** 1.5
waves *= (np.clip((water - .4) / .6, 0, 1) ** 1.5 * (.35 + .65 * swell) * .22)[:, None]

# 반향 (지수 감쇠 잡음 IR, FFT)
def reverb(x, sec, mix):
    L = int(sec * SR); ir = rng.normal(0, 1, (L, 2)) * np.exp(-np.arange(L) / (L / 6.5))[:, None]
    ir[:int(.02 * SR)] *= np.linspace(0, 1, int(.02 * SR))[:, None]; ir /= np.sqrt((ir ** 2).sum(0))
    n = 1 << int(np.ceil(np.log2(len(x) + L)))
    y = np.stack([np.fft.irfft(np.fft.rfft(x[:, c], n) * np.fft.rfft(ir[:, c], n), n)[:len(x)] for c in range(2)], 1)
    return x * (1 - mix) + y * mix

piano = reverb(piano * (.35 + .65 * intro)[:, None], 4.5, .45)
drone = reverb(drone, 3.0, .35)
data = reverb(data, 1.2, .18)
mix = .5 * drone + .9 * piano + .8 * data + waves
mix *= mute_s[:, None]
env = np.minimum(1, np.minimum(t / 1.5, (dur - t) / 2.5)).clip(0, 1)
mix *= env[:, None]
mix /= np.abs(mix).max() / .89
import wave
with wave.open(sys.argv[2], 'wb') as w:
    w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR)
    w.writeframes((mix * 32767).astype('<i2').tobytes())
print(sys.argv[2], round(dur, 1), 's', 'mutes', int((np.diff(mute) < 0).sum()))
