# 전체 설명 영상의 3D 장면과 비콘-손선풍기 상호작용 장면
import math, os
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from mesh3d import load_stl, draw, project

BGc = (10, 10, 10)
def ink(a):  # 0..1 밝기
    return tuple(int(10 + (v - 10) * a) for v in (242, 240, 232))
FONT = None
def font(size, weight='Regular'):
    for p in [os.path.expanduser(f'~/.fonts/Pretendard-{weight}.otf'), f'/root/.fonts/Pretendard-{weight}.otf']:
        if os.path.exists(p): return ImageFont.truetype(p, size)
    return ImageFont.load_default()

class Fan3D:
    def __init__(self, repo):
        P = os.path.join(repo, 'hardware/fan/print/')
        body = load_stl(P + 'body.stl'); face = load_stl(P + 'face.stl')
        face[..., 2] = 15.4 - face[..., 2]; face = face[:, ::-1]; face[..., 2] += 47
        up = lambda t: np.stack([t[..., 0], -t[..., 2], t[..., 1]], -1)
        self.B, self.F = up(body), up(face)
    def frame(self, W, H, t, dur, cx=None):
        img = Image.new('RGB', (W, H), BGc)
        yaw = .5 + 2 * math.pi * t / dur * .9
        ex = 38 * max(0, math.sin(math.pi * np.clip((t - dur * .42) / (dur * .36), 0, 1))) ** 1.2
        F = self.F.copy(); F[..., 1] -= ex
        draw(img, [(self.B, .82, False), (F, 1.0, False)], yaw=yaw, pitch=.16, dist=700,
             center=np.array([0, -25, -55]), scale=H / 330, cx=cx or W * .68, cy=H * .5, light=(-.5, -.8, .6))
        return np.asarray(img).astype(float)
    def sprite(self, h, yaw=.35):
        img = Image.new('RGB', (h, h), BGc)
        draw(img, [(self.B, .82, False), (self.F, 1.0, False)], yaw=yaw, pitch=.1, dist=700,
             center=np.array([0, -25, -55]), scale=h / 230, cx=h / 2, cy=h / 2, light=(-.5, -.8, .6))
        return img

# ── 건물 전체를 걷는다: 실내 모형을 세워서 비스듬히 본다 ──
class Building:
    def __init__(self, walk):
        self.walk = walk; tris = []
        for a, b, g in walk['walls']:
            edge = (a[0] == b[0] and a[0] in (0, 24)) or (a[1] == b[1] and a[1] in (0, 22))
            h = 1.0 if g else 1.3 if edge else 3.0
            p = [(a[0], a[1], 0), (b[0], b[1], 0), (b[0], b[1], h), (a[0], a[1], h)]
            tris += [[p[0], p[1], p[2]], [p[0], p[2], p[3]]]
        self.walls = np.array(tris, float)
        f = [(0, 0, 0), (24, 0, 0), (24, 22, 0), (0, 22, 0)]
        self.floor = np.array([[f[0], f[1], f[2]], [f[0], f[2], f[3]]], float)
        path = walk['path'] + [[12, 22], [12, 26]]
        pts = [np.array([*p, .05]) for p in path]
        seg = [np.linalg.norm(pts[i + 1] - pts[i]) for i in range(len(pts) - 1)]
        self.pts, self.cum = pts, np.concatenate([[0], np.cumsum(seg)])
    def at(self, s):
        i = int(np.clip(np.searchsorted(self.cum, s) - 1, 0, len(self.pts) - 2))
        f = (s - self.cum[i]) / max(1e-9, self.cum[i + 1] - self.cum[i])
        return self.pts[i] * (1 - f) + self.pts[i + 1] * f, i
    def frame(self, W, H, t, dur):
        img = Image.new('RGB', (W, H), BGc)
        cam = dict(yaw=-.55 + .35 * t / dur, pitch=.72, dist=60, center=np.array([12, 13, 0]), scale=H / 30, cx=W * .64, cy=H * .52)
        draw(img, [(self.floor, .16, True), (self.walls, .62, True)], light=(-.4, -.7, .8), **cam)
        d = ImageDraw.Draw(img)
        prog = np.clip((t - 1.0) / (dur - 3.5), 0, 1) * self.cum[-1]
        line = [self.at(s)[0] for s in np.linspace(0, prog, 160)]
        xy, _ = project(np.array(line), **cam)
        d.line([tuple(p) for p in xy], fill=ink(.95), width=2)
        for b in self.walk['bs']:
            (x, y), = project(np.array([[b[0], b[1], 2.2]]), **cam)[0]
            r = 4 + 2 * (math.sin(t * 6 + b[0]) > .6)
            d.rectangle([x - 3, y - 3, x + 3, y + 3], fill=ink(.9))
            for k in range(3):
                ph = (t * 1.4 + k / 3 + b[1] * .1) % 1
                rr = 6 + 26 * ph
                d.ellipse([x - rr, y - rr * .55, x + rr, y + rr * .55], outline=ink(.5 * (1 - ph)))
        # 세 사람
        for k in range(3):
            p, _ = self.at(max(0, prog - 1.2 * k))
            (x, y), = project(np.array([p + [0, 0, .9]]), **cam)[0]
            d.ellipse([x - 5, y - 5, x + 5, y + 5], fill=ink(1))
        # 출구 밖 나무
        (tx, ty), = project(np.array([[12, 27, 2.4]]), **cam)[0]
        a = np.clip((prog / self.cum[-1] - .85) / .15, 0, 1) * .8 + .2
        for k in range(14):
            ang = k * 2.4; rr = 6 + (k % 5) * 3
            d.ellipse([tx + rr * math.cos(ang) - 9, ty + rr * math.sin(ang) * .7 - 9, tx + rr * math.cos(ang) + 9, ty + rr * math.sin(ang) * .7 + 9], outline=ink(.6 * a))
        (bx, by), = project(np.array([[12, 27, 0]]), **cam)[0]
        d.line([(tx, ty + 8), (bx, by)], fill=ink(.6 * a), width=2)
        return np.asarray(img).astype(float)

# ── 비콘과 손선풍기 ──
RULE = dict(limit=-63, back=-60, silence=1.5, rise=4, ret=3, far=2, close=.8)
def rssi_at(d, wall):
    return -45 - 24 * math.log10(max(1, d)) - (10 if wall else 0)

class Interact:
    """36초. 1) 수신 2) 끊김 3) 복귀 4) 손선풍기끼리 5) 거점으로 넘어감"""
    PH = [(0, 8), (8, 17), (17, 23.5), (23.5, 33), (33, 36)]
    def __init__(self, fan):
        self.spr = fan.sprite(120); self.spr2 = fan.sprite(120, yaw=-.35)
        self.f16, self.f14, self.f20 = font(16), font(14), font(20, 'Medium')
        self.timeline = []
    def pos(self, t):
        # 손선풍기 A의 비콘과의 거리 (m), 벽 뒤 여부, B와의 거리
        if t < 8: dA = 1.5 + .4 * math.sin(t * .8)
        elif t < 17: dA = 1.9 + (8.5 - 1.9) * np.clip((t - 8.5) / 4.0, 0, 1)
        elif t < 23.5: dA = 8.5 - (8.5 - 2.4) * np.clip((t - 17) / 3.5, 0, 1)
        else: dA = 2.4
        wall = dA > 5.2
        dB = 4.0 if t < 23.5 else 4.0 - 3.4 * np.clip((t - 24.2) / 6.5, 0, 1)
        return dA, wall, dB
    def states(self, ts):
        # 펌웨어 규칙을 따라 상태를 미리 계산한다
        on, last, out = True, -1e9, []
        for t in ts:
            dA, wall, dB = self.pos(t); r = rssi_at(dA, wall)
            if on and r < RULE['limit']: on, last = False, t
            elif not on and r >= RULE['back']: on, last = True, t
            e = t - last
            if not on:
                ph = '무음' if e < RULE['silence'] else '파도'
                leaf = 0; water = np.clip((e - RULE['silence']) / RULE['rise'], 0, 1); frag = 0
            else:
                k = np.clip(e / RULE['ret'], 0, 1)
                close = np.clip((RULE['far'] - dB) / (RULE['far'] - RULE['close']), 0, 1)
                leaf = k * (1 - .35 * close); water = (1 - k) * 1 + k * .9 * close
                frag = 1 if dB < RULE['close'] else 0
                ph = '복귀' if k < 1 else '조각 누락' if frag else '겹침' if close > 0 else '잎'
            out.append(dict(t=t, r=r, on=on, ph=ph, leaf=leaf, water=water, frag=frag, dA=dA, dB=dB, wall=wall))
        return out
    def frame(self, W, H, t, st):
        img = Image.new('RGB', (W, H), BGc); d = ImageDraw.Draw(img)
        # 무대: 왼쪽 비콘, 오른쪽으로 걷는 길, 5.2 m에 벽
        y0 = int(H * .50); x0 = int(W * .40); mpx = (W * .93 - x0) / 9.5
        X = lambda m: x0 + m * mpx
        d.line([(X(0), y0 + 70), (X(9.5), y0 + 70)], fill=ink(.18), width=1)
        for m in range(0, 10):
            d.line([(X(m), y0 + 66), (X(m), y0 + 74)], fill=ink(.25)); d.text((X(m) - 4, y0 + 80), f'{m}', font=self.f14, fill=ink(.35))
        d.text((X(9.5) - 6, y0 + 80), 'm', font=self.f14, fill=ink(.35))
        d.rectangle([X(5.2) - 3, y0 - 110, X(5.2) + 3, y0 + 62], fill=ink(.42)); d.text((X(5.2) - 8, y0 - 134), '벽', font=self.f14, fill=ink(.55))
        # 비콘: 1초에 10번 — 화면에서는 느리게 보여 준다
        bx, by = X(0), y0 - 10
        d.rectangle([bx - 9, by - 9, bx + 9, by + 9], fill=ink(.95)); d.text((bx - 16, by + 18), '비콘', font=self.f14, fill=ink(.7))
        for k in range(5):
            ph = (t * .9 + k / 5) % 1; rr = 14 + ph * mpx * 9
            a = .45 * (1 - ph)
            if st['wall'] and rr > (X(5.2) - bx): a *= .35
            d.arc([bx - rr, by - rr, bx + rr, by + rr], -60, 60, fill=ink(a), width=1)
        # 손선풍기 A
        ax = X(st['dA']); s = self.spr
        img.paste(s, (int(ax - 60), int(y0 - 100)))
        d = ImageDraw.Draw(img)
        d.text((ax - 10, y0 + 36), 'A', font=self.f16, fill=ink(.9))
        # 바람 (잎과 파도를 따라 분다, 무음이면 멈춤)
        wind = st['leaf'] + .6 * st['water']
        for k in range(5):
            if wind < .05: break
            ph = (t * 2.2 + k / 5) % 1; xx = ax + 30 + ph * 90; yy = y0 - 80 + k * 9
            d.line([(xx, yy), (xx + 24 * wind, yy)], fill=ink(.6 * wind * (1 - ph)), width=1)
        # 손선풍기 B (4장면에서 다가온다)
        if t >= 23.0:
            bxp = ax + st['dB'] * mpx; al = np.clip((t - 23.0) / .8, 0, 1)
            if al > 0:
                s2 = Image.blend(Image.new('RGB', self.spr2.size, BGc), self.spr2, float(al))
                img.paste(s2, (int(bxp - 60), int(y0 - 100))); d = ImageDraw.Draw(img)
                d.text((bxp - 10, y0 + 36), 'B', font=self.f16, fill=ink(.9 * al))
                # 서로 주고받는 신호
                for k in range(3):
                    ph = (t * 1.3 + k / 3) % 1; mid = (ax + bxp) / 2; rr = 10 + ph * 40
                    d.arc([ax - rr, y0 - 70 - rr, ax + rr, y0 - 70 + rr], -40, 40, fill=ink(.4 * (1 - ph) * al))
                    d.arc([bxp - rr, y0 - 70 - rr, bxp + rr, y0 - 70 + rr], 140, 220, fill=ink(.4 * (1 - ph) * al))
                d.line([(ax, y0 + 52), (bxp, y0 + 52)], fill=ink(.5 * al)); d.text(((ax + bxp) / 2 - 18, y0 + 30), f'{st["dB"]:.1f} m', font=self.f14, fill=ink(.8 * al))
        # 오른쪽 위: 신호 세기 미터
        mx0, mx1, my = int(W * .40), int(W * .93), int(H * .16)
        v = lambda r: mx0 + (mx1 - mx0) * np.clip((r + 90) / 50, 0, 1)
        d.rectangle([mx0, my, mx1, my + 6], fill=ink(.12))
        d.rectangle([mx0, my, v(st['r']), my + 6], fill=ink(.9 if st['on'] else .45))
        for r, lab in ((RULE['limit'], '-63 끊김'), (RULE['back'], '-60 복귀')):
            d.line([(v(r), my - 8), (v(r), my + 14)], fill=ink(.7)); d.text((v(r) - 22 if r == -63 else v(r) + 4, my + 18), lab, font=self.f14, fill=ink(.6))
        d.text((mx0, my - 30), f'손선풍기 A가 받은 비콘 세기   {st["r"]:.0f} dBm', font=self.f16, fill=ink(.85))
        # 상태
        d.text((mx1 - 160, my - 32), st['ph'], font=self.f20, fill=ink(1))
        # 소리 막대: 잎 / 파도 / 조각
        sx, sy = mx0, int(H * .78)
        for k, (lab, val) in enumerate((('잎', st['leaf']), ('파도', st['water']))):
            yy = sy + k * 22; d.text((sx, yy - 4), lab, font=self.f14, fill=ink(.6))
            ln = (mx1 - sx - 60) * val
            if st['frag'] and lab != '파도': pass
            if st['frag']:
                for q in range(0, int(ln), 12):
                    if math.sin(q * 1.7 + int(t * 6) * 3.1) > -.2: d.rectangle([sx + 48 + q, yy, sx + 48 + q + 9, yy + 6], fill=ink(.8))
            else:
                d.rectangle([sx + 48, yy, sx + 48 + ln, yy + 6], fill=ink(.8))
        return np.asarray(img).astype(float)
