import math
import bpy
import bmesh
from mathutils import Vector

scene = bpy.context.scene

# ---------------------------------------------------------
# 1. Fix Sky Exposure for Crisp Rich Architectural Colors
# ---------------------------------------------------------
if scene.world and scene.world.use_nodes:
    bg = next((n for n in scene.world.node_tree.nodes if n.type == "BACKGROUND"), None)
    sky = next((n for n in scene.world.node_tree.nodes if n.type == "TEX_SKY"), None)
    if bg:
        bg.inputs["Strength"].default_value = 0.13
    if sky:
        if hasattr(sky, "sun_elevation"):
            sky.sun_elevation = math.radians(28.0)  # Crisp golden afternoon shadows
        if hasattr(sky, "sun_rotation"):
            sky.sun_rotation = math.radians(125.0)

try:
    scene.view_settings.exposure = 0.0
except Exception:
    pass

# ---------------------------------------------------------
# 2. Retrieve Materials & Collections
# ---------------------------------------------------------
mat_red_brick = bpy.data.materials["MAT_明向红砖墙_RedBrick"]
mat_warm_stone = bpy.data.materials["MAT_灰白石材_WarmStone"]
mat_terracotta_roof = bpy.data.materials["MAT_红褐坡屋顶_TerracottaRoof"]
mat_glass = bpy.data.materials["MAT_建筑玻璃幕墙_Glass"]

# Create Silver Metal Roof material for Southwest Gymnasium & Natatorium + Maquette Wood/Stone Base
def make_mat(name, color, roughness=0.5, metallic=0.0):
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    m.use_nodes = True
    m.diffuse_color = (*color, 1.0)
    bsdf = next((n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None)
    if bsdf:
        bsdf.inputs["Base Color"].default_value = (*color, 1.0)
        bsdf.inputs["Roughness"].default_value = roughness
        bsdf.inputs["Metallic"].default_value = metallic
    return m

mat_silver_dome = make_mat("MAT_体育馆银灰金属顶_SilverDome", (0.72, 0.75, 0.78), roughness=0.32, metallic=0.65)
mat_maquette_base = make_mat("MAT_沙盘底座深灰_MaquetteBase", (0.16, 0.17, 0.18), roughness=0.85, metallic=0.0)

cols = {c.name: c for c in scene.collection.children}
col_terrain = cols["01_地形与路网_Terrain_Roads"]
col_water_sports = cols["02_水系与运动场_Water_Sports"]
col_landmarks = cols["03_核心地标_Landmarks"]
col_academic = cols["04_教学科研组团_Academic"]
col_dorms = cols["05_生活宿舍组团_Dorms"]
col_cam = cols["07_灯光与相机_Lighting_Cameras"]

# ---------------------------------------------------------
# 3. Architectural Maquette Plinth Base & Clip Distant Outer Road Tails
# ---------------------------------------------------------
old_plinth = bpy.data.objects.get("校园沙盘底座_MaquettePlinth")
if old_plinth:
    bpy.data.objects.remove(old_plinth, do_unlink=True)
mesh_p = bpy.data.meshes.new("MaquettePlinth_Mesh")
bm_p = bmesh.new()
bmesh.ops.create_cube(bm_p, size=1.0)
for v in bm_p.verts:
    v.co.x *= 1240.0
    v.co.y *= 1330.0
    v.co.z *= 14.0
bm_p.to_mesh(mesh_p)
bm_p.free()
plinth = bpy.data.objects.new("校园沙盘底座_MaquettePlinth", mesh_p)
plinth.location = (0.0, 0.0, -7.1)
plinth.data.materials.append(mat_maquette_base)
col_terrain.objects.link(plinth)

# Trim outer city roads extending far outside the campus plinth [-615..615, -660..660]
for obj in list(col_terrain.objects):
    if obj.type == "CURVE":
        for spline in obj.data.splines:
            pts = spline.bezier_points if spline.type == "BEZIER" else spline.points
            for pt in pts:
                pt.co.x = max(-610.0, min(610.0, pt.co.x))
                pt.co.y = max(-655.0, min(655.0, pt.co.y))

for obj in list(col_water_sports.objects):
    if obj.type == "MESH" and obj.name.startswith("element"):
        for v in obj.data.vertices:
            v.co.x = max(-610.0, min(610.0, v.co.x))
            v.co.y = max(-655.0, min(655.0, v.co.y))
        obj.data.update()

# ---------------------------------------------------------
# 4. Shared-Mesh (Instanced / Alt+D) Mingxiang Pitched-Roof Building Archetypes
#    Modifying 1 archetype mesh automatically updates all linked buildings (V2 -> V3 ready!)
# ---------------------------------------------------------
def get_or_build_pitched_archetype(arch_name, width_x, depth_y, wall_h, roof_h=4.2, overhang=1.2):
    old_m = bpy.data.meshes.get(arch_name)
    if old_m:
        bpy.data.meshes.remove(old_m)
    mesh = bpy.data.meshes.new(arch_name)
    hx = width_x * 0.5
    hy = depth_y * 0.5
    rx = hx + overhang
    ry = hy + overhang
    ridge_half = max(2.0, hx - hy) if hx >= hy else max(2.0, hy - hx)

    # Verts 0..7: Main Red-Brick Wall Box (z=0 to wall_h)
    verts = [
        (-hx, -hy, 0.0), (hx, -hy, 0.0), (hx, hy, 0.0), (-hx, hy, 0.0),
        (-hx, -hy, wall_h), (hx, -hy, wall_h), (hx, hy, wall_h), (-hx, hy, wall_h),
    ]
    # Verts 8..11: Stone Cornice Eave Base; 12..13 (or 12..15): Terracotta Hipped Roof Ridge
    verts.extend([
        (-rx, -ry, wall_h), (rx, -ry, wall_h), (rx, ry, wall_h), (-rx, ry, wall_h),
    ])
    if hx >= hy:
        verts.extend([(-ridge_half, 0.0, wall_h + roof_h), (ridge_half, 0.0, wall_h + roof_h)])
        roof_faces = [(8, 9, 13, 12), (10, 11, 12, 13), (9, 10, 13), (11, 8, 12)]
    else:
        verts.extend([(0.0, -ridge_half, wall_h + roof_h), (0.0, ridge_half, wall_h + roof_h)])
        roof_faces = [(8, 9, 12), (9, 10, 13, 12), (10, 11, 13), (11, 8, 12, 13)]

    wall_faces = [(0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]
    eave_bottom = [(4, 5, 9, 8), (5, 6, 10, 9), (6, 7, 11, 10), (7, 4, 8, 11)]
    all_faces = wall_faces + eave_bottom + roof_faces

    mesh.from_pydata(verts, [], all_faces)
    mesh.update()
    mesh.materials.append(mat_red_brick)        # slot 0: walls
    mesh.materials.append(mat_warm_stone)       # slot 1: eave trim
    mesh.materials.append(mat_terracotta_roof)  # slot 2: hipped roof

    for idx, poly in enumerate(mesh.polygons):
        if idx < 4:
            poly.material_index = 0
        elif idx < 8:
            poly.material_index = 1
        else:
            poly.material_index = 2
    return mesh

mesh_std_academic = get_or_build_pitched_archetype("ARCH_明向标准教学楼_68x22", 68.0, 22.0, 20.5, 4.2)
mesh_wide_academic = get_or_build_pitched_archetype("ARCH_明向宽体学院楼_86x24", 86.0, 24.0, 22.0, 4.5)
mesh_std_dorm = get_or_build_pitched_archetype("ARCH_明向标准学生公寓_74x20", 74.0, 20.0, 21.5, 3.8)
mesh_courtyard_wing = get_or_build_pitched_archetype("ARCH_明向院落翼楼_54x20", 54.0, 20.0, 19.5, 3.8)

def place_instance(name, archetype_mesh, loc_xy, rot_z_deg, target_col):
    old = bpy.data.objects.get(name)
    if old:
        bpy.data.objects.remove(old, do_unlink=True)
    obj = bpy.data.objects.new(name, archetype_mesh)  # Linked mesh instance (Alt+D equivalent!)
    obj.location = (loc_xy[0], loc_xy[1], 0.0)
    obj.rotation_euler = (0.0, 0.0, math.radians(rot_z_deg))
    target_col.objects.link(obj)
    return obj

# --- A. Central Axis Flanking & West Academic Clusters (aligned to satellite footprints) ---
place_instance("中轴南翼_西教学楼", mesh_wide_academic, (-55.0, -295.0), 0.0, col_academic)
place_instance("中轴南翼_东教学楼", mesh_wide_academic, (145.0, -295.0), 0.0, col_academic)

for i, yv in enumerate([-225.0, -168.0, -110.0, -48.0]):
    place_instance(f"中轴西侧_学院楼_{i+1:02d}", mesh_std_academic, (-52.0, yv), 0.0, col_academic)

place_instance("中轴西北_组团楼_01", mesh_std_academic, (-85.0, 18.0), 0.0, col_academic)
place_instance("中轴西北_组团楼_02", mesh_std_academic, (-72.0, 82.0), -38.0, col_academic)

# West Main Academic Column (X ≈ -225)
for i, yv in enumerate([-205.0, -150.0, -95.0, -38.0, 22.0, 80.0, 140.0]):
    place_instance(f"西区学院楼_A{i+1:02d}", mesh_std_academic, (-225.0, yv), 0.0, col_academic)

# Far-West Academic / Lab Group (X ≈ -370)
for i, yv in enumerate([-35.0, 22.0, 80.0, 138.0]):
    place_instance(f"西区实验楼_B{i+1:02d}", mesh_courtyard_wing, (-372.0, yv), 0.0, col_academic)

# North-West & North-Central Academic Group
for i, (xv, yv, rz) in enumerate([
    (-155.0, 275.0, 35.0), (-155.0, 355.0, 0.0), (-155.0, 415.0, 0.0), (-155.0, 480.0, 0.0),
    (-48.0, 315.0, 0.0), (-48.0, 375.0, 0.0), (15.0, 330.0, 0.0),
]):
    place_instance(f"北区科研楼_N{i+1:02d}", mesh_courtyard_wing, (xv, yv), rz, col_academic)

# --- B. Student Dormitory Clusters (North Belt & East Stadium South Group) ---
for i, (xv, yv) in enumerate([
    (112.0, 480.0), (112.0, 535.0),
    (242.0, 485.0), (242.0, 538.0),
    (368.0, 485.0), (368.0, 538.0),
    (462.0, 485.0), (462.0, 538.0),
    (272.0, 128.0), (272.0, 180.0),
    (418.0, 128.0), (418.0, 180.0),
    (225.0, -295.0), (345.0, -295.0),
]):
    place_instance(f"明向学生公寓_D{i+1:02d}", mesh_std_dorm, (xv, yv), 0.0, col_dorms)

# --- C. Southwest Oval Indoor Gymnasium & Natatorium (综合体育馆 + 游泳馆) ---
def build_oval_arena(name, center_xy, rx, ry, wall_h, dome_h):
    old = bpy.data.objects.get(name)
    if old:
        bpy.data.objects.remove(old, do_unlink=True)
    mesh = bpy.data.meshes.new(name + "_Mesh")
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=36, v_segments=16, radius=1.0)
    for v in list(bm.verts):
        if v.co.z < -0.02:
            bm.verts.remove(v)
        else:
            z_norm = max(0.0, v.co.z)
            v.co.x *= rx
            v.co.y *= ry
            v.co.z = wall_h * (1.0 if z_norm > 0.15 else z_norm / 0.15) + dome_h * (z_norm ** 1.3)
    bm.to_mesh(mesh)
    bm.free()
    mesh.materials.append(mat_silver_dome)
    mesh.materials.append(mat_glass)
    for p in mesh.polygons:
        p.material_index = 0 if p.normal.z > 0.35 else 1
        p.use_smooth = True
    obj = bpy.data.objects.new(name, mesh)
    obj.location = (center_xy[0], center_xy[1], 0.0)
    col_water_sports.objects.link(obj)
    return obj

build_oval_arena("明向综合体育馆_MainGym", (-415.0, -155.0), 58.0, 82.0, 9.0, 15.0)
build_oval_arena("明向游泳馆_Natatorium", (-415.0, -335.0), 52.0, 34.0, 7.5, 9.5)

# ---------------------------------------------------------
# 5. Reframe Hero Camera to Show Full Campus from Jinqiang Gate to North Dorms
# ---------------------------------------------------------
cam_obj = bpy.data.objects.get("Cam_明向中轴鸟瞰")
if cam_obj:
    cam_obj.data.lens = 28.0
    cam_pos = Vector((-210.0, -1080.0, 620.0))
    target_pos = Vector((42.0, -65.0, 10.0))
    cam_obj.location = cam_pos
    direction = target_pos - cam_pos
    cam_obj.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()

    for window in bpy.context.window_manager.windows:
        for area in window.screen.areas:
            if area.type == "VIEW_3D":
                for space in area.spaces:
                    if space.type == "VIEW_3D":
                        space.shading.type = "MATERIAL"
                        rv3d = space.region_3d
                        if rv3d:
                            rv3d.view_perspective = "PERSP"
                            rv3d.view_location = Vector((42.0, -65.0, 0.0))
                            rv3d.view_distance = 1220.0
                            rv3d.view_rotation = direction.to_track_quat("-Z", "Y")

bpy.ops.wm.save_mainfile()
print("Campus enhancement saved! Total scene objects:", len(bpy.data.objects))
for cname, c in cols.items():
    print(f"  {cname}: {len(c.objects)} objects")
