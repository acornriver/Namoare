import numpy as np, struct
from PIL import Image, ImageDraw
def load_stl(p):
    b = open(p, 'rb').read()
    n = struct.unpack('<I', b[80:84])[0]
    if 84 + n * 50 == len(b):
        a = np.frombuffer(b[84:84 + n * 50], dtype=np.dtype([('n', '<f4', 3), ('v', '<f4', (3, 3)), ('a', '<u2')]))
        return a['v'].astype(float)
    v = [list(map(float, l.split()[1:])) for l in b.decode().splitlines() if l.strip().startswith('vertex')]
    return np.array(v).reshape(-1, 3, 3)
def rot(yaw, pitch):
    cy, sy, cp, sp = np.cos(yaw), np.sin(yaw), np.cos(pitch), np.sin(pitch)
    Ry = np.array([[cy, -sy, 0], [sy, cy, 0], [0, 0, 1]])
    Rx = np.array([[1, 0, 0], [0, cp, -sp], [0, sp, cp]])
    return Rx @ Ry
def draw(img, parts, yaw, pitch, dist, center, scale, cx, cy, light=(-.4, -.6, .7), cull=True):
    """parts: list of (tris (N,3,3) world, base brightness 0..1, alpha). y up is z. Painter sort."""
    R = rot(yaw, pitch); L = np.array(light) / np.linalg.norm(light)
    polys = []
    for tris, tone, two_sided in parts:
        P = (tris - center) @ R.T            # x right, y depth, z up
        nrm = np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0]); ln = np.linalg.norm(nrm, axis=1); ok = ln > 1e-9
        nrm[ok] /= ln[ok, None]
        facing = nrm[:, 1] < 0               # toward camera (camera at -y)
        if not two_sided and cull: keep = facing & ok
        else: keep = ok; nrm = np.where(facing[:, None], nrm, -nrm)
        P, nrm = P[keep], nrm[keep]
        d = P[..., 1] + dist
        sx = cx + scale * P[..., 0] / d * dist; sy = cy - scale * P[..., 2] / d * dist
        lam = np.clip(nrm @ L, 0, 1)
        sh = tone * (.22 + .78 * lam ** .9)
        depth = d.mean(1)
        for k in range(len(P)):
            polys.append((depth[k], [(sx[k, 0], sy[k, 0]), (sx[k, 1], sy[k, 1]), (sx[k, 2], sy[k, 2])], sh[k]))
    polys.sort(key=lambda p: -p[0])
    dr = ImageDraw.Draw(img)
    bg = np.array([10, 10, 10]); ink = np.array([242, 240, 232])
    for _, pts, s in polys:
        c = tuple(int(v) for v in bg + (ink - bg) * s)
        dr.polygon(pts, fill=c)
    return img

def project(pts, yaw, pitch, dist, center, scale, cx, cy):
    R = rot(yaw, pitch); P = (np.asarray(pts, float) - center) @ R.T
    d = P[..., 1] + dist
    return np.stack([cx + scale * P[..., 0] / d * dist, cy - scale * P[..., 2] / d * dist], -1), d
