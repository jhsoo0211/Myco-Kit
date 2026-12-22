"""STEP과 DXF를 만든다. 실행: python tools/cad/build_step.py <출력 폴더>  (필요: cadquery 2.8)"""
import math
import sys
from pathlib import Path

import cadquery as cq

sys.path.insert(0, str(Path(__file__).resolve().parent))
from outline import SPEC, corners, sections


def wire(mold, z, d):
    at = lambda c, a: cq.Vector(c[0] + c[2] * math.cos(a), c[1] + c[2] * math.sin(a), z)
    cs = corners(mold, d)
    edges = []
    for i, c in enumerate(cs):
        edges.append(cq.Edge.makeThreePointArc(at(c, c[3]), at(c, (c[3] + c[4]) / 2), at(c, c[4])))
        a, b = at(c, c[4]), at(cs[(i + 1) % len(cs)], cs[(i + 1) % len(cs)][3])
        if (a - b).Length > 1e-6:
            edges.append(cq.Edge.makeLine(a, b))
    return cq.Wire.assembleEdges(edges)


def loft(mold, secs):
    body = None
    for (z0, d0), (z1, d1) in zip(secs, secs[1:]):
        part = cq.Solid.makeLoft([wire(mold, z0, d0), wire(mold, z1, d1)], True)
        body = part if body is None else body.fuse(part)
    return body


def main(out):
    out.mkdir(parents=True, exist_ok=True)
    for m in SPEC["molds"]:
        outer, inner = sections(m)
        solid = cq.Workplane(obj=loft(m, outer).cut(loft(m, inner)))
        assert solid.val().isValid() and solid.solids().size() == 1, m["id"]
        cq.exporters.export(solid, str(out / f"{m['id']}.step"))
        bb = solid.val().BoundingBox()
        print(m["id"], "STEP", round(bb.xlen, 2), round(bb.ylen, 2), round(bb.zlen, 2), "부피", round(solid.val().Volume(), 1))
        if m["dxf"]:
            # 완성품 윤곽(안쪽 윗면) 하나만 넣는다. 판재를 이 크기로 자르는 데 쓴다.
            cq.exporters.export(cq.Workplane(obj=wire(m, 0, 0)), str(out / f"{m['id']}.dxf"))


main(Path(sys.argv[1]))
