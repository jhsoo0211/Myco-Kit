"""public/cad의 zip을 열어 STL 치수·닫힘·부피와 파일 구성을 확인한다. 표준 라이브러리만 쓴다.

python3 tools/cad/check_files.py          # CI
python  tools/cad/check_files.py --step   # cadquery가 있으면 STEP 치수·부피까지 비교
"""
import re
import struct
import sys
import tempfile
import zipfile
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from outline import SPEC, sections

ROOT = Path(__file__).resolve().parents[2]


def read_stl(data):
    n = struct.unpack_from("<I", data, 80)[0]
    assert len(data) == 84 + 50 * n, "STL 길이가 맞지 않는다"
    tris = []
    for i in range(n):
        v = struct.unpack_from("<12f", data, 84 + 50 * i)[3:]
        tris.append([tuple(round(c, 4) for c in v[k:k + 3]) for k in (0, 3, 6)])
    return tris


def check(mold, step):
    path = ROOT / "public" / "cad" / f"{mold['id']}.zip"
    with zipfile.ZipFile(path) as z:
        got = {n: z.read(n) for n in z.namelist()}
    want = {"README.txt"} | {f"{mold['id']}.{e}" for e in ["stl", "step"] + ["dxf"] * mold["dxf"]}
    assert set(got) == want, f"{path.name}: 파일 구성이 다르다 {sorted(got)}"
    tris = read_stl(got[f"{mold['id']}.stl"])
    edges = Counter((t[a], t[b]) for t in tris for a, b in ((0, 1), (1, 2), (2, 0)))
    assert all(c == 1 and edges[(b, a)] == 1 for (a, b), c in edges.items()), "면이 닫혀 있지 않다"
    size = [max(p[k] for t in tris for p in t) - min(p[k] for t in tris for p in t) for k in range(3)]
    vol = sum(a[0] * (b[1] * c[2] - b[2] * c[1]) - a[1] * (b[0] * c[2] - b[2] * c[0]) + a[2] * (b[0] * c[1] - b[1] * c[0])
              for a, b, c in tris) / 6
    assert vol > 0, "면이 뒤집혔다"
    # 안쪽 윗면(완성품 크기): 맨 위 높이에서 가장 안쪽 고리
    outer, _ = sections(mold)
    grow = 2 * outer[-1][1]
    inside = [size[0] - grow, size[1] - grow, size[2] - SPEC["print"]["floor_mm"]]
    for g, w in zip(inside, mold["size_mm"]):
        assert abs(g - w) < 0.6, f"{mold['id']}: 완성품 크기 {inside} != {mold['size_mm']}"
    note = ""
    if step:
        import cadquery as cq
        with tempfile.TemporaryDirectory() as d:
            f = Path(d) / "m.step"
            f.write_bytes(got[f"{mold['id']}.step"])
            s = cq.importers.importStep(str(f)).val()
        bb = s.BoundingBox()
        for g, w in zip((bb.xlen, bb.ylen, bb.zlen), size):
            assert abs(g - w) < 0.05, "STEP과 STL의 치수가 다르다"
        assert abs(s.Volume() - vol) / s.Volume() < 0.005, "STEP과 STL의 부피가 다르다"
        note = f" · STEP 부피 차이 {abs(s.Volume() - vol) / s.Volume():.3%}"
    print(f"{mold['id']}: 완성품 {[round(x, 1) for x in inside]} · 바깥 {[round(x, 1) for x in size]} · 플라스틱 {vol / 1000:.1f} cm3{note}")


ids = set(re.findall(r"downloadUrl: asset\('/cad/([\w-]+)\.zip'\)", (ROOT / "src/pages/CAD.tsx").read_text(encoding="utf-8")))
assert ids == {m["id"] for m in SPEC["molds"]}, f"페이지의 다운로드 목록과 몰드 목록이 다르다: {ids}"
for m in SPEC["molds"]:
    check(m, "--step" in sys.argv)
