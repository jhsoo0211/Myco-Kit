"""STL·STEP·DXF를 사이트가 내려주는 zip으로 묶는다. 실행: python3 tools/cad/pack.py <만든 폴더>"""
import sys
import zipfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from outline import SPEC, outer_size

ROOT = Path(__file__).resolve().parents[2]
SRC, OUT = Path(sys.argv[1]), ROOT / "public" / "cad"


def readme(m):
    p, (ow, oh, oz) = SPEC["print"], outer_size(m)
    w, h, d = m["size_mm"]
    dxf = "\n- DXF: 완성품 윤곽(안쪽 윗면) 1:1, 단위 mm" if m["dxf"] else ""
    outer = f"약 {ow} x {oh} x {oz} mm" if m["shape"] != "hexagon" else f"마주 보는 변 사이 약 {ow} mm, 높이 {oz} mm"
    return f"""MyCo-Kit 몰드 - {m['name']}

크기
- 완성품(몰드 안쪽): {w} x {h} x {d} mm (윗면 기준, 벽이 {p['draft_deg']:g}도 기울어 바닥은 조금 작습니다)
- 몰드 바깥: {outer}
- 벽 {p['wall_mm']:g} mm, 바닥 {p['floor_mm']:g} mm

파일
- STL: 3D 프린트용. 슬라이서에서 단위를 mm로 엽니다.
- STEP: CAD에서 고칠 때 씁니다.{dxf}

출력 설정(권장)
- 노즐 0.4 mm, 레이어 0.2 mm, PLA 또는 PETG
- 바닥이 아래로 가게 놓으면 서포트가 필요 없도록 설계했습니다.

확인한 것과 아직 확인하지 않은 것
- 파일의 치수와 면이 닫혀 있는지는 프로그램으로 확인했습니다.
- 실제로 출력하거나 균사체를 채워 보지는 않았습니다. 먼저 하나만 출력해 보세요.

라이선스: CC BY-NC-SA 4.0 (https://creativecommons.org/licenses/by-nc-sa/4.0/deed.ko)
"""


OUT.mkdir(parents=True, exist_ok=True)
for m in SPEC["molds"]:
    files = {f"{m['id']}.{e}": (SRC / f"{m['id']}.{e}").read_bytes() for e in ["stl", "step"] + ["dxf"] * m["dxf"]}
    files["README.txt"] = readme(m).encode("utf-8")
    with zipfile.ZipFile(OUT / f"{m['id']}.zip", "w", zipfile.ZIP_DEFLATED, compresslevel=9) as z:
        for name, data in files.items():
            info = zipfile.ZipInfo(name, (2026, 1, 1, 0, 0, 0))  # 같은 내용이면 같은 zip이 되게 시각을 고정
            info.compress_type, info.external_attr = zipfile.ZIP_DEFLATED, 0o644 << 16
            z.writestr(info, data)
    print(m["id"], (OUT / f"{m['id']}.zip").stat().st_size, list(files))
