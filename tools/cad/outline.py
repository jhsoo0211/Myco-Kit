"""몰드 윤곽과 단면. Blender(STL)와 cadquery(STEP·DXF)가 같은 식을 쓰도록 여기에만 둔다.

윤곽은 직선과 원호로 된 닫힌 도형이다. d만큼 바깥(+)·안쪽(-)으로 민 윤곽을 돌려준다.
"""
import json
import math
from pathlib import Path

HERE = Path(__file__).resolve().parent
SPEC = json.loads((HERE / "molds.json").read_text(encoding="utf-8"))
MIN_R = 0.4


def corners(mold, d):
    """모서리마다 (원호 중심 x, y, 반지름, 시작각, 끝각). 반시계 방향."""
    w, h, _ = mold["size_mm"]
    q = math.pi / 2
    r = max(mold["corner_mm"] + d, MIN_R)
    x, y = w / 2 + d, h / 2 + d
    if mold["shape"] == "rect":
        return [(x - r, y - r, r, 0, q), (-x + r, y - r, r, q, 2 * q),
                (-x + r, -y + r, r, 2 * q, 3 * q), (x - r, -y + r, r, 3 * q, 4 * q)]
    if mold["shape"] == "circle":
        return [(0, 0, x, i * q, (i + 1) * q) for i in range(4)]
    if mold["shape"] == "hexagon":
        # 마주 보는 변 사이가 w, 꼭짓점은 위아래를 향한다.
        reach = (x - r) / math.cos(math.pi / 6)
        out = []
        for i in range(6):
            a = math.pi / 6 + i * math.pi / 3
            out.append((reach * math.cos(a), reach * math.sin(a), r, a - math.pi / 6, a + math.pi / 6))
        return out
    if mold["shape"] == "arch":
        # 위쪽은 반지름 w/2 반원, 아래는 (h - w/2)만큼 곧은 다리.
        cy = h / 2 - w / 2
        return [(0, cy, x, 0, q), (0, cy, x, q, 2 * q),
                (-x + r, -y + r, r, 2 * q, 3 * q), (x - r, -y + r, r, 3 * q, 4 * q)]
    raise ValueError(mold["shape"])


def sections(mold):
    """(바깥 단면, 안쪽 단면). 단면은 (높이 z, 밀어낸 거리 d) 목록이고 아래에서 위로 간다."""
    p = SPEC["print"]
    t = math.tan(math.radians(p["draft_deg"]))
    depth = mold["size_mm"][2]
    top = depth + p["floor_mm"]
    wall, rim, ch = p["wall_mm"], p["rim_out_mm"], p["floor_chamfer_mm"]
    slope = lambda z: -(top - z) * t  # 위로 갈수록 넓어져 완성품이 빠진다
    under = top - p["rim_height_mm"] - rim  # 테두리 아래는 45도라 서포트가 필요 없다
    outer = [(0, wall + slope(0)), (under, wall + slope(under)),
             (top - p["rim_height_mm"], wall + rim + slope(under)), (top, wall + rim + slope(under))]
    inner = [(p["floor_mm"], slope(p["floor_mm"]) - ch), (p["floor_mm"] + ch, slope(p["floor_mm"] + ch)), (top, 0)]
    return outer, inner


def outer_size(mold):
    outer, _ = sections(mold)
    d = max(o[1] for o in outer)
    w, h, _ = mold["size_mm"]
    return round(w + 2 * d, 1), round(h + 2 * d, 1), outer[-1][0]
