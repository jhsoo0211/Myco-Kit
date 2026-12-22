"""Blender로 몰드 STL과 미리보기 그림을 만든다.

blender -b --python-exit-code 1 --python tools/cad/build_molds.py -- <STL 폴더> <그림 폴더> [--samples 128]
"""
import math
import sys
from pathlib import Path

import bmesh
import bpy
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
from outline import SPEC, corners, sections

ARGS = sys.argv[sys.argv.index("--") + 1:]
STL, IMG = Path(ARGS[0]), Path(ARGS[1])
SAMPLES = int(ARGS[ARGS.index("--samples") + 1]) if "--samples" in ARGS else 128
FLOOR = "#EFDDB2"
STEPS = 24  # 90도 원호를 나누는 수


def ring(bm, mold, z, d):
    pts = []
    for cx, cy, r, a0, a1 in corners(mold, d):
        n = max(4, round(STEPS * (a1 - a0) / (math.pi / 2)))
        for i in range(n + 1):
            a = a0 + (a1 - a0) * i / n
            pts.append(Vector((cx + r * math.cos(a), cy + r * math.sin(a), z)))
    out = []
    for p in pts:  # 원처럼 이어지는 원호는 끝점이 겹친다
        if not out or (p - out[-1]).length > 1e-5:
            out.append(p)
    if (out[0] - out[-1]).length < 1e-5:
        out.pop()
    return [bm.verts.new(p) for p in out]


def bridge(bm, a, b):
    n = len(a)
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new((a[i], a[j], b[j], b[i]))


def mold_mesh(mold):
    bm = bmesh.new()
    outer, inner = sections(mold)
    o = [ring(bm, mold, z, d) for z, d in outer]
    i = [ring(bm, mold, z, d) for z, d in inner]
    bm.faces.new(list(reversed(o[0])))
    for a, b in zip(o, o[1:]):
        bridge(bm, a, b)
    bridge(bm, o[-1], i[-1])
    for a, b in zip(reversed(i), list(reversed(i))[1:]):
        bridge(bm, a, b)
    bm.faces.new(i[0])
    return finish(bm, mold["id"])


def piece_mesh(mold):
    """몰드 안을 채운 모양(완성품)."""
    bm = bmesh.new()
    _, inner = sections(mold)
    r = [ring(bm, mold, z, d) for z, d in inner]
    bm.faces.new(list(reversed(r[0])))
    for a, b in zip(r, r[1:]):
        bridge(bm, a, b)
    bm.faces.new(r[-1])
    return finish(bm, mold["id"] + "-piece")


def finish(bm, name):
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    assert all(e.is_manifold for e in bm.edges), f"{name}: 열린 모서리가 있다"
    assert bm.calc_volume(signed=True) > 0, f"{name}: 면이 뒤집혔다"
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    return ob


def srgb(h):
    c = [int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    return [x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in c] + [1]


def material(name, color, rough, bump=None):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    b = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    b.inputs["Base Color"].default_value = color
    b.inputs["Roughness"].default_value = rough
    if bump == "layers":  # 0.2mm 층이 보일 정도의 가는 결
        w = nt.nodes.new("ShaderNodeTexWave")
        w.bands_direction = "Z"
        w.inputs["Scale"].default_value = 0.8
        co = nt.nodes.new("ShaderNodeTexCoord")
        bp = nt.nodes.new("ShaderNodeBump")
        bp.inputs["Strength"].default_value = 0.12
        nt.links.new(co.outputs["Object"], w.inputs["Vector"])
        nt.links.new(w.outputs["Color"], bp.inputs["Height"])
        nt.links.new(bp.outputs["Normal"], b.inputs["Normal"])
    if bump == "mycelium":  # 흰 균사 사이로 배지 알갱이가 비친다
        co = nt.nodes.new("ShaderNodeTexCoord")
        fine = nt.nodes.new("ShaderNodeTexNoise")
        fine.inputs["Scale"].default_value = 0.35
        fine.inputs["Detail"].default_value = 8
        spot = nt.nodes.new("ShaderNodeTexNoise")
        spot.inputs["Scale"].default_value = 0.14
        spot.inputs["Detail"].default_value = 4
        ramp = nt.nodes.new("ShaderNodeValToRGB")
        ramp.color_ramp.elements[0].position = 0.34
        ramp.color_ramp.elements[0].color = srgb("#DAC6A2")
        ramp.color_ramp.elements[1].position = 0.5
        ramp.color_ramp.elements[1].color = color
        bp = nt.nodes.new("ShaderNodeBump")
        bp.inputs["Strength"].default_value = 0.7
        bp.inputs["Distance"].default_value = 1.2
        for n in (fine, spot):
            nt.links.new(co.outputs["Object"], n.inputs["Vector"])
        nt.links.new(spot.outputs["Fac"], ramp.inputs["Fac"])
        nt.links.new(ramp.outputs["Color"], b.inputs["Base Color"])
        nt.links.new(fine.outputs["Fac"], bp.inputs["Height"])
        nt.links.new(bp.outputs["Normal"], b.inputs["Normal"])
    return m


def bevel(ob, width):
    mod = ob.modifiers.new("edge", "BEVEL")
    mod.width, mod.segments, mod.limit_method, mod.angle_limit = width, 3, "ANGLE", math.radians(40)
    for p in ob.data.polygons:  # 평평한 바닥과 윗면은 각지게 둔다
        p.use_smooth = abs(p.normal.z) < 0.99
    ob.modifiers.new("wn", "WEIGHTED_NORMAL").keep_sharp = True


def area(name, loc, size, power, target):
    li = bpy.data.lights.new(name, "AREA")
    li.size, li.energy = size, power
    ob = bpy.data.objects.new(name, li)
    ob.location = loc
    ob.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    bpy.context.scene.collection.objects.link(ob)


def camera(loc, target, lens):
    c = bpy.data.cameras.new("cam")
    c.lens, c.clip_end = lens, 10000
    ob = bpy.data.objects.new("cam", c)
    ob.location = loc
    ob.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    bpy.context.scene.collection.objects.link(ob)
    bpy.context.scene.camera = ob
    return ob


def fit(cam, objs, target, margin):
    """물체가 화면에 여백을 두고 꼭 들어오게 카메라 거리를 맞춘다."""
    from bpy_extras.object_utils import world_to_camera_view
    sc = bpy.context.scene
    away = (cam.location - Vector(target)).normalized()
    dist = 120
    while dist < 5000:
        cam.location = Vector(target) + away * dist
        bpy.context.view_layer.update()
        pts = [world_to_camera_view(sc, cam, o.matrix_world @ v.co) for o in objs for v in o.data.vertices]
        if all(margin < p.x < 1 - margin and margin < p.y < 1 - margin for p in pts):
            return
        dist *= 1.03
    raise RuntimeError("카메라 맞춤 실패")


def studio(w, h, floor):
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    prefs = bpy.context.preferences.addons["cycles"].preferences
    try:
        prefs.compute_device_type = "METAL"
        prefs.get_devices()
        for d in prefs.devices:
            d.use = d.type == "METAL"
        sc.cycles.device = "GPU"
    except TypeError:
        pass  # Metal이 없는 컴퓨터는 CPU로 돈다
    sc.cycles.samples, sc.cycles.use_denoising = SAMPLES, True
    sc.render.resolution_x, sc.render.resolution_y = w, h
    sc.render.image_settings.file_format = "WEBP"
    sc.render.image_settings.quality = 88
    sc.view_settings.view_transform, sc.view_settings.exposure = "Standard", 0.4
    sc.world = bpy.data.worlds.new("w")
    sc.world.use_nodes = True
    bg = next(n for n in sc.world.node_tree.nodes if n.type == "BACKGROUND")
    bg.inputs[0].default_value, bg.inputs[1].default_value = srgb(floor), 0.45
    bpy.ops.mesh.primitive_plane_add(size=6000)
    bpy.context.object.data.materials.append(material("floor", srgb(floor), 0.9))


def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.unit_settings.system, sc.unit_settings.scale_length, sc.unit_settings.length_unit = "METRIC", 0.001, "MILLIMETERS"


def show(mold, at, piece_at, turn=0):
    m = mold_mesh(mold)
    m.data.materials.append(material("pla-" + mold["id"], srgb(mold["color"]), 0.42, "layers"))
    bevel(m, 0.5)
    m.location, m.rotation_euler.z = (*at, 0), turn
    p = piece_mesh(mold)
    p.data.materials.append(material("myc-" + mold["id"], srgb("#F7F1E4"), 0.95, "mycelium"))
    bevel(p, 2.0)
    # 꺼낸 완성품은 뒤집어 놓는다(좁은 바닥면이 위로).
    top = sections(mold)[1][-1][0]
    p.rotation_euler = (math.pi, 0, turn)
    p.location = (*piece_at, top)
    return m, p


def main():
    STL.mkdir(parents=True, exist_ok=True)
    IMG.mkdir(parents=True, exist_ok=True)
    for mold in SPEC["molds"]:
        reset()
        ob = mold_mesh(mold)
        bpy.context.view_layer.update()
        bpy.ops.object.select_all(action="DESELECT")
        ob.select_set(True)
        bpy.context.view_layer.objects.active = ob
        # STL에는 단위가 없다. 1 = 1mm로 그대로 쓴다.
        bpy.ops.wm.stl_export(filepath=str(STL / f"{mold['id']}.stl"), export_selected_objects=True,
                              use_scene_unit=False, global_scale=1.0, forward_axis="Y", up_axis="Z")
        print("STL", mold["id"], tuple(round(x, 2) for x in ob.dimensions))
        if "--no-render" in ARGS:
            continue
        bpy.data.objects.remove(ob)
        w = mold["size_mm"][0]
        gap = w / 2 + 14
        studio(960, 640, FLOOR)
        objs = show(mold, (-gap, 0), (gap, 0), math.radians(12))
        target = (0, 0, mold["size_mm"][2] * 0.35)
        area("key", (-220, -260, 420), 260, 1.05e6, target)
        area("fill", (360, -120, 260), 320, 2.6e5, target)
        fit(camera((60, -330, 270), target, 60), objs, target, 0.07)
        bpy.context.scene.render.filepath = str(IMG / f"{mold['id']}.webp")
        bpy.ops.render.render(write_still=True)
    if "--no-render" in ARGS:
        return
    reset()
    studio(1200, 900, FLOOR)
    by = {m["id"]: m for m in SPEC["molds"]}
    objs = []
    for mid, at, pat, turn in (("basic-rect", (-82, 78), (-82, -44), 0), ("circle", (52, 82), (160, 82), 0),
                               ("hexagon", (42, -34), (142, -34), 0), ("square", (-108, -156), (-8, -156), 0),
                               ("arch", (100, -156), (210, -156), 0)):
        objs += show(by[mid], at, pat, turn)
    target = (45, -46, 12)
    area("key", (-420, -420, 760), 480, 3.6e6, target)
    area("fill", (620, -200, 520), 560, 9e5, target)
    fit(camera((90, -620, 720), target, 60), objs, target, 0.05)
    bpy.context.scene.render.filepath = str(IMG / "library.webp")
    bpy.ops.render.render(write_still=True)


main()
