# 모터 시안 설명 영상의 소리. 모아레·픽셀과 같은 음악(music.py)에, 잎이 부딪히는 순간마다 합성한 종이 소리를 얹는다.
# 종이 소리는 예시다. 실제 장치의 소리가 손선풍기의 잎 소리를 덮는지는 장치를 만들어 들어 봐야 안다.
#   python3 motor_audio.py out/motor-explain-timeline.json out/motor-explain-music.wav
import json, sys, subprocess, os, wave
import numpy as np

src, dst = sys.argv[1], sys.argv[2]
here = os.path.dirname(os.path.abspath(__file__))
tl = json.load(open(src))
# music.py는 '무음' 상태에서 음악을 비운다. 모터의 '멈춤'이 같은 순간이다.
for f in tl['frames']:
    for s in f['slots']:
        if s['state'] == '멈춤': s['state'] = '무음'
tmp_tl, tmp_wav = dst + '.tl.json', dst + '.music.wav'
json.dump(tl, open(tmp_tl, 'w'))
subprocess.run([sys.executable, os.path.join(here, 'music.py'), tmp_tl, tmp_wav], check=True)

with wave.open(tmp_wav) as w:
    SR = w.getframerate(); x = np.frombuffer(w.readframes(w.getnframes()), '<i2').reshape(-1, 2) / 32767.0
x = x * .7
rng = np.random.default_rng(31)
FPS = tl['fps']
taps = np.zeros_like(x)
def tap(v):
    n = int(.06 * SR); tt = np.arange(n) / SR
    noise = rng.normal(0, 1, n)
    X = np.fft.rfft(noise); fq = np.fft.rfftfreq(n, 1 / SR)
    c = rng.uniform(2400, 4200)
    X *= np.exp(-.5 * ((fq - c) / (c * .45)) ** 2) + .25 * np.exp(-.5 * ((fq - 900) / 400) ** 2)
    y = np.fft.irfft(X, n); y /= np.abs(y).max() + 1e-9
    y *= np.exp(-tt / (.006 + .01 * rng.random())) + .25 * np.exp(-tt / .03)   # 바스락, 짧은 꼬리
    return y * (.12 + .5 * v)
count = 0
for i, f in enumerate(tl['frames']):
    if f['part'] not in ('pass', 'leave'): continue
    for k, v in f.get('hits', []):
        a = int(i / FPS * SR); y = tap(v); b = min(len(x), a + len(y))
        pan = (k - 1) * .6
        taps[a:b, 0] += y[:b - a] * (1 - pan) * .5
        taps[a:b, 1] += y[:b - a] * (1 + pan) * .5
        count += 1
taps *= .32 / max(1e-9, np.abs(taps).max())   # 가장 센 부딪힘이 음악 꼭대기의 반쯤
mix = x + taps
mix /= max(1, np.abs(mix).max() / .9)
with wave.open(dst, 'wb') as w:
    w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR)
    w.writeframes((mix * 32767).astype('<i2').tobytes())
os.remove(tmp_tl); os.remove(tmp_wav)
print(dst, 'taps', count)
