# NAMOARE 전체 설명 영상. 검은 바탕, 미색, Pretendard.
# 화면은 이 스크립트가 그리고, 글자는 ASS 자막으로 얹고, 음악은 새로 합성한다.
# 사용: python3 project_video.py <저장소> <거점 모아레 영상> <잎-무음-파도 wav> <출력 폴더>
import json, subprocess, sys, os, wave, math
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from scenes_extra import Fan3D, Building, Interact

REPO, MOIRE, SAMPLE, OUT = sys.argv[1:5]
os.makedirs(OUT, exist_ok=True)
W, H, FPS, SR = 1280, 720, 30, 48000
BG = np.array([10, 10, 10], float); INK = np.array([242, 240, 232], float)
rng = np.random.default_rng(2027)
walk = json.load(open(sys.argv[5])) if len(sys.argv) > 5 else None

# 장면: (이름, 길이 초)
SCENES = [('title', 8), ('why', 14), ('piece', 16), ('building', 16), ('interact', 36), ('walk', 18), ('sound', 24),
          ('make', 14), ('station', 16), ('space', 12), ('progress', 14), ('end', 9)]
starts = np.cumsum([0] + [d for _, d in SCENES])[:-1]
TOTAL = sum(d for _, d in SCENES)

# ── 잎 사이 빛 (나무 아래 + 픽셀 틈) ─────────────────────────
def smooth_noise(n, cut):
    X = np.fft.fft2(rng.normal(0, 1, (n, n)))
    f = np.fft.fftfreq(n)[:, None] ** 2 + np.fft.fftfreq(n)[None, :] ** 2
    y = np.real(np.fft.ifft2(X * np.exp(-f / (2 * cut ** 2))))
    return (y - y.mean()) / y.std()
NZ = [smooth_noise(512, c) for c in (.012, .03, .07)]
LW, LH = 320, 180
gy, gx = np.mgrid[0:LH, 0:LW].astype(float)
def sample(nz, x, y):
    n = nz.shape[0]; x0 = np.floor(x).astype(int); y0 = np.floor(y).astype(int); fx = x - x0; fy = y - y0
    a = nz[y0 % n, x0 % n]; b = nz[y0 % n, (x0 + 1) % n]; c = nz[(y0 + 1) % n, x0 % n]; d = nz[(y0 + 1) % n, (x0 + 1) % n]
    return (a * (1 - fx) + b * fx) * (1 - fy) + (c * (1 - fx) + d * fx) * fy
BLOCK = 4
bh, bw = LH // BLOCK, LW // BLOCK
def dapple(t, gust=1.0, missing=.2, level=1.0):
    sway = .6 * math.sin(t * .7) + .3 * math.sin(t * 1.9 + 1)
    v = (.55 * sample(NZ[0], gx * .9 + 6 * t, gy * .9 + 2 * t)
         + .3 * sample(NZ[1], gx * 1.3 + sway * 14 * gust, gy * 1.3 - 3 * t)
         + .15 * sample(NZ[2], gx * 1.6 - 10 * t * gust, gy * 1.6 + sway * 8))
    light = np.clip((v - .55) / .35, 0, 1) ** 1.6
    blocks = light[:bh * BLOCK, :bw * BLOCK].reshape(bh, BLOCK, bw, BLOCK).mean((1, 3))
    k = int(t * 6)
    drop = np.random.default_rng(k).random((bh, bw)) < missing
    blocks = np.where(drop, 0, blocks)
    img = np.kron(blocks, np.ones((BLOCK, BLOCK)))
    img = np.repeat(np.repeat(img, 4, 0), 4, 1)[:H, :W]
    return img * level

# 글자가 앉는 왼쪽 아래는 빛을 눌러 읽히게 한다
_yy, _xx = np.mgrid[0:H, 0:W] / np.array([H, W])[:, None, None]
TEXTMASK = 1 - .82 * np.clip((.62 - _xx) / .25, 0, 1) * np.clip((_yy - .42) / .18, 0, 1)
def to_rgb(v):  # 0..1 → 바탕과 미색 사이
    v = np.clip(v, 0, 1)[..., None]
    return (BG + (INK - BG) * v).astype(np.uint8)

# ── 이미지 카드 ─────────────────────────────────────────
def card(path, box):
    im = Image.open(path).convert('RGB')
    im.thumbnail(box, Image.LANCZOS)
    return np.asarray(im).astype(float)
def place(frame, img, cx, cy, alpha=1.0, zoom=1.0):
    if zoom != 1.0:
        h, w = img.shape[:2]
        im = Image.fromarray(img.astype(np.uint8)).resize((int(w * zoom), int(h * zoom)), Image.BICUBIC)
        img = np.asarray(im).astype(float)
    h, w = img.shape[:2]; x0 = int(cx - w / 2); y0 = int(cy - h / 2)
    xs, ys = max(0, x0), max(0, y0); xe, ye = min(W, x0 + w), min(H, y0 + h)
    if xe <= xs or ye <= ys: return
    sub = img[ys - y0:ye - y0, xs - x0:xe - x0]
    frame[ys:ye, xs:xe] = frame[ys:ye, xs:xe] * (1 - alpha) + sub * alpha

IMG = os.path.join(REPO, 'docs/images')
FAN = Fan3D(REPO)
BLD = Building(walk)
INT = Interact(FAN)
INT_ST = INT.states(np.arange(0, 36, 1 / FPS))
space_img = card(os.path.join(IMG, 'Indoor.jpg'), (1180, 470))

# ── 걷는 길 평면도 ──────────────────────────────────────
def plan_frame(t, dur):
    s = 22; ox = W - 40 - 24 * s; oy = (H - 22 * s) // 2
    im = Image.new('RGB', (W, H), tuple(BG.astype(int))); d = ImageDraw.Draw(im)
    P = lambda p: (ox + p[0] * s, oy + p[1] * s)
    for a, b, g in walk['walls']: d.line([P(a), P(b)], fill=(80, 80, 78) if g else (150, 149, 144), width=1)
    d.line([P(p) for p in walk['path']], fill=(95, 95, 92), width=2)
    for b in walk['bs']:
        x, y = P(b); d.rectangle([x - 3, y - 3, x + 3, y + 3], fill=(150, 149, 144))
    # 11분을 장면 길이에 맞춰 줄인다 (마지막 2초는 멈춤)
    ts = min(575, 575 * t / (dur - 2))
    fr = walk['frames'][min(len(walk['frames']) - 1, int(ts * 2))]
    for x, y, ph in fr:
        X, Y = P((x, y))
        if ph == '무음' or ph == '파도':
            d.ellipse([X - 6, Y - 6, X + 6, Y + 6], outline=(242, 240, 232), width=1)
        else:
            d.ellipse([X - 5, Y - 5, X + 5, Y + 5], fill=(242, 240, 232))
    return np.asarray(im).astype(float), ts

# ── 거점 모아레 영상에서 18초를 읽는다 ─────────────────────
def read_moire(start, dur):
    p = subprocess.run(['ffmpeg', '-loglevel', 'error', '-ss', str(start), '-t', str(dur), '-i', MOIRE, '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-'], capture_output=True)
    a = np.frombuffer(p.stdout, np.uint8).reshape(-1, H, W, 3)
    return a
moire_clip = read_moire(26, 16)

# ── 진행 단계 ───────────────────────────────────────────
STEPS = ['부품 기다리기', '무선 시험', '손선풍기 1대', '장치 확정', '장소 답사', '나머지 제작', '9명 리허설', '공개']
def progress_frame(t):
    im = Image.new('RGB', (W, H), tuple(BG.astype(int))); d = ImageDraw.Draw(im)
    x0, x1, y = 60, W - 60, int(H * .56)
    d.line([(x0, y), (x1, y)], fill=(60, 60, 58), width=1)
    n = len(STEPS)
    for i in range(n):
        x = x0 + (x1 - x0) * i / (n - 1)
        show = np.clip((t - .6 - i * .5) / .5, 0, 1)
        if show <= 0: continue
        c = tuple(int(v) for v in (BG + (INK - BG) * show * (1 if i == 0 else .65)))
        r = 7 if i == 0 else 4
        if i == 0 and (t * 1.2) % 1 < .6: d.ellipse([x - 14, y - 14, x + 14, y + 14], outline=c, width=1)
        d.ellipse([x - r, y - r, x + r, y + r], fill=c)
    return np.asarray(im).astype(float)

# ── 장면별 그림 ─────────────────────────────────────────
def scene_frame(name, t, dur):
    fade = min(1, t / .8, (dur - t) / .8)
    if name == 'title':
        f = to_rgb(dapple(t, missing=.08, level=.75) * TEXTMASK).astype(float)
    elif name == 'why':
        f = to_rgb(dapple(t + 30, missing=.15 + .25 * t / dur, level=.55) * TEXTMASK).astype(float)
    elif name == 'piece':
        f = FAN.frame(W, H, t, dur)
    elif name == 'building':
        f = BLD.frame(W, H, t, dur)
    elif name == 'interact':
        f = INT.frame(W, H, t, INT_ST[min(len(INT_ST) - 1, int(t * FPS))])
    elif name == 'walk':
        f, _ = plan_frame(t, dur)
    elif name == 'sound':
        # 잎 9초 → 무음 1.5초 → 파도. 무음 동안은 화면도 완전히 비운다
        if t < 9: f = to_rgb(dapple(t + 60, gust=1.4, missing=.12, level=.8) * TEXTMASK).astype(float)
        elif t < 10.5: f = np.tile(BG, (H, W, 1))
        else:
            e = t - 10.5; v = .5 + .5 * np.sin((np.arange(H)[:, None] / H * 6 - e * .9) * 2 * np.pi * .5)
            f = to_rgb(np.clip((e / 4), 0, 1) * .35 * v * np.ones((H, W))).astype(float)
    elif name == 'make':
        f = FAN.frame(W, H, t + 3, dur * 1.6, cx=W * .74) * .9 + BG * .1
    elif name == 'station':
        f = moire_clip[min(len(moire_clip) - 1, int(t * FPS))].astype(float)
    elif name == 'space':
        f = np.tile(BG, (H, W, 1)); place(f, space_img, W / 2, H * .44, min(1, t / .8, (dur - t) / .8), 1 + .02 * t / dur)
    elif name == 'progress':
        f = progress_frame(t)
    else:
        f = to_rgb(dapple(t + 90, missing=.3, level=.5) * TEXTMASK).astype(float)
    return (f * fade + BG * (1 - fade)).astype(np.uint8)

# ── 글자 (ASS) ──────────────────────────────────────────
L = 60
def ts(x):
    m = int(x // 60); s = x - 60 * m; return f'0:{m:02d}:{s:05.2f}'
caps = []
def cap(scene, a, b, style, text, pos=None):
    i = [n for n, _ in SCENES].index(scene); s0 = starts[i]
    tag = '{\\fad(500,500)' + (f'\\pos({pos[0]},{pos[1]})' if pos else '') + '}'
    caps.append(f'Dialogue: 0,{ts(s0 + a)},{ts(s0 + b)},{style},,0,0,0,,{tag}{text}')

cap('title', .8, 7.6, 'Meta', 'INTERACTIVE INSTALLATION   ·   SEOUL   /   2027.06')
cap('title', .8, 7.6, 'Title', 'NAMOARE')
cap('title', 1.6, 7.6, 'Lead', '잎이 부딪히는 소리에서\\N언제부터 바다가 들렸을까.')
cap('why', .5, 13.4, 'Meta', '01   왜 만드는가')
cap('why', .7, 6.8, 'Body', '나뭇잎 사이로 햇빛이 들어온다. 바람이 불면 방금까지 밝았던 자리가 비고,\\N다른 자리에 작은 빛이 생긴다. 그 장면에서 화면의 픽셀을 떠올렸다.\\N우리가 보는 풍경을 만드는 데 빠진 빛은 어떤 역할을 할까.')
cap('why', 7.2, 13.4, 'Body', '나모아레는 ‘나무 아래’와 ‘모아레’를 포갠 이름이다.\\N두 겹의 무늬가 어긋나며 새 무늬가 나타나듯, 세 사람이 서로의 소리에 개입한다.')
cap('piece', .5, 15.4, 'Meta', '02   작품')
cap('piece', .7, 15.4, 'Side', '소리 나는 손선풍기를 들고\\N셋이 함께 걷는 11분.\\N\\N둥근 구멍에서 바람이,\\N줄무늬 구멍에서 소리가 나온다.\\N\\N손선풍기는 길에 놓인 비콘의\\N신호를 듣고 스스로 소리와\\N바람을 바꾼다.')
cap('piece', .7, 15.4, 'Small', '저장소의 3D 파일(hardware/fan)을 그대로 불러왔다 · 앞판이 열리면 팬과 스피커 자리 · 아직 출력 전', (L, H - 40))
cap('building', .5, 15.4, 'Meta', '03   건물 전체가 작품이다')
cap('building', .7, 15.4, 'Side', '작품은 방 하나에 놓이지 않는다.\\N\\N비콘 여섯 개가 건물 곳곳에 흩어져 있고,\\N관객 세 명은 그 사이의 복도와 방을\\N10분 동안 걸어 다닌다.\\N\\N걷는 자리마다 신호가 달라서\\N같은 길에서도 각자 다른 소리를 듣는다.\\N\\N건물 밖으로 나오면 진짜 나무가 있다.')
cap('building', .7, 15.4, 'Small', '실내 모형 24 × 22 m   ·   선: 걷는 길, 네모: 비콘, 점: 관객   ·   가정한 배치이며 실제 도면이 아니다', (L, H - 40))
cap('interact', .5, 35.4, 'Meta', '04   비콘과 손선풍기')
cap('interact', .7, 8, 'Side2', '비콘은 1초에 열 번쯤\\N자기 번호를 보낸다.\\N\\N손선풍기는 그 신호가\\N얼마나 센지 잰다.\\N\\N세게 잡히면 잎 소리가 나고\\N바람이 분다.')
cap('interact', 8.2, 17, 'Side2', '멀어지거나 벽 뒤로 들어가면\\N신호가 약해진다.\\N\\N-63 dBm 아래로 떨어지면\\N끊긴 것으로 보고 1.5초 동안\\N소리와 바람을 모두 비운다.\\N\\N이어서 파도가 4초에 걸쳐\\N밀려오고, 바람도 파도를 따라 분다.')
cap('interact', 17.2, 23.5, 'Side2', '다시 -60 dBm보다 세지면\\N3초에 걸쳐 잎이 돌아온다.\\N\\N끊김과 복귀 사이에 3 dB를 두어\\N경계에서 소리가 깜빡이지 않게 한다.')
cap('interact', 23.7, 33, 'Side2', '손선풍기끼리도 서로의 신호를 듣는다.\\N(지금 만들고 있는 기능)\\N\\N2 m 안으로 다가오면\\N잎과 파도가 겹치고,\\N0.8 m보다 가까우면 소리 조각이\\N0.1~0.3초씩 빠진다.\\N\\N사람 때문이면 조각이,\\N공간 때문이면 전체가 빈다.')
cap('interact', 33.1, 35.4, 'Side2', '둘이 겹치면 비콘 끊김이 먼저다.\\N\\N거점 비콘은 가까운 손선풍기의\\N상태를 받아 화면과 물체를 움직인다.')
cap('interact', .7, 35.4, 'Small', '거리와 세기는 실내 모형의 가정값 · 비콘 신호는 실제로 1초에 약 10번, 화면에서는 느리게 그렸다', (L, H - 40))
cap('walk', .5, 17.4, 'Meta', '05   관객이 겪는 11분')
walk_txt = [(0, 3.6, '00:00   출발한다\\N비콘이 가까워 잎 소리와 바람이 나온다.'),
            (3.6, 7.2, '걷는 동안   일행과 가까워진다\\N잎과 파도가 겹치고, 바로 옆에 붙으면 소리 조각이 빠진다.'),
            (7.2, 10.8, '걷는 동안   벽 뒤로 들어간다\\N신호가 약해져 갑자기 조용해지고, 잠시 뒤 파도가 밀려온다.'),
            (10.8, 14.2, '걷는 동안   화면이 있는 비콘을 지난다\\N영상이나 움직이는 물체가 관객에게 반응한다.'),
            (14.2, 17.4, '10:00 ~ 11:00   나무 아래에 선다\\N장치를 멈추고 1분 동안 진짜 잎의 빛과 소리를 만난다.')]
for a, b, x in walk_txt: cap('walk', a + .2, b, 'Side', x)
cap('walk', .7, 17.4, 'Small', '한 회 9명 · 3명씩 3팀 · 4분 간격 출발   ·   점: 관객, 네모: 비콘, 빈 원: 신호 끊김   ·   실제 도면이 아니다', (L, H - 40))
cap('sound', .5, 23.4, 'Meta', '06   소리 규칙   ·   소리를 켜고 들어 보세요')
cap('sound', .8, 8.8, 'Lead', '비콘 신호가 잘 잡히면, 잎 소리')
cap('sound', 10.6, 16, 'Lead', '신호가 끊기면 1.5초 비고, 파도가 밀려온다')
cap('sound', 16.2, 23.4, 'Body', '사람이 가까우면 소리 조각이 빠지고, 비콘이 멀면 소리 전체가 빈다.\\N이 둘을 구분하는 것이 규칙의 핵심이다.')
cap('make', .5, 13.4, 'Meta', '07   만드는 것')
cap('make', .7, 13.4, 'Side2', '비콘   6개로 시작\\N벽이나 천장 근처에서 1초에 열 번쯤\\N“나 여기 있어”라고 보낸다.\\N\\N손선풍기   9대와 예비 2대\\N신호 세기를 재고 소리와 바람을 바꾼다.\\N\\N거점   1곳부터\\N컴퓨터를 연결한 비콘. 영상과 물체가 반응한다.\\N\\N함께 보는 화면\\N끊긴 사람이 많을수록 흰 픽셀 틈이 늘어난다.')
cap('station', .5, 15.4, 'Meta', '08   거점 시안 01   ·   예시 영상')
cap('station', .7, 6.5, 'Lead', '신호 세기에 따라 세 사람의 무늬가 포개지고 어긋난다')
cap('station', 9, 15.4, 'Small', '영상 디자인은 정해지지 않았다. 이 화면은 데이터에 반응하는 한 가지 예시다.', (L, H - 40))
cap('space', .5, 11.4, 'Meta', '09   장소')
cap('space', .8, 11.4, 'Lead', '서울예술대학교 남산캠퍼스 실내\\ND-Cave, 드라마센터, 심재순관 가운데 한 곳')
cap('progress', .5, 13.4, 'Meta', '10   지금')
cap('progress', .7, 13.4, 'Lead', '시제품 1대의 부품을 주문했고, 배송을 기다린다')
for i, sname in enumerate(STEPS):
    x = 60 + (W - 120) * i / (len(STEPS) - 1)
    cap('progress', 1.2 + i * .5, 13.4, 'Step0' if i == 0 else 'Step', sname if i < len(STEPS) - 1 else '2027.06 공개', (int(x), int(H * .56) + 22))
cap('end', .8, 8.6, 'Meta', 'NAMOARE   2026 — 2027')
cap('end', .8, 8.6, 'Title', 'NAMOARE')
cap('end', 1.4, 8.6, 'Lead', '나무 아래, 모아레   ·   NAMOARE 팀')

def style(name, font, size, col, align, mv, sp=0, ol=0):
    return f'Style: {name},{font},{size},{col},{col},&H600A0A0A,&H00000000,0,0,0,0,100,100,{sp},0,1,{ol},0,{align},{L},{L},{mv},1'
WHITE, GREY, SOFT = '&H00E8F0F2', '&H00868A8A', '&H00B8BCBC'
ass = ['[Script Info]', 'ScriptType: v4.00+', f'PlayResX: {W}', f'PlayResY: {H}', 'WrapStyle: 2', '', '[V4+ Styles]',
       'Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding',
       style('Title', 'Pretendard SemiBold', 104, WHITE, 1, 150, -3),
       style('Lead', 'Pretendard', 32, WHITE, 1, 56, 0, 2),
       style('Meta', 'Pretendard', 17, GREY, 7, 44),
       style('Body', 'Pretendard Light', 27, WHITE, 1, 56, 0, 2),
       style('Side', 'Pretendard Light', 24, WHITE, 4, 0),
       style('Small', 'Pretendard', 15, SOFT, 7, 0),
       style('Side2', 'Pretendard Light', 22, WHITE, 4, 0),
       style('Step', 'Pretendard', 17, SOFT, 8, 0),
       style('Step0', 'Pretendard Medium', 17, WHITE, 8, 0),
       '', '[Events]', 'Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text'] + caps
open(os.path.join(OUT, 'project.ass'), 'w').write('\n'.join(ass))

# ── 화면 굽기 ───────────────────────────────────────────
if os.environ.get('STILLS'):
    for (name, dur), s0 in zip(SCENES, starts):
        for frac in (.5,):
            Image.fromarray(scene_frame(name, dur * frac, dur)).save(os.path.join(OUT, f'still-{name}.png'))
    sys.exit(0)
vid = os.path.join(OUT, 'project-video.mp4')
p = subprocess.Popen(['ffmpeg', '-loglevel', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-',
                      '-c:v', 'libx264', '-crf', '20', '-preset', 'medium', '-pix_fmt', 'yuv420p', vid], stdin=subprocess.PIPE)
for (name, dur), s0 in zip(SCENES, starts):
    for k in range(int(dur * FPS)):
        p.stdin.write(scene_frame(name, k / FPS, dur).tobytes())
p.stdin.close(); p.wait()

# ── 음악 ────────────────────────────────────────────────
N = int(TOTAL * SR); t = np.arange(N) / SR
def seg(name):
    i = [n for n, _ in SCENES].index(name); return starts[i], starts[i] + SCENES[i][1]
def env_of(names, ramp=1.5):
    e = np.zeros(N)
    for nme in names:
        a, b = seg(nme); e[(t >= a) & (t < b)] = 1
    k = int(ramp * SR); ker = np.ones(k) / k
    return np.convolve(e, ker, 'same')
def mtof(m): return 440 * 2 ** ((m - 69) / 12)
bed = env_of(['title', 'why', 'piece', 'building', 'interact', 'walk', 'make', 'station', 'space', 'progress', 'end'])
pulse_on = env_of(['building', 'interact', 'walk', 'station', 'progress'])
drone = np.zeros((N, 2))
for j, (m, amp) in enumerate([(40, .45), (47, .32), (54, .22), (61, .14), (68, .08), (73, .05)]):
    for ch, det in enumerate((-.09, .12)):
        lfo = .6 + .4 * np.sin(2 * np.pi * (.027 + .006 * j) * t + j * 1.3)
        drone[:, ch] += amp * lfo * np.sin(2 * np.pi * (mtof(m) + det * (1 + .3 * j)) * t + rng.uniform(0, 6))
def piano_note(f0, vel, length=7.0):
    n = int(length * SR); tt = np.arange(n) / SR; y = np.zeros(n)
    for k in range(1, 10):
        fk = f0 * k * math.sqrt(1 + .00035 * k * k)
        if fk > SR / 2.2: break
        dec = 2.8 / (1 + .55 * (k - 1)) * (220 / max(f0, 110)) ** .3
        y += (1 / k ** 1.5) * np.exp(-tt / dec) * np.sin(2 * np.pi * fk * tt + rng.uniform(0, 6))
    return (y * np.minimum(1, tt / .006) + rng.normal(0, 1, n) * np.exp(-tt / .012) * .02) * vel
piano = np.zeros((N, 2))
scale = [64, 66, 68, 71, 73, 76, 78, 80, 83]   # E·F#·G#·B·C# (잎 소리 공명과 같은 음들)
tp = .8
while tp < TOTAL - 4:
    a, b = seg('sound')
    if a - 3 < tp < b: tp = b + .6; continue
    notes = [int(rng.choice(scale))]
    if rng.random() < .35: notes.append(notes[0] - int(rng.choice([5, 7, 12])))
    for k, mn in enumerate(notes):
        y = piano_note(mtof(mn), .45 * rng.uniform(.7, 1))
        i0 = int((tp + k * rng.uniform(0, .08)) * SR); i1 = min(N, i0 + len(y)); pan = rng.uniform(-.5, .5)
        piano[i0:i1, 0] += y[:i1 - i0] * (1 - pan) * .5; piano[i0:i1, 1] += y[:i1 - i0] * (1 + pan) * .5
    tp += rng.uniform(2.6, 5.0)
data = np.zeros((N, 2))
step = 60 / 112 / 4
for k in range(int(TOTAL / step)):
    tk = k * step
    if pulse_on[min(N - 1, int(tk * SR))] < .5 or rng.random() > .42: continue
    fhz = float(rng.choice([8400, 9600, 12000, 14400])); L_ = int(float(rng.choice([.01, .02, .04])) * SR); tt = np.arange(L_) / SR
    y = np.sin(2 * np.pi * fhz * tt) * np.minimum(1, np.minimum(tt, tt[::-1]) / .0015) * .045
    i0 = int(tk * SR); i1 = min(N, i0 + L_); data[i0:i1, int(rng.integers(0, 2))] += y[:i1 - i0]
    if rng.random() < .3:
        c = rng.normal(0, 1, 80) * np.exp(-np.arange(80) / 14) * .12; data[i0:i0 + 80] += c[:, None][:len(data[i0:i0 + 80])]
for k in range(int(TOTAL / (step * 8))):
    i0 = int(k * step * 8 * SR); L_ = int(.5 * SR); tt = np.arange(L_) / SR
    y = np.sin(2 * np.pi * 42 * tt) * np.exp(-tt / .16) * .3; i1 = min(N, i0 + L_); data[i0:i1] += y[:i1 - i0, None]
data *= pulse_on[:, None]
def reverb(x, sec, mix):
    Lr = int(sec * SR); ir = rng.normal(0, 1, (Lr, 2)) * np.exp(-np.arange(Lr) / (Lr / 6.5))[:, None]; ir /= np.sqrt((ir ** 2).sum(0))
    n = 1 << int(np.ceil(np.log2(len(x) + Lr)))
    y = np.stack([np.fft.irfft(np.fft.rfft(x[:, c], n) * np.fft.rfft(ir[:, c], n), n)[:len(x)] for c in range(2)], 1)
    return x * (1 - mix) + y * mix
music = .45 * reverb(drone, 3.0, .35) + .9 * reverb(piano, 4.5, .45) + .8 * reverb(data, 1.2, .2)
music *= bed[:, None]
# 상호작용 장면에서 A가 끊기는 순간 음악도 1.5초 비운다
ia, _ = seg('interact')
for k in range(1, len(INT_ST)):
    if INT_ST[k - 1]['on'] and not INT_ST[k]['on']:
        i0 = int((ia + INT_ST[k]['t']) * SR); i1 = i0 + int(1.5 * SR); r = int(.3 * SR)
        music[i0:i1] = 0; music[i1:i1 + r] *= np.linspace(0, 1, r)[:, None]
music /= np.abs(music).max() / .5
# 소리 규칙 장면: 펌웨어 음향 시안(잎 → 무음 1.5초 → 파도)을 그대로 튼다
w = wave.open(SAMPLE); sm = np.frombuffer(w.readframes(w.getnframes()), '<i2').reshape(-1, w.getnchannels()).astype(float) / 32768
if sm.shape[1] == 1: sm = np.repeat(sm, 2, 1)
a, b = seg('sound'); i0 = int(a * SR); n = min(len(sm), int((b - a) * SR))
sm = sm[:n] / np.abs(sm).max() * .8
tail = np.minimum(1, (n - np.arange(n)) / (1.2 * SR))[:, None]
music[i0:i0 + n] += sm * tail
fin = np.minimum(1, np.minimum(t / 1.2, (TOTAL - t) / 2.5))[:, None]
music *= fin; music /= np.abs(music).max() / .89
wav = os.path.join(OUT, 'project-music.wav')
with wave.open(wav, 'wb') as o:
    o.setnchannels(2); o.setsampwidth(2); o.setframerate(SR); o.writeframes((music * 32767).astype('<i2').tobytes())
print('video', vid, 'music', wav, TOTAL, 's')
