# -*- coding: utf-8 -*-
"""用 Blender 给“灵眸启明”智能眼镜做一版可上台的产品效果渲染。

运行（示例）：
  blender.exe -b --factory-startup -P tools/build_product_blender.py -- ^
      --width 800 --height 520 --samples 24 --out results/figures/product_render_3d_test.png

最终稿：
  blender.exe -b --factory-startup -P tools/build_product_blender.py -- ^
      --width 2000 --height 1300 --samples 192 --out results/figures/product_render_3d.png

输出为透明背景 PNG。所有部件按申报书里的结构摆放：
摄像头在鼻梁上方、电池在镜腿后段、骨传导耳机在耳前位置。
"""
from __future__ import annotations

import argparse
import json
import math
import sys
from pathlib import Path

import bmesh
import bpy
from mathutils import Vector
from bpy_extras.object_utils import world_to_camera_view

ROOT = Path(__file__).resolve().parents[1]
BLENDER_DIR = Path(__file__).resolve().parents[2] / "_tools" / "blender" / "blender-4.5.18-windows-x64"
HDRI = BLENDER_DIR / "4.5/datafiles/studiolights/world/studio.exr"


def parse_args():
    argv = sys.argv
    argv = argv[argv.index("--") + 1:] if "--" in argv else []
    ap = argparse.ArgumentParser()
    ap.add_argument("--width", type=int, default=2000)
    ap.add_argument("--height", type=int, default=1300)
    ap.add_argument("--samples", type=int, default=96)
    ap.add_argument("--out", default="results/figures/product_render_3d.png")
    ap.add_argument("--device", default="OPTIX", choices=["OPTIX", "CUDA", "CPU"])
    ap.add_argument("--proj", default="results/figures/product_render_points.json")
    ap.add_argument("--hide", default="", help="调试用：逗号分隔，隐藏名称包含这些词的对象")
    ap.add_argument("--shadow", action="store_true", help="添加阴影捕捉地面")
    return ap.parse_args(argv)


def mat_principled(name, base, metallic=0.0, roughness=0.4, transmission=0.0,
                   ior=1.45, coat=0.0, coat_rough=0.05, emission=None, emission_strength=0.0,
                   specular=0.5):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = (*base, 1.0)
    bsdf.inputs["Metallic"].default_value = metallic
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["IOR"].default_value = ior
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = specular
    if "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value = coat
        bsdf.inputs["Coat Roughness"].default_value = coat_rough
    if "Transmission Weight" in bsdf.inputs:
        bsdf.inputs["Transmission Weight"].default_value = transmission
    elif "Transmission" in bsdf.inputs:
        bsdf.inputs["Transmission"].default_value = transmission
    if emission is not None:
        bsdf.inputs["Emission Color"].default_value = (*emission, 1.0)
        bsdf.inputs["Emission Strength"].default_value = emission_strength
    return mat


def rounded_loop(w, h, r, n=8):
    pts = []
    corners = [(w / 2 - r, h / 2 - r, 0, 90),
               (-w / 2 + r, h / 2 - r, 90, 180),
               (-w / 2 + r, -h / 2 + r, 180, 270),
               (w / 2 - r, -h / 2 + r, 270, 360)]
    for cx, cz, a0, a1 in corners:
        for i in range(n + 1):
            a = math.radians(a0 + (a1 - a0) * i / n)
            pts.append((cx + r * math.cos(a), cz + r * math.sin(a)))
    return pts


def mesh_object(name, verts, faces, mat, smooth=True):
    me = bpy.data.meshes.new(name)
    me.from_pydata(verts, [], faces)
    me.update()
    ob = bpy.data.objects.new(name, me)
    bpy.context.collection.objects.link(ob)
    if mat is not None:
        ob.data.materials.append(mat)
    if smooth:
        for p in me.polygons:
            p.use_smooth = True
    return ob


def ring_mesh(name, mat, outer_w, outer_h, outer_r, inner_w, inner_h, inner_r,
              depth, cx=0.0, cz=0.0, bevel=0.0008):
    o = rounded_loop(outer_w, outer_h, outer_r)
    i = rounded_loop(inner_w, inner_h, inner_r)
    n = len(o)
    yf, yb = -depth / 2, depth / 2
    verts = []
    # outer front, outer back, inner front, inner back
    for x, z in o:
        verts.append((cx + x, yf, cz + z))
    for x, z in o:
        verts.append((cx + x, yb, cz + z))
    for x, z in i:
        verts.append((cx + x, yf, cz + z))
    for x, z in i:
        verts.append((cx + x, yb, cz + z))
    of, ob, inf, inb = 0, n, 2 * n, 3 * n
    faces = []
    for k in range(n):
        j = (k + 1) % n
        faces.append((of + k, of + j, inf + j, inf + k))       # front
        faces.append((ob + k, ob + j, inb + j, inb + k))       # back
        faces.append((of + k, of + j, ob + j, ob + k))         # outer wall
        faces.append((inf + k, inf + j, inb + j, inb + k))     # inner wall
    ob = mesh_object(name, verts, faces, mat)
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(ob.data)
    bm.free()
    mod = ob.modifiers.new("Bevel", "BEVEL")
    mod.width = bevel
    mod.segments = 3
    mod.limit_method = "ANGLE"
    mod.angle_limit = math.radians(35)
    return ob


def plate_mesh(name, mat, w, h, r, depth, cx=0.0, cz=0.0, bevel=0.0004):
    pts = rounded_loop(w, h, r)
    n = len(pts)
    yf, yb = -depth / 2, depth / 2
    verts = [(cx + x, yf, cz + z) for x, z in pts] + [(cx + x, yb, cz + z) for x, z in pts]
    faces = []
    faces.append(tuple(range(0, n)))
    faces.append(tuple(range(n, 2 * n))[::-1])
    for k in range(n):
        j = (k + 1) % n
        faces.append((k, j, n + j, n + k))
    ob = mesh_object(name, verts, faces, mat)
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(ob.data)
    bm.free()
    mod = ob.modifiers.new("Bevel", "BEVEL")
    mod.width = bevel
    mod.segments = 2
    mod.limit_method = "ANGLE"
    mod.angle_limit = math.radians(40)
    return ob


def rounded_box(name, mat, dims, loc, bevel=0.0015, rot=(0, 0, 0), segments=4):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc, rotation=rot)
    ob = bpy.context.object
    ob.name = name
    ob.scale = dims
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    if mat is not None:
        ob.data.materials.append(mat)
    mod = ob.modifiers.new("Bevel", "BEVEL")
    mod.width = bevel
    mod.segments = segments
    mod.limit_method = "ANGLE"
    mod.angle_limit = math.radians(40)
    for p in ob.data.polygons:
        p.use_smooth = True
    return ob


def add_cylinder(name, mat, radius, depth, loc, rot=(0, 0, 0), vertices=64, bevel=0.0005):
    bpy.ops.mesh.primitive_cylinder_add(radius=radius, depth=depth, location=loc,
                                        rotation=rot, vertices=vertices)
    ob = bpy.context.object
    ob.name = name
    ob.data.materials.append(mat)
    if bevel:
        mod = ob.modifiers.new("Bevel", "BEVEL")
        mod.width = bevel
        mod.segments = 3
    for p in ob.data.polygons:
        p.use_smooth = True
    return ob


def add_torus(name, mat, major, minor, loc, rot=(0, 0, 0), major_segments=64, minor_segments=16):
    bpy.ops.mesh.primitive_torus_add(major_radius=major, minor_radius=minor, location=loc,
                                     rotation=rot, major_segments=major_segments,
                                     minor_segments=minor_segments)
    ob = bpy.context.object
    ob.name = name
    ob.data.materials.append(mat)
    for p in ob.data.polygons:
        p.use_smooth = True
    return ob


def curve_temple(name, mat, pts, radius, taper):
    cu = bpy.data.curves.new(name, "CURVE")
    cu.dimensions = "3D"
    cu.resolution_u = 24
    cu.bevel_depth = radius
    cu.bevel_resolution = 4
    cu.use_fill_caps = True
    sp = cu.splines.new("BEZIER")
    sp.bezier_points.add(len(pts) - 1)
    for i, (bp, p) in enumerate(zip(sp.bezier_points, pts)):
        bp.co = p
        bp.handle_left_type = "AUTO"
        bp.handle_right_type = "AUTO"
        bp.radius = taper[i] if i < len(taper) else 1.0
    ob = bpy.data.objects.new(name, cu)
    bpy.context.collection.objects.link(ob)
    ob.data.materials.append(mat)
    return ob


def superellipse_loop(w, h, p=2.8, n=160, cx=0.0, cz=0.0):
    pts = []
    for i in range(n):
        t = 2 * math.pi * i / n
        c, s = math.cos(t), math.sin(t)
        x = cx + (w / 2) * math.copysign(abs(c) ** (2.0 / p), c)
        z = cz + (h / 2) * math.copysign(abs(s) ** (2.0 / p), s)
        pts.append((x, z))
    return pts


def prism_y(name, mat, pts_xz, y0, y1):
    n = len(pts_xz)
    verts = [(x, y0, z) for x, z in pts_xz] + [(x, y1, z) for x, z in pts_xz]
    faces = []
    faces.append(tuple(range(0, n)))
    faces.append(tuple(range(n, 2 * n))[::-1])
    for i in range(n):
        j = (i + 1) % n
        faces.append((i, j, n + j, n + i))
    ob = mesh_object(name, verts, faces, mat)
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(ob.data)
    bm.free()
    return ob


def apply_modifier(ob, mod):
    bpy.context.view_layer.objects.active = ob
    ob.select_set(True)
    bpy.ops.object.modifier_apply(modifier=mod.name)


def boolean_apply(target, cutter, operation="INTERSECT"):
    mod = target.modifiers.new("Bool", "BOOLEAN")
    mod.operation = operation
    mod.solver = "EXACT"
    mod.object = cutter
    apply_modifier(target, mod)
    bpy.data.objects.remove(cutter, do_unlink=True)


def curved_sheet(name, mat, R, theta_half, z0, z1, thickness, nt=160, nz=40):
    verts = []
    faces = []
    for i in range(nt + 1):
        th = -theta_half + 2 * theta_half * i / nt
        x, y = R * math.sin(th), R * (1 - math.cos(th))
        for j in range(nz + 1):
            z = z0 + (z1 - z0) * j / nz
            verts.append((x, y, z))
    stride = nz + 1
    for i in range(nt):
        for j in range(nz):
            a = i * stride + j
            b = (i + 1) * stride + j
            faces.append((a, b, b + 1, a + 1))
    ob = mesh_object(name, verts, faces, mat)
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(ob.data)
    bm.free()
    mod = ob.modifiers.new("Solidify", "SOLIDIFY")
    mod.thickness = thickness
    mod.offset = -1.0
    apply_modifier(ob, mod)
    return ob


def curved_band(name, mat, R, theta_max, ztop_fn, zbot_fn, yfront=-0.0020,
                yback=0.0060, nt=140):
    verts = []
    faces = []
    for i in range(nt + 1):
        th = -theta_max + 2 * theta_max * i / nt
        s = math.sin(th) / math.sin(theta_max)
        x, ym = R * math.sin(th), R * (1 - math.cos(th))
        zt, zb = ztop_fn(s), zbot_fn(s)
        verts += [
            (x, ym + yfront, zt),  # 0 front top
            (x, ym + yfront, zb),  # 1 front bottom
            (x, ym + yback, zt),   # 2 back top
            (x, ym + yback, zb),   # 3 back bottom
        ]
    for i in range(nt):
        a = i * 4
        b = (i + 1) * 4
        faces += [
            (a + 0, b + 0, b + 1, a + 1),  # front
            (a + 2, b + 2, b + 3, a + 3),  # back
            (a + 0, b + 0, b + 2, a + 2),  # top
            (a + 1, b + 1, b + 3, a + 3),  # bottom
        ]
    faces.append((0, 1, 3, 2))
    faces.append(((nt) * 4 + 0, (nt) * 4 + 1, (nt) * 4 + 3, (nt) * 4 + 2))
    ob = mesh_object(name, verts, faces, mat)
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(ob.data)
    bm.free()
    mod = ob.modifiers.new("Bevel", "BEVEL")
    mod.width = 0.0011
    mod.segments = 3
    mod.limit_method = "ANGLE"
    mod.angle_limit = math.radians(35)
    apply_modifier(ob, mod)
    return ob


def look_at(obj, target):
    direction = Vector(target) - obj.location
    obj.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()


def setup_materials():
    M = {}
    M["frame"] = mat_principled("Frame gunmetal", (0.018, 0.022, 0.028), metallic=0.95, roughness=0.32,
                                coat=0.0, coat_rough=0.15, specular=0.35)
    M["frame_hi"] = mat_principled("Frame edge", (0.09, 0.12, 0.15), metallic=0.55, roughness=0.22)
    M["metal"] = mat_principled("Metal", (0.55, 0.59, 0.63), metallic=1.0, roughness=0.22)
    M["teal"] = mat_principled("Teal accent", (0.0, 0.38, 0.38), metallic=0.65, roughness=0.25,
                               coat=0.4, coat_rough=0.08)
    M["teal_emit"] = mat_principled("Teal LED", (0.0, 0.45, 0.45), metallic=0.0, roughness=0.2,
                                    emission=(0.0, 0.7, 0.65), emission_strength=3.0)
    M["glass"] = mat_principled("Lens glass", (0.060, 0.140, 0.180), metallic=0.72, roughness=0.06,
                                transmission=0.0, ior=1.50, coat=0.35, coat_rough=0.03)
    # 镜片：上深下浅的渐变太阳镜镜片
    nt = M["glass"].node_tree
    bsdf = nt.nodes.get("Principled BSDF")
    tc = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    mr = nt.nodes.new("ShaderNodeMapRange")
    cr = nt.nodes.new("ShaderNodeValToRGB")
    mr.inputs["From Min"].default_value = -0.018
    mr.inputs["From Max"].default_value = 0.018
    nt.links.new(tc.outputs["Object"], sep.inputs["Vector"])
    nt.links.new(sep.outputs["Z"], mr.inputs["Value"])
    nt.links.new(mr.outputs["Result"], cr.inputs["Fac"])
    cr.color_ramp.elements[0].position = 0.0
    cr.color_ramp.elements[0].color = (0.050, 0.110, 0.145, 1.0)
    cr.color_ramp.elements[1].position = 1.0
    cr.color_ramp.elements[1].color = (0.015, 0.045, 0.060, 1.0)
    nt.links.new(cr.outputs["Color"], bsdf.inputs["Base Color"])
    M["cam_lens"] = mat_principled("Camera lens", (0.007, 0.012, 0.028), metallic=0.95, roughness=0.06,
                                   coat=0.6, coat_rough=0.02)
    M["black"] = mat_principled("Black rubber", (0.006, 0.008, 0.010), metallic=0.0, roughness=0.60,
                                specular=0.10)
    M["darkmetal"] = mat_principled("Dark metal", (0.014, 0.018, 0.024), metallic=0.85, roughness=0.38,
                                    specular=0.35)
    M["silicone"] = mat_principled("Silicone", (0.52, 0.58, 0.60), metallic=0.0, roughness=0.25,
                                   transmission=0.25, ior=1.42)
    return M


def build_scene(M, args):
    # 删掉默认物体
    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.object.delete(use_global=False)

    # 环绕式防风镜：一块弧形大镜片 + 上眉框 + 鼻托 + 镜腿
    R = 0.130                       # 镜片环绕半径
    W, H, zc = 0.134, 0.040, 0.000  # 镜片宽、高、中心 z
    theta_max = math.asin((W / 2) / R)

    # 1) 一片弧形大镜片：先做圆柱弧面，再用超椭圆切出防风镜轮廓
    lens = curved_sheet("LensShield", M["glass"], R, 0.82, -0.034, 0.040, 0.0020,
                        nt=180, nz=44)
    shield = prism_y("ShieldCut", M["glass"],
                     superellipse_loop(W, H, p=4.4, n=192, cz=zc), -0.10, 0.10)
    boolean_apply(lens, shield, "INTERSECT")
    # 鼻中缺口（U 形）
    notch = prism_y("NoseCut", M["glass"],
                    superellipse_loop(0.018, 0.030, p=2.0, n=96, cz=-0.023), -0.10, 0.10)
    boolean_apply(lens, notch, "DIFFERENCE")
    for p in lens.data.polygons:
        p.use_smooth = True
    bev = lens.modifiers.new("Bevel", "BEVEL")
    bev.width = 0.0005
    bev.segments = 2
    bev.limit_method = "ANGLE"
    bev.angle_limit = math.radians(35)
    apply_modifier(lens, bev)

    # 2) 上眉框：沿弧线的粗框，中间高、两端收窄
    curved_band("Brow", M["frame"], R, theta_max,
                lambda s: 0.031 - 0.005 * abs(s) ** 3,
                lambda s: 0.0185 + 0.001 * abs(s) ** 2,
                yfront=-0.0016, yback=0.0046, nt=160)

    # 4) 镜腿与铰链（左侧镜腿在最终渲染里会隐藏）
    hinge_x = R * math.sin(theta_max)
    hinge_y = R * (1 - math.cos(theta_max))
    hinge_z = 0.022
    for side in (-1, 1):
        pts = [
            (side * (hinge_x - 0.001), hinge_y + 0.001, hinge_z),
            (side * (hinge_x + 0.004), 0.060, 0.0220),
            (side * (hinge_x + 0.003), 0.105, 0.0165),
            (side * (hinge_x - 0.002), 0.140, 0.0060),
            (side * (hinge_x - 0.008), 0.148, -0.0100),
            (side * (hinge_x - 0.011), 0.143, -0.0180),
        ]
        curve_temple("Temple" + ("R" if side > 0 else "L"), M["frame"], pts,
                     radius=0.0037, taper=[0.95, 1.0, 0.97, 0.92, 0.86, 0.80])
        add_cylinder("Hinge" + ("R" if side > 0 else "L"), M["metal"], 0.0024, 0.0060,
                     (side * (hinge_x - 0.002), hinge_y + 0.001, hinge_z),
                     rot=(0, 0, 0), vertices=32, bevel=0.0004)

    # 5) 右镜腿：电池段与骨传导耳机
    bx, by, bz = 0.0690, 0.090, 0.0186
    rounded_box("BatteryR", M["frame"], (0.0048, 0.028, 0.0085), (bx, by, bz),
                bevel=0.0020, rot=(0, 0, math.radians(-2)))
    rounded_box("BatteryStripe", M["teal"], (0.0012, 0.020, 0.0014),
                (bx + 0.0030, by, bz + 0.0026), bevel=0.0004,
                rot=(0, 0, math.radians(-2)))
    bpy.ops.mesh.primitive_uv_sphere_add(segments=16, ring_count=8, radius=0.0007,
                                         location=(bx + 0.0022, by - 0.010, bz + 0.0052))
    led = bpy.context.object
    led.data.materials.append(M["teal_emit"])
    rounded_box("BoneConduction", M["darkmetal"], (0.0070, 0.016, 0.0110),
                (0.0635, 0.1355, 0.0040), bevel=0.0032, rot=(0, 0, math.radians(-4)))
    add_torus("BoneRing", M["teal"], 0.0040, 0.00065, (0.0674, 0.1355, 0.0040),
              rot=(0, math.radians(90), 0), major_segments=48, minor_segments=12)

    # 6) 摄像头：圆形，嵌在眉框正中
    add_cylinder("CameraHousing", M["darkmetal"], 0.0062, 0.0055, (0, -0.0050, 0.0255),
                 rot=(math.radians(90), 0, 0), vertices=64, bevel=0.0008)
    add_cylinder("CameraBezel", M["metal"], 0.0042, 0.0012, (0, -0.0078, 0.0255),
                 rot=(math.radians(90), 0, 0), vertices=48, bevel=0.0004)
    add_cylinder("CameraLens", M["cam_lens"], 0.0028, 0.0009, (0, -0.0086, 0.0255),
                 rot=(math.radians(90), 0, 0), vertices=48, bevel=0.0002)
    add_torus("CameraTealRing", M["teal"], 0.0034, 0.00030, (0, -0.0091, 0.0255),
              rot=(math.radians(90), 0, 0), major_segments=48, minor_segments=10)
    bpy.ops.mesh.primitive_uv_sphere_add(segments=16, ring_count=8, radius=0.00055,
                                         location=(0.0042, -0.0080, 0.0292))
    cam_led = bpy.context.object
    cam_led.data.materials.append(M["teal_emit"])

    # 7) 右镜腿靠近铰链的一小段青绿装饰
    rounded_box("AccentR", M["teal"], (0.0012, 0.020, 0.0016),
                (hinge_x + 0.0040, 0.036, hinge_z + 0.0010), bevel=0.0004,
                rot=(0, 0, math.radians(-1)))

    if args.shadow:
        bpy.ops.mesh.primitive_plane_add(size=1.2, location=(0, 0.04, -0.034))
        plane = bpy.context.object
        plane.name = "ShadowPlane"
        plane.is_shadow_catcher = True
        plane.data.materials.append(M["black"])

    return {
        "camera": (0, -0.0091, 0.0255),
        "frame_left": (-0.040, 0.0045, 0.0225),
        "battery": (bx + 0.0018, by, bz),
        "bone": (0.0678, 0.1355, 0.0040),
    }


def setup_lighting(scene):
    # HDRI 环境：只用来打光和反射；film transparent 让背景透明
    scene.world = bpy.data.worlds.new("Studio World")
    scene.world.use_nodes = True
    wn = scene.world.node_tree
    bg = wn.nodes["Background"]
    env = wn.nodes.new("ShaderNodeTexEnvironment")
    if HDRI.exists():
        env.image = bpy.data.images.load(str(HDRI))
        wn.links.new(env.outputs["Color"], bg.inputs["Color"])
        bg.inputs["Strength"].default_value = 0.10
    else:
        bg.inputs["Color"].default_value = (0.06, 0.08, 0.1, 1.0)
        bg.inputs["Strength"].default_value = 0.8

    def area(name, loc, target, size_x, size_y, power, color=(1, 1, 1)):
        light = bpy.data.lights.new(name, "AREA")
        light.energy = power
        light.shape = "RECTANGLE"
        light.size = size_x
        light.size_y = size_y
        light.color = color
        ob = bpy.data.objects.new(name, light)
        bpy.context.collection.objects.link(ob)
        ob.location = loc
        look_at(ob, target)
        return ob

    # 主光（左前上方大柔光箱）
    area("Key", (-0.38, -0.38, 0.55), (0, 0.02, 0.0), 0.50, 0.40, 75, (1.0, 0.975, 0.95))
    # 补光（右前）
    area("Fill", (0.40, -0.30, 0.25), (0, 0.02, 0.0), 0.45, 0.35, 24, (0.92, 0.97, 1.0))
    # 轮廓光（后上方）
    area("Rim", (0.10, 0.40, 0.35), (0, 0.04, 0.0), 0.35, 0.40, 50, (0.85, 0.95, 1.0))
    # 顶部条形光（在镜腿和镜框上留一条高光）
    area("TopStrip", (0.0, 0.02, 0.50), (0, 0.02, 0.0), 0.60, 0.10, 35, (1.0, 1.0, 1.0))
    # 镜片反射：左后方一条竖向柔光，给镜片留一点真实反光
    area("LensStrip", (0.32, 0.47, 0.20), (0, 0.02, 0.01), 0.10, 0.45, 32, (0.95, 0.99, 1.0))


def setup_camera(scene):
    cam_data = bpy.data.cameras.new("Camera")
    cam_data.lens = 75
    cam_data.sensor_width = 36
    cam_data.clip_start = 0.01
    cam_data.clip_end = 10
    cam = bpy.data.objects.new("Camera", cam_data)
    bpy.context.collection.objects.link(cam)
    cam.location = (0.225, -0.405, 0.075)
    look_at(cam, (0.004, 0.025, 0.005))
    scene.camera = cam
    return cam


def setup_render(scene, args):
    scene.render.engine = "CYCLES"
    scene.cycles.device = args.device if args.device == "CPU" else "GPU"
    if args.device != "CPU":
        prefs = bpy.context.preferences.addons["cycles"].preferences
        prefs.compute_device_type = args.device
        prefs.get_devices()
        for d in prefs.devices:
            d.use = d.type == args.device
    scene.cycles.samples = args.samples
    scene.cycles.use_denoising = True
    scene.cycles.use_adaptive_sampling = True
    scene.cycles.adaptive_threshold = 0.02
    scene.cycles.max_bounces = 10
    scene.cycles.transmission_bounces = 10
    scene.cycles.transparent_max_bounces = 10
    scene.cycles.glossy_bounces = 6
    scene.cycles.diffuse_bounces = 4
    scene.render.resolution_x = args.width
    scene.render.resolution_y = args.height
    scene.render.resolution_percentage = 100
    scene.render.film_transparent = True
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGBA"
    scene.render.image_settings.color_depth = "8"
    scene.render.filepath = str(ROOT / args.out)
    if args.hide:
        for o in bpy.data.objects:
            if any(term.lower() in o.name.lower() for term in args.hide.split(",") if term):
                o.hide_render = True
    # 颜色管理
    try:
        scene.view_settings.view_transform = "AgX"
        scene.view_settings.look = "AgX - Medium High Contrast"
    except Exception:
        pass


def main():
    args = parse_args()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    M = setup_materials()
    info = build_scene(M, args)
    print("OBJLOCS:", [(o.name, tuple(round(v, 4) for v in o.matrix_world.translation))
                       for o in bpy.data.objects if o.type == "MESH"])
    setup_lighting(scene)
    cam = setup_camera(scene)
    setup_render(scene, args)

    # 关键部件的世界坐标，用于 PPT 引出线定位
    points = {
        "camera": info["camera"],
        "frame_left": info["frame_left"],
        "battery": info["battery"],
        "bone": info["bone"],
    }
    bpy.context.view_layer.update()
    # 保存一个可继续编辑的 .blend（便于之后改外观/角度）
    bpy.ops.wm.save_as_mainfile(filepath=str(ROOT / "results/figures/product_render_scene.blend"))
    projected = {}
    for name, p in points.items():
        co = world_to_camera_view(scene, cam, Vector(p))
        projected[name] = {"x": float(co.x), "y_top": float(1.0 - co.y)}
    (ROOT / args.proj).parent.mkdir(parents=True, exist_ok=True)
    with open(ROOT / args.proj, "w", encoding="utf-8") as f:
        json.dump(projected, f, ensure_ascii=False, indent=2)
    print("PROJECTED:", json.dumps(projected, ensure_ascii=False))
    bpy.ops.render.render(write_still=True)
    print("RENDERED:", ROOT / args.out)


if __name__ == "__main__":
    main()
