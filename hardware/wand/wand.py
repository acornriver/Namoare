"""NAMOARE 손잡이 시험기. 단위 mm. 치수를 바꾸고 다시 실행하면 STL, STEP, 3MF를 새로 만든다.
필요한 것: Python 3.12, pip install build123d trimesh networkx lxml (Windows의 Arial 글꼴 사용)
실행: python wand.py
"""
from pathlib import Path
import math
import json
import trimesh
from build123d import *

OUT = Path(__file__).parent / "print"
OUT.mkdir(exist_ok=True)

# 부품 치수 (Seeed 공개 치수)
BOARD_W, BOARD_L, BOARD_T = 17.8, 21.0, 1.2
# 가정값. 실물이 오면 fit 조각으로 확인한다.
PLUG_W, PLUG_H = 13.0, 8.0       # USB-C 플러그 손잡이가 지나갈 통로
CABLE_W = 7.0                    # 케이블 통로
SIDE = 0.2                       # 보드 옆 여유, 한쪽

HEAD_R, WALL, FLOOR, DEPTH = 36.0, 3.0, 2.0, 22.0
POST = 14.0                      # 보드 바닥 높이. 아래로 납땜한 핀(약 11)도 들어간다
GRIP_W, GRIP_L = 30.0, 112.0
USB_Y = -20.0                    # USB 쪽 보드 끝
IN_R = HEAD_R - WALL
TIP_Y = -HEAD_R - GRIP_L + 6
CATCH = 12.0                     # 뚜껑 걸쇠가 걸리는 깊이, 앞 테두리에서


def block(x0, x1, y0, y1, z0, z1):
    return Pos((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2) * Box(x1 - x0, y1 - y0, z1 - z0)


def cylinder(r, z0, z1, x=0, y=0):
    return Pos(x, y, (z0 + z1) / 2) * Cylinder(r, z1 - z0)


def cradle():
    """보드 받침 2개, 끝막이, 양옆 걸쇠."""
    top, far = POST + BOARD_T, USB_Y + BOARD_L
    part = block(-5, 5, USB_Y + .5, USB_Y + 4, 0, POST)
    part += block(-5, 5, far - 3.5, far + .3, 0, POST)
    part += block(-5, 5, far + .3, 8, 0, top + .8)     # 안테나 턱까지 이어 플러그 미는 힘을 받는다
    # 케이블을 당겨도 보드가 빠지지 않는 모서리 턱. 층이 벌어지지 않게 손잡이 벽까지 잇는다.
    for s in (-1, 1):
        x = sorted((s * 6.8, s * 10.7))
        part += block(*x, -IN_R, USB_Y - .25, 0, top + .8)
    part += block(-5, 5, 7, 10, 0, 11.9)                       # 턱 속으로 물려 한 덩어리로 만든다
    part += block(-2.5, 2.5, -IN_R, far, 0, 11)                # 얇은 바닥이 휘지 않게 손잡이까지 잇는 등뼈
    mid = USB_Y + BOARD_L / 2
    for s in (-1, 1):
        a = BOARD_W / 2 + SIDE
        # 두께 1.5, 걸림 0.7. 보드 폭이 17.5여도 한쪽이 풀리지 않는다.
        profile = Polyline((a, 0), (a + 1.5, 0), (a + 1.5, top + 2.8), (a + .7, top + 2.8),
                           (a - .7, top + 1.2), (a, top + .35), (a, 0))
        arm = extrude(Plane.XZ.offset(-mid - 4) * make_face(profile), 8)
        part += arm if s > 0 else mirror(arm, Plane.YZ)
    return part


def body():
    grip = Pos(0, (TIP_Y - HEAD_R + 8) / 2, 0) * extrude(
        RectangleRounded(GRIP_W, -HEAD_R + 8 - TIP_Y, 7), DEPTH)
    grip = chamfer(grip.edges().group_by(Axis.Z)[-1], 1.2)   # 손에 닿는 앞 모서리
    shell = cylinder(HEAD_R, 0, DEPTH) + grip
    shell = chamfer(shell.edges().group_by(Axis.Z)[0], 1.4)
    shell -= cylinder(IN_R, FLOOR, DEPTH + 1)
    # USB 플러그와 케이블 통로
    shell -= block(-PLUG_W / 2, PLUG_W / 2, -64, -IN_R + 4, POST + BOARD_T + 1.6 - PLUG_H / 2 - 1, DEPTH + 1)
    shell -= block(-CABLE_W / 2, CABLE_W / 2, TIP_Y - 1, -63, 12, DEPTH + 1)
    # 케이블타이 자리 2곳. 뒷면 홈으로 묻어 손에 걸리지 않는다.
    for y in (-72, TIP_Y + 34):
        for s in (-1, 1):
            shell -= block(*sorted((s * 5.2, s * 7.4)), y - 2, y + 2, -1, DEPTH + 1)
        shell -= block(-7.4, 7.4, y - 2, y + 2, -1, 1.8)
    # 안테나 붙이는 평평한 턱. 44 x 15
    shelf = block(-23, 23, 8, 23, FLOOR - .1, 12) & cylinder(IN_R + .5, 0, DEPTH)
    shell += shelf
    # 뚜껑 걸쇠가 들어가는 양옆 홈
    for s in (-1, 1):
        shell -= block(*sorted((s * (IN_R - 1), s * (IN_R + .8))), -6, 6, DEPTH - CATCH - 1.4, DEPTH - CATCH + 1.4)
    # 봉 안테나를 밖으로 내거나 뚜껑을 들어 올릴 때 쓰는 홈
    shell -= block(-5, 5, IN_R - 3, HEAD_R + 1, 13, DEPTH + 1)
    return shell + (cradle() & block(-20, 20, -IN_R, 10, 1.9, 30))


def lid(label):
    """앞면을 바닥에 놓고 출력한다. z=0이 앞면."""
    part = cylinder(HEAD_R, 0, 2)
    part = chamfer(part.edges().group_by(Axis.Z)[0], .6)
    r = IN_R - .25
    part += cylinder(r, 1.9, 6) - cylinder(r - 1.8, 1.8, 7)
    # 양옆 걸쇠. 길이 13, 두께 1.2로 휘어서 홈에 걸린다.
    part -= block(-HEAD_R, HEAD_R, -7, 7, 2, 7)
    for s in (-1, 1):
        tip = 2 + CATCH + 1.6
        # 끝을 비스듬히 깎아 테두리에 걸리지 않고 들어간다
        finger = cylinder(r, 1.9, tip - .9) + Pos(0, 0, tip - .45) * Cone(r, r - .6, .9) - cylinder(r - 1.2, 1.8, 20)
        part += finger & block(*sorted((s * 20, s * 40)), -5, 5, 0, 20)
        z = 2 + CATCH
        bump = make_face(Polyline((r - .6, z - 1.1), (r + .1, z - 1.1), (r + .6, z - .2), (r + .6, z + .2),
                                  (r - .6, z + 1.55), (r - .6, z - 1.1)))
        bump = extrude(Plane.XZ.offset(-3) * bump, 6)
        part += bump if s > 0 else mirror(bump, Plane.YZ)
    part -= block(-9, 9, -HEAD_R - 1, -IN_R + 6, 2, 7)
    part -= block(-7, 7, IN_R - 5, HEAD_R + 1, 2, 7)
    # 보드 창: BOOT, RESET, LED를 뚜껑을 열지 않고 본다
    part -= block(-12, 12, USB_Y - 1, USB_Y + BOARD_L + 1, -1, 3)
    # 선풍기 날 모양 구멍
    for a in (-26, 0, 26):
        for s in (0, 180):
            t = math.radians(a if s == 0 else 180 - a)
            p, q = [Vector(k * math.cos(t), k * math.sin(t)) for k in (18.5, 27)]
            slot = extrude(SlotCenterToCenter((q - p).length, 3), 4)
            part -= Pos((p.X + q.X) / 2, (p.Y + q.Y) / 2, -1) * Rot(0, 0, math.degrees(t)) * slot
    text = extrude(Text(label, font_size=13, font_style=FontStyle.BOLD, font="Arial"), .7)
    # 바닥을 보고 찍히므로 좌우를 뒤집어 새긴다
    return part - Pos(0, 17, -.01) * mirror(text, Plane.YZ)


def stand():
    w, d, wall = GRIP_W + .6, DEPTH + .6, 3
    part = chamfer(cylinder(45, 0, 5).edges().group_by(Axis.Z)[-1], 1.5)
    sleeve = extrude(RectangleRounded(w + 2 * wall, d + 2 * wall, 5), 34)
    part += sleeve
    part -= Pos(0, 0, 5) * extrude(RectangleRounded(w, d, .6), 40)
    part -= block(-6, 6, -60, 0, 5, 40)
    return part


def fit():
    """먼저 뽑는 끼움 확인 조각. 보드 받침과 플러그 통로만 있다."""
    part = block(-15, 15, -40, 10, 0, 2) + (cradle() & block(-20, 20, -40, 10, 0, 30))
    for s in (-1, 1):
        part += block(*sorted((s * PLUG_W / 2, s * (PLUG_W / 2 + 2))), -40, -30, 0, DEPTH)
    return part


def write(name, shape):
    solids = shape.solids()
    assert len(solids) == 1, f"{name}: 덩어리 {len(solids)}개"
    export_step(shape, str(OUT / f"{name}.step"))
    path = OUT / f"{name}.stl"
    export_stl(shape, str(path), tolerance=.03, angular_tolerance=.15)
    mesh = trimesh.load(path)
    assert mesh.is_watertight and mesh.is_winding_consistent, name
    assert abs(mesh.bounds[0][2]) < .02, f"{name}: 바닥이 z=0이 아님"
    size = [round(float(v), 1) for v in mesh.extents]
    assert max(size) <= 250, name
    print(name, size, "mm", round(mesh.volume / 1000, 1), "cm3")
    return mesh, dict(size_mm=size, volume_cm3=round(mesh.volume / 1000, 1))


def plate(name, items):
    """겹치지 않게 놓은 조각들을 P2S 판 하나로 저장한다."""
    scene, boxes = trimesh.Scene(), []
    for label, mesh, x, y in items:
        m = mesh.copy()
        c = (m.bounds[0] + m.bounds[1]) / 2
        m.apply_translation([x - c[0], y - c[1], 0])
        b = m.bounds
        assert b[0][0] >= 6 and b[0][1] >= 6 and b[1][0] <= 250 and b[1][1] <= 250, (name, label, b)
        for other in boxes:
            assert b[1][0] < other[0][0] or b[0][0] > other[1][0] or b[1][1] < other[0][1] or b[0][1] > other[1][1], (name, label)
        boxes.append(b)
        scene.add_geometry(m, node_name=label, geom_name=label)
    scene.export(OUT / f"{name}.3mf")


if __name__ == "__main__":
    parts = {"fit": fit(), "body": body(), "stand": stand(), **{f"lid-{n}": lid(n) for n in ("B1", "R11", "R12")}}
    done = {k: write(k, v) for k, v in parts.items()}
    m = {k: v[0] for k, v in done.items()}
    plate("0-fit", [("fit", m["fit"], 128, 128)])
    plate("1-one-set", [("body", m["body"], 60, 128), ("lid", m["lid-R11"], 150, 170), ("stand", m["stand"], 160, 80)])
    plate("2-bodies", [(f"body{i + 1}", m["body"], 50 + 78 * i, 128) for i in range(3)])
    plate("3-lids-stands", [(n, m[n], 50 + 78 * i, 210) for i, n in enumerate(("lid-B1", "lid-R11", "lid-R12"))]
          + [("stand1", m["stand"], 60, 118), ("stand2", m["stand"], 158, 118)])
    # 조립 검사. 보드, 플러그, 뚜껑의 간섭 부피
    b = parts["body"]
    z = POST + BOARD_T
    board = block(-BOARD_W / 2, BOARD_W / 2, USB_Y, USB_Y + BOARD_L, POST, z)
    pins = block(-8.9, -6.4, USB_Y + 1.5, USB_Y + 19.5, POST - 11, POST) + block(6.4, 8.9, USB_Y + 1.5, USB_Y + 19.5, POST - 11, POST)
    port = block(-4.5, 4.5, USB_Y - 1.5, USB_Y + 6, z, z + 3.2)
    plug = block(-6, 6, USB_Y - 28, USB_Y - 2.6, z + 1.6 - 3.5, z + 1.6 + 3.5)
    cover = Pos(0, 0, DEPTH + 2) * Rot(0, 180, 0) * parts["lid-R11"]
    grip = Rot(90, 0, 0) * Pos(0, 0, 0) * b
    clash = lambda p, q: round(sum(s.volume for s in (p & q).solids()) if (p & q) else 0, 2)
    report = {k: v[1] for k, v in done.items()}
    report["clash_mm3"] = {"body-board": clash(b, board), "body-pins": clash(b, pins), "body-port": clash(b, port),
                           "body-plug": clash(b, plug), "body-lid": clash(b, cover), "lid-plug": clash(cover, plug), "lid-port": clash(cover, port)}
    placed = Rot(90, 0, 0) * b
    bb = placed.bounding_box()
    placed = Pos(0, -(bb.min.Y + bb.max.Y) / 2, 5.05 - bb.min.Z) * placed
    report["clash_mm3"]["body-stand"] = clash(placed, parts["stand"])
    (OUT / "check.json").write_text(json.dumps(report, indent=1, ensure_ascii=False), encoding="utf-8")
    print(report["clash_mm3"])
