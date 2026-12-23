"""NAMOARE 작동 손선풍기. 40 mm 팬, 40 mm 스피커, 400핀 빵판, 누름 버튼이 들어가는 케이스. 단위 mm.
필요한 것: Python 3.12, pip install build123d trimesh networkx lxml
실행: python fan.py  (print 폴더의 STL, STEP, 3MF를 새로 만든다)
"""
from pathlib import Path
import json
import math
import trimesh
from build123d import *

OUT = Path(__file__).parent / "print"
OUT.mkdir(exist_ok=True)
WAND = Path(__file__).parent.parent / "wand" / "print"

# 부품 치수. 팬은 40 mm 표준 규격, 빵판은 판매처 표기(82x55x8.5). 스피커는 지름 40 말고는 알 수 없다.
FAN, FAN_T = 40.0, 10.0
SPK_D = 40.0
BB_W, BB_L, BB_T = 55.0, 82.0, 8.5
PLUG_W = 14.0
# 버튼 W12N-M. 구멍 12는 판매처 표기, 벽 안쪽 길이는 사진 비율로 약 32라서 36으로 잡았다. 너트 크기도 어림이다.
BTN_D, BTN_IN, BTN_NUT = 12.0, 36.0, 17.4
BTN_Y, BTN_Z = 33.3, 21.0                 # 앞에서 보아 왼쪽 위

WALL, FLOOR, FACE = 3.0, 2.0, 2.4
IN_W, IN_L, DEPTH = 60.0, 92.0, 47.0      # 머리 안쪽 폭, 길이, 앞판을 뺀 바깥 깊이
OUT_W, OUT_L = IN_W + 2 * WALL, IN_L + 2 * WALL
GRIP_W, GRIP_D, GRIP_L = 32.0, 28.0, 108.0
BB_Y0 = -IN_L / 2 + .5                    # 빵판의 USB 쪽 끝
TIP_Y = -OUT_L / 2 - GRIP_L
FAN_Y, SPK_Y = 23.6, -21.8
CATCH = 11.0                              # 앞판 걸쇠 깊이
CLIP_Y = (-34, 34)                        # 앞판 걸쇠 위치


def block(x0, x1, y0, y1, z0, z1):
    return Pos((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2) * Box(x1 - x0, y1 - y0, z1 - z0)


def cylinder(r, z0, z1, x=0, y=0):
    return Pos(x, y, (z0 + z1) / 2) * Cylinder(r, z1 - z0)


def across(r, x0, x1, y, z):
    """x 방향으로 누운 원통"""
    return Pos((x0 + x1) / 2, y, z) * Rot(0, 90, 0) * Cylinder(r, x1 - x0)


def rounded(w, l, r, z0, z1, y=0):
    return Pos(0, y, z0) * extrude(RectangleRounded(w, l, r), z1 - z0)


def body():
    head = rounded(OUT_W, OUT_L, 7.5, 0, DEPTH)
    top = -OUT_L / 2 + 14
    grip = rounded(GRIP_W, top - TIP_Y, 8, 0, GRIP_D, (top + TIP_Y) / 2)
    grip = chamfer(grip.edges().group_by(Axis.Z)[-1], 1.4)
    shell = head + grip
    shell = chamfer(shell.edges().group_by(Axis.Z)[0], 1.4)
    shell -= rounded(IN_W, IN_L, 4, FLOOR, DEPTH + 1)
    # 빵판 자리. 옆과 위에 낮은 턱을 둔다. 아래쪽은 머리 벽이 받친다.
    for s in (-1, 1):
        for y in (-24, 24):
            shell += block(*sorted((s * (BB_W / 2 + .5), s * (IN_W / 2 + .5))), y - 7, y + 7, FLOOR - .1, FLOOR + 5)
    shell += block(-18, 18, BB_Y0 + BB_L + .6, BB_Y0 + BB_L + 3.1, FLOOR - .1, FLOOR + 5)
    # USB 플러그와 케이블. 플러그를 앞에 눕히고 위로 밀어 꽂을 만큼 길게 판다.
    shell -= block(-PLUG_W / 2 + 1.3, PLUG_W / 2 + 1.3, -OUT_L / 2 - 42, -IN_L / 2 + .5, 11.2, GRIP_D + 1)
    shell -= block(-3.5, 3.5, TIP_Y - 1, -OUT_L / 2 - 41, 11.2, GRIP_D + 1)
    for y in (-OUT_L / 2 - 50, TIP_Y + 22):          # 케이블타이 자리
        for s in (-1, 1):
            shell -= block(*sorted((s * 5.2, s * 7.6)), y - 2, y + 2, -1, GRIP_D + 1)
        shell -= block(-7.6, 7.6, y - 2, y + 2, -1, 1.8)
    # 팬이 빨아들이는 옆과 위의 바람길. 세로로 길어 서포트가 필요 없다.
    # 오른쪽 벽은 안테나를 붙이도록 비워 둔다.
    for y in range(-32, 23, 6):
        shell -= block(-OUT_W / 2 - 1, -IN_W / 2 + 1, y - 1.5, y + 1.5, 13, 32)
    for x in range(-15, 16, 6):
        shell -= block(x - 1.5, x + 1.5, IN_L / 2 - 1, OUT_L / 2 + 1, 13, 32)
    shell -= across(BTN_D / 2 + .3, -OUT_W / 2 - 1, -IN_W / 2 + 1, BTN_Y, BTN_Z)      # 버튼 구멍
    # 앞판 걸쇠 홈
    for s in (-1, 1):
        for y in CLIP_Y:
            shell -= block(*sorted((s * (IN_W / 2 - .5), s * (IN_W / 2 + .9))), y - 5.5, y + 5.5, DEPTH - CATCH - 1.3, DEPTH - CATCH + 1.3)
    shell -= block(-7, 7, IN_L / 2 - 1, OUT_L / 2 + 1, DEPTH - 1.4, DEPTH + 1)      # 앞판 여는 틈
    return shell


def hook(x, y, width, base, reach, thick, lip, slope):
    """x 방향 안쪽으로 물리는 세로 걸쇠. base부터 reach까지 서고 lip만큼 안으로 나온다. slope는 아래쪽 경사 길이."""
    s = 1 if x > 0 else -1
    a = abs(x)
    p = Polyline((a, base), (a + thick, base), (a + thick, reach + 2.6), (a + thick * .55, reach + 2.6),
                 (a - lip, reach + .5), (a - lip, reach), (a, reach - slope), (a, base))
    arm = Pos(0, y, 0) * extrude(Plane.XZ.offset(-width / 2) * make_face(p), width)
    return arm if s > 0 else mirror(arm, Plane.YZ)


def face():
    """앞판. 바깥면을 바닥에 놓고 출력한다. z=0이 바깥면. 앞에서 보면 좌우가 뒤집힌다."""
    part = rounded(OUT_W, OUT_L, 7.5, 0, FACE)
    part = chamfer(part.edges().group_by(Axis.Z)[0], .8)
    t = FACE - .1
    # 몸체 안으로 들어가는 턱. 걸쇠와 USB 자리는 비운다.
    skirt = rounded(IN_W - .5, IN_L - .5, 3.75, t, FACE + 3) - rounded(IN_W - 3.7, IN_L - 3.7, 2.2, t - 1, FACE + 4)
    for y in CLIP_Y:
        skirt -= block(-40, 40, y - 6.5, y + 6.5, t - .01, 9)
    part += skirt
    for s in (-1, 1):
        for y in CLIP_Y:
            a = IN_W / 2 - .25
            z = FACE + CATCH
            p = Polyline((a - 1.4, t), (a, t), (a, z - 1.1), (a + .65, z - .25), (a + .65, z + .15), (a - .7, z + 2), (a - 1.4, z + 2), (a - 1.4, t))
            f = Pos(0, y, 0) * extrude(Plane.XZ.offset(-5) * make_face(p), 10)
            part += f if s > 0 else mirror(f, Plane.YZ)
    # 팬: 위아래 턱과 양옆 걸쇠. 바람 구멍은 동심원과 살
    fan_hole = cylinder(18.5, -1, 5, 0, FAN_Y)
    for r in (6, 11, 16):
        fan_hole -= cylinder(r + .8, -2, 6, 0, FAN_Y) - cylinder(r - .8, -3, 7, 0, FAN_Y)
    for a in (45, 135):
        fan_hole -= Pos(0, FAN_Y, 1) * Rot(0, 0, a) * Box(40, 1.8, 12)
    part -= fan_hole
    h = FAN / 2 + .25
    for y0, y1 in ((FAN_Y + h, FAN_Y + h + 1.5), (FAN_Y - h - 1.3, FAN_Y - h)):
        for x in (-13, 13):
            part += block(x - 5, x + 5, y0, y1, t, FACE + 6)
    for s in (-1, 1):
        part += hook(s * (h + .05), FAN_Y, 10, t, FACE + FAN_T + .3, 1.6, .8, .2)
    # 스피커: 낮은 고리와 걸쇠 4개. 테두리 두께를 몰라 걸쇠 아래를 길게 기울였다.
    for x in range(-12, 13, 4):
        l = 2 * math.sqrt(15.5 ** 2 - x ** 2)
        part -= Pos(x, SPK_Y, -1) * extrude(Rot(0, 0, 90) * SlotOverall(l, 2), 5)
    r = SPK_D / 2 + .4
    ring = cylinder(r + 1.5, t, FACE + 1.2, 0, SPK_Y) - cylinder(r, t - 1, 9, 0, SPK_Y)
    for a in (45, 135, 225, 315):
        ring -= Pos(0, SPK_Y, 0) * Rot(0, 0, a) * block(10, 30, -5, 5, t - .01, 20)
    part += ring & block(-40, 40, -IN_L / 2 + .3, FAN_Y - h - 1.2, 0, 20)
    for a in (45, 135, 225, 315):
        part += Pos(0, SPK_Y, 0) * Rot(0, 0, a) * hook(r, 0, 8, t, FACE + 4.2, 1.4, 1.1, 3.4)
    # 앞에 새긴 이름. 바닥을 보고 찍히므로 뒤집는다.
    name = extrude(Text("R11", font_size=6, font_style=FontStyle.BOLD, font="Arial"), .6)
    return part - Pos(24, -IN_L / 2 + 3.5, -.01) * mirror(name, Plane.YZ)


def stand():
    """머리가 앞으로 무거워 바닥을 앞쪽으로 넓혔다."""
    w, d = GRIP_W + .7, GRIP_D + .7
    base = rounded(96, 100, 20, 0, 5)
    base = chamfer(base.edges().group_by(Axis.Z)[-1], 1.5)
    base += Pos(0, 14, 0) * extrude(RectangleRounded(w + 6, d + 6, 5), 36)
    base -= Pos(0, 14, 5) * extrude(RectangleRounded(w, d, .6), 40)
    # 케이블이 나가는 앞쪽 트임
    return base - block(-6, 6, -60, 14, 5, 60)


def write(name, shape):
    assert len(shape.solids()) == 1, f"{name}: 덩어리 {len(shape.solids())}개"
    export_step(shape, str(OUT / f"{name}.step"))
    path = OUT / f"{name}.stl"
    export_stl(shape, str(path), tolerance=.03, angular_tolerance=.15)
    mesh = trimesh.load(path)
    assert mesh.is_watertight and mesh.is_winding_consistent, name
    assert abs(mesh.bounds[0][2]) < .02, f"{name}: 바닥이 z=0이 아님"
    size = [round(float(v), 1) for v in mesh.extents]
    print(name, size, "mm", round(mesh.volume / 1000, 1), "cm3", flush=True)
    return mesh, dict(size_mm=size, volume_cm3=round(mesh.volume / 1000, 1))


def plate(name, items):
    scene, boxes = trimesh.Scene(), []
    for label, mesh, x, y in items:
        m = mesh.copy()
        c = (m.bounds[0] + m.bounds[1]) / 2
        m.apply_translation([x - c[0], y - c[1], 0])
        b = m.bounds
        assert b[0][0] >= 6 and b[0][1] >= 6 and b[1][0] <= 250 and b[1][1] <= 250, (name, label, b)
        for o in boxes:
            assert b[1][0] < o[0][0] or b[0][0] > o[1][0] or b[1][1] < o[0][1] or b[0][1] > o[1][1], (name, label)
        boxes.append(b)
        scene.add_geometry(m, node_name=label, geom_name=label)
    scene.export(OUT / f"{name}.3mf")


if __name__ == "__main__":
    parts = {"body": body(), "face": face(), "stand": stand()}
    done = {k: write(k, v) for k, v in parts.items()}
    m = {k: v[0] for k, v in done.items()}
    plate("1-face", [("face", m["face"], 128, 128)])
    plate("2-body-stand", [("body", m["body"], 60, 128), ("stand", m["stand"], 170, 128)])
    # 비콘 B1은 소리와 팬이 없는 작은 손잡이를 그대로 쓴다
    small = {n: trimesh.load(WAND / f"{n}.stl") for n in ("body", "lid-B1", "stand")}
    plate("3-beacon", [("beacon-body", small["body"], 60, 128), ("beacon-lid", small["lid-B1"], 150, 180), ("beacon-stand", small["stand"], 160, 80)])
    # 조립 검사. 부품을 네모와 원통으로 놓고 겹친 부피를 잰다.
    flip = Pos(0, 0, DEPTH + FACE) * Rot(0, 180, 0)          # 앞판을 몸체에 덮은 자세
    front = flip * parts["face"]
    top = FLOOR + BB_T
    inside = DEPTH                                            # 앞판 안쪽 면
    p = 2.54
    row = lambda n: BB_Y0 + 4.17 + (n - 1) * p                # USB 쪽에서 센 줄의 y. 빵판에 적힌 번호는 31 - n
    things = {
        "breadboard": block(-BB_W / 2, BB_W / 2, BB_Y0, BB_Y0 + BB_L, FLOOR, top),
        "xiao": block(1.27 - 8.9, 1.27 + 8.9, row(4) - 10.5, row(4) + 10.5, top + 2.5, top + 3.7) + block(1.27 - 4.5, 1.27 + 4.5, row(4) - 12, row(4) - 4, top + 3.7, top + 6.9),
        "plug": block(1.27 - 6, 1.27 + 6, row(4) - 12 - 27, row(4) - 13.1, top + 5.3 - 3.5, top + 5.3 + 3.5),
        "amp": block(-5.1, 12.7, row(13) - 9.7, row(13) + 9.7, top + 2.5, top + 14.5),
        "mosfet": block(-6.2, -1.4, row(21) - 5.2, row(21) + 5.2, top, top + 23),
        "capacitor": block(-24, -12, row(26) - 5, row(26) + 5, top, top + 14),
        "jumpers": block(-24, 24, row(4) - 8, row(23), top, top + 20),
        "fan": block(-FAN / 2, FAN / 2, FAN_Y - FAN / 2, FAN_Y + FAN / 2, inside - FAN_T, inside),
        "speaker-rim": cylinder(SPK_D / 2, inside - 1.5, inside, 0, SPK_Y),
        "speaker-back": cylinder(16, inside - 16, inside - 1.5, 0, SPK_Y),
        "button": across(BTN_D / 2, -OUT_W / 2, -OUT_W / 2 + BTN_IN, BTN_Y, BTN_Z),
        "button-nut": across(BTN_NUT / 2, -IN_W / 2, -IN_W / 2 + 3, BTN_Y, BTN_Z),
    }
    vol = lambda a, b: round(sum(s.volume for s in (a & b).solids()) if (a & b) else 0, 2)
    clash = {"body-face": vol(parts["body"], front)}
    for k, v in things.items():
        clash[f"body-{k}"], clash[f"face-{k}"] = vol(parts["body"], v), vol(front, v)
    for a, b in (("jumpers", "fan"), ("jumpers", "speaker-back"), ("amp", "speaker-back"), ("capacitor", "fan"), ("mosfet", "fan"), ("fan", "speaker-rim"),
                 *((b, o) for b in ("button", "button-nut") for o in ("breadboard", "xiao", "amp", "mosfet", "capacitor", "jumpers", "fan", "speaker-back"))):
        clash[f"{a}-{b}"] = vol(things[a], things[b])
    standing = Rot(90, 0, 0) * parts["body"]                  # 앞면이 -y를 본다
    bb = standing.bounding_box()
    standing = Pos(0, 14 + GRIP_D / 2 , 5.05 - bb.min.Z) * standing
    clash["body-stand"] = vol(standing, parts["stand"])
    # 무게중심이 받침 안에 얼마나 들어오는지. 케이스는 PLA 40%로, 부품은 어림값(g)
    mass = {"body": (parts["body"].volume / 1000 * 1.24 * .45, standing.center().Y), "face": (parts["face"].volume / 1000 * 1.24 * .6, 28 - DEPTH),
            "bb": (45, 28 - 8), "fan": (12, 28 - 42), "speaker": (30, 28 - 40)}
    cog = sum(a * b for a, b in mass.values()) / sum(a for a, _ in mass.values())
    report = {**{k: v[1] for k, v in done.items()}, "clash_mm3": clash, "stand": dict(cog_y=round(cog, 1), base_y=[-50, 50])}
    (OUT / "check.json").write_text(json.dumps(report, indent=1, ensure_ascii=False), encoding="utf-8")
    print(json.dumps({k: v for k, v in clash.items() if v}), report["stand"])
