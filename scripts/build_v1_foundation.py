import os
import math
import xml.etree.ElementTree as ET
import bpy
import bmesh
from mathutils import Vector
from blosm.util.transverse_mercator import TransverseMercator

scene = bpy.context.scene
proj = TransverseMercator(lat=scene["lat"], lon=scene["lon"])

# ---------------------------------------------------------
# 1. Helper: Clean Principled BSDF Material Factory
# ---------------------------------------------------------
def get_or_create_mat(name, base_color, roughness=0.75, metallic=0.0, transmission=0.0):
    mat = bpy.data.materials.get(name)
    if mat is None:
        mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    mat.diffuse_color = (*base_color[:3], 1.0)
    nt = mat.node_tree
    bsdf = next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None)
    if bsdf is None:
        nt.nodes.clear()
        bsdf = nt.nodes.new(type="ShaderNodeBsdfPrincipled")
        out = nt.nodes.new(type="ShaderNodeOutputMaterial")
        nt.links.new(bsdf.outputs[0], out.inputs[0])
    if "Base Color" in bsdf.inputs:
        bsdf.inputs["Base Color"].default_value = (*base_color[:3], 1.0)
    if "Roughness" in bsdf.inputs:
        bsdf.inputs["Roughness"].default_value = roughness
    if "Metallic" in bsdf.inputs:
        bsdf.inputs["Metallic"].default_value = metallic
    if transmission > 0:
        for key in ("Transmission Weight", "Transmission"):
            if key in bsdf.inputs:
                bsdf.inputs[key].default_value = transmission
                break
    return mat

# Mingxiang Campus Signature Materials (Scheme 2 base palette)
mat_red_brick = get_or_create_mat("MAT_明向红砖墙_RedBrick", (0.52, 0.19, 0.14), roughness=0.82)
mat_warm_stone = get_or_create_mat("MAT_灰白石材_WarmStone", (0.78, 0.75, 0.70), roughness=0.70)
mat_plaza_stone = get_or_create_mat("MAT_广场花岗岩_PlazaGranite", (0.74, 0.68, 0.58), roughness=0.78)
mat_terracotta_roof = get_or_create_mat("MAT_红褐坡屋顶_TerracottaRoof", (0.44, 0.15, 0.11), roughness=0.65)
mat_glass = get_or_create_mat("MAT_建筑玻璃幕墙_Glass", (0.12, 0.22, 0.30), roughness=0.08, metallic=0.25)
mat_asphalt = get_or_create_mat("MAT_深灰沥青道路_Asphalt", (0.14, 0.15, 0.16), roughness=0.88)
mat_water = get_or_create_mat("MAT_明向湖水_LakeWater", (0.06, 0.20, 0.24), roughness=0.06, metallic=0.1)
mat_track_red = get_or_create_mat("MAT_塑胶跑道红_TrackRed", (0.62, 0.18, 0.14), roughness=0.75)
mat_turf_green = get_or_create_mat("MAT_足球场草坪_TurfGreen", (0.13, 0.36, 0.13), roughness=0.88)
mat_campus_green = get_or_create_mat("MAT_园林绿地_CampusGreen", (0.18, 0.32, 0.15), roughness=0.92)

# Add subtle water ripple bump to MAT_明向湖水_LakeWater
nt_w = mat_water.node_tree
bsdf_w = next(n for n in nt_w.nodes if n.type == "BSDF_PRINCIPLED")
if not any(n.type == "TEX_NOISE" for n in nt_w.nodes):
    tex_n = nt_w.nodes.new(type="ShaderNodeTexNoise")
    tex_n.inputs["Scale"].default_value = 35.0
    tex_n.inputs["Detail"].default_value = 6.0
    bump_n = nt_w.nodes.new(type="ShaderNodeBump")
    bump_n.inputs["Strength"].default_value = 0.06
    bump_n.inputs["Distance"].default_value = 0.2
    nt_w.links.new(tex_n.outputs["Fac"], bump_n.inputs["Height"])
    if "Normal" in bsdf_w.inputs:
        nt_w.links.new(bump_n.outputs["Normal"], bsdf_w.inputs["Normal"])

# Add subtle procedural window/brick grid variation on MAT_明向红砖墙_RedBrick for Scheme 2 look
nt_b = mat_red_brick.node_tree
bsdf_b = next(n for n in nt_b.nodes if n.type == "BSDF_PRINCIPLED")
if not any(n.type == "TEX_BRICK" for n in nt_b.nodes):
    coord = nt_b.nodes.new(type="ShaderNodeTexCoord")
    brick = nt_b.nodes.new(type="ShaderNodeTexBrick")
    brick.offset = 0.0  # regular architectural window/masonry grid
    brick.inputs["Color1"].default_value = (0.54, 0.20, 0.15, 1.0)  # Mingxiang red brick
    brick.inputs["Color2"].default_value = (0.16, 0.21, 0.26, 1.0)  # Dark recessed window tint
    brick.inputs["Mortar"].default_value = (0.68, 0.65, 0.60, 1.0)  # Warm stone mullions/courses
    brick.inputs["Scale"].default_value = 0.26  # ~3.8m floor scale
    brick.inputs["Mortar Size"].default_value = 0.08
    brick.inputs["Bias"].default_value = -0.35
    brick.inputs["Brick Width"].default_value = 1.15
    brick.inputs["Row Height"].default_value = 0.95
    nt_b.links.new(coord.outputs["Object"], brick.inputs["Vector"])
    nt_b.links.new(brick.outputs["Color"], bsdf_b.inputs["Base Color"])

# ---------------------------------------------------------
# 2. Helper: Collection Lookup & Linking
# ---------------------------------------------------------
cols = {c.name: c for c in scene.collection.children}
col_terrain = cols["01_地形与路网_Terrain_Roads"]
col_water_sports = cols["02_水系与运动场_Water_Sports"]
col_landmarks = cols["03_核心地标_Landmarks"]
col_academic = cols["04_教学科研组团_Academic"]
col_dorms = cols["05_生活宿舍组团_Dorms"]
col_veg = cols["06_植被与配景_Vegetation_Props"]
col_cam = cols["07_灯光与相机_Lighting_Cameras"]

def move_to_collection(obj, target_col):
    for c in list(obj.users_collection):
        c.objects.unlink(obj)
    target_col.objects.link(obj)

def create_mesh_object(name, verts, faces, collection, mat=None):
    old = bpy.data.objects.get(name)
    if old:
        bpy.data.objects.remove(old, do_unlink=True)
    mesh = bpy.data.meshes.new(name + "_Mesh")
    mesh.from_pydata(verts, [], faces)
    mesh.update()
    obj = bpy.data.objects.new(name, mesh)
    collection.objects.link(obj)
    if mat:
        obj.data.materials.append(mat)
    return obj

def create_box(name, center, size, collection, mat=None):
    old = bpy.data.objects.get(name)
    if old:
        bpy.data.objects.remove(old, do_unlink=True)
    mesh = bpy.data.meshes.new(name + "_Mesh")
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    for v in bm.verts:
        v.co.x *= size[0]
        v.co.y *= size[1]
        v.co.z *= size[2]
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    obj.location = center
    collection.objects.link(obj)
    if mat:
        obj.data.materials.append(mat)
    return obj

# ---------------------------------------------------------
# 3. 1:1 Georeferenced Satellite Ground Base (z = 0.0m)
# ---------------------------------------------------------
sw = proj.fromGeographic(37.7425, 112.7075)
se = proj.fromGeographic(37.7425, 112.7210)
ne = proj.fromGeographic(37.7540, 112.7210)
nw = proj.fromGeographic(37.7540, 112.7075)

sat_mat = bpy.data.materials.get("MAT_卫星航拍底图_Satellite")
if sat_mat is None:
    sat_mat = bpy.data.materials.new("MAT_卫星航拍底图_Satellite")
sat_mat.use_nodes = True
nt_s = sat_mat.node_tree
nt_s.nodes.clear()
bsdf_s = nt_s.nodes.new(type="ShaderNodeBsdfPrincipled")
bsdf_s.inputs["Roughness"].default_value = 0.95
if "Specular IOR Level" in bsdf_s.inputs:
    bsdf_s.inputs["Specular IOR Level"].default_value = 0.1
tex_img = nt_s.nodes.new(type="ShaderNodeTexImage")
img_path = r"D:\Project\tyut-mingxiang-3d\textures\mingxiang_satellite_2k.jpg"
img = bpy.data.images.load(img_path, check_existing=True)
tex_img.image = img
out_s = nt_s.nodes.new(type="ShaderNodeOutputMaterial")
nt_s.links.new(tex_img.outputs["Color"], bsdf_s.inputs["Base Color"])
nt_s.links.new(bsdf_s.outputs[0], out_s.inputs[0])

sat_verts = [
    (sw[0], sw[1], 0.0),
    (se[0], se[1], 0.0),
    (ne[0], ne[1], 0.0),
    (nw[0], nw[1], 0.0),
]
sat_obj = create_mesh_object("校园卫星航拍底盘_Satellite_Base", sat_verts, [(0, 1, 2, 3)], col_terrain, sat_mat)
uv_layer = sat_obj.data.uv_layers.new(name="UVMap")
uvs = [(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)]
for loop in sat_obj.data.loops:
    uv_layer.data[loop.index].uv = uvs[loop.vertex_index]

# ---------------------------------------------------------
# 4. Sort & Materialize Imported OSM Objects into 7 Layers
# ---------------------------------------------------------
osm_root = bpy.data.collections.get("mingxiang.osm")
if osm_root:
    for sub in list(osm_root.children):
        sname = sub.name
        for obj in list(sub.objects):
            if obj.type == "EMPTY":
                continue
            if "roads" in sname:
                move_to_collection(obj, col_terrain)
                obj.location.z = 0.18
                obj.data.materials.clear()
                obj.data.materials.append(mat_asphalt)
            elif "water" in sname:
                move_to_collection(obj, col_water_sports)
                obj.location.z = 0.15
                obj.data.materials.clear()
                obj.data.materials.append(mat_water)
            elif "vegetation" in sname:
                move_to_collection(obj, col_veg)
                obj.location.z = 0.08
                obj.data.materials.clear()
                obj.data.materials.append(mat_campus_green)
            elif "buildings" in sname:
                obj.data.materials.clear()
                if obj.name in ("太原理工大学图书馆", "明向会堂", "太原理工大学校史馆"):
                    move_to_collection(obj, col_landmarks)
                    obj.data.materials.append(mat_red_brick)
                    obj.data.materials.append(mat_terracotta_roof)
                else:
                    # East side rows are student dormitories vs academic buildings
                    if obj.location.x > 275:
                        move_to_collection(obj, col_dorms)
                        if obj.name.startswith("element"):
                            obj.name = f"东区学生公寓_{obj.name.split('.')[-1] if '.' in obj.name else '00'}"
                    else:
                        move_to_collection(obj, col_academic)
                        if obj.name.startswith("element"):
                            obj.name = f"教学科研楼_{obj.name.split('.')[-1] if '.' in obj.name else '00'}"
                    obj.data.materials.append(mat_red_brick)
                    obj.data.materials.append(mat_terracotta_roof)
                # Assign roof material (slot 1) to upward-facing polygons
                if obj.type == "MESH" and len(obj.data.materials) >= 2:
                    for poly in obj.data.polygons:
                        poly.material_index = 1 if poly.normal.z > 0.5 else 0

# Hide helper way_profiles collection from viewport/render
wp_col = bpy.data.collections.get("way_profiles")
if wp_col:
    wp_col.hide_viewport = True
    wp_col.hide_render = True

# ---------------------------------------------------------
# 5. Build West & East 400m Stadiums from exact OSM ways
# ---------------------------------------------------------
tree = ET.parse(r"D:\Project\tyut-mingxiang-3d\gis_cache\mingxiang.osm")
root = tree.getroot()
osm_nodes = {n.attrib["id"]: (float(n.attrib["lat"]), float(n.attrib["lon"])) for n in root.findall("node")}

def build_osm_polygon(way_id, obj_name, z_height, collection, mat):
    for w in root.findall("way"):
        if w.attrib["id"] == str(way_id):
            refs = [nd.attrib["ref"] for nd in w.findall("nd")]
            if len(refs) > 2 and refs[0] == refs[-1]:
                refs = refs[:-1]
            pts = [proj.fromGeographic(*osm_nodes[r]) for r in refs if r in osm_nodes]
            verts = [(p[0], p[1], z_height) for p in pts]
            if len(verts) >= 3:
                obj = create_mesh_object(obj_name, verts, [tuple(range(len(verts)))], collection, mat)
                return obj
    return None

build_osm_polygon("1263602802", "明向校区_西操场跑道区", 0.20, col_water_sports, mat_track_red)
build_osm_polygon("1463810984", "明向校区_西操场足球草坪", 0.26, col_water_sports, mat_turf_green)
build_osm_polygon("1263602803", "明向校区_东操场跑道区", 0.20, col_water_sports, mat_track_red)
build_osm_polygon("1463810985", "明向校区_东操场足球草坪", 0.26, col_water_sports, mat_turf_green)
# Stadium Grandstand between West & East fields (visible white roof at X≈350, Y≈330)
create_box("东操场主看台_Grandstand", (358.0, 330.0, 5.5), (18.0, 95.0, 11.0), col_water_sports, mat_warm_stone)

# ---------------------------------------------------------
# 6. Build Mingxiang Lake (North of Library) & Golden Central Axis
# ---------------------------------------------------------
# Mingxiang Lake right behind the Library semicircular northern plaza
lake_pts = [
    (-45.0, 185.0, 0.16), (95.0, 185.0, 0.16), (105.0, 225.0, 0.16),
    (80.0, 262.0, 0.16), (-25.0, 260.0, 0.16), (-55.0, 220.0, 0.16)
]
create_mesh_object("明向湖_核心湖面", lake_pts, [(0, 1, 2, 3, 4, 5)], col_water_sports, mat_water)

# Central Ceremonial Plaza (Y=-285 to Y=+38, X=42.5)
create_box("中央礼仪大广场_CentralPlaza", (42.5, -122.0, 0.12), (104.0, 320.0, 0.24), col_landmarks, mat_plaza_stone)

# Motto Stone Plaza & "求实 创新" Motto Monolith (Y=-330, X=44.0)
create_box("校训石基座广场_MottoPlaza", (44.0, -330.0, 0.22), (46.0, 62.0, 0.44), col_landmarks, mat_plaza_stone)
create_box("求实创新_校训石_MottoStone", (44.0, -330.0, 2.8), (14.5, 3.2, 4.8), col_landmarks, mat_warm_stone)

# Jinqiang River Bridge spanning southern river (Y=-458 to -370, X=45.0)
create_box("南河跨河大桥_JinqiangBridge", (45.0, -414.0, 0.8), (28.0, 92.0, 1.4), col_landmarks, mat_plaza_stone)
create_box("大桥西护栏_BridgeRailW", (31.5, -414.0, 2.0), (1.4, 92.0, 1.3), col_landmarks, mat_warm_stone)
create_box("大桥东护栏_BridgeRailE", (58.5, -414.0, 2.0), (1.4, 92.0, 1.3), col_landmarks, mat_warm_stone)

# Jinqiang Gate (进强门 — Main South Portal at X=45.0, Y=-500.0)
# Symmetrical classical-modern gate: 4 monumental stone-and-brick piers + grand lintel beam + flanking side gates
for idx, px in enumerate([27.0, 39.0, 51.0, 63.0]):
    create_box(f"进强门_主立柱_{idx+1}", (px, -500.0, 6.5), (4.2, 5.0, 13.0), col_landmarks, mat_warm_stone)
create_box("进强门_主横梁匾额", (45.0, -500.0, 13.2), (42.0, 5.6, 3.2), col_landmarks, mat_warm_stone)
create_box("进强门_红砖顶冠", (45.0, -500.0, 15.2), (44.0, 6.2, 1.0), col_landmarks, mat_terracotta_roof)
create_box("进强门_西侧翼门", (11.0, -500.0, 4.0), (18.0, 3.8, 8.0), col_landmarks, mat_red_brick)
create_box("进强门_东侧翼门", (79.0, -500.0, 4.0), (18.0, 3.8, 8.0), col_landmarks, mat_red_brick)
create_box("进强门_南迎宾广场", (45.0, -545.0, 0.12), (96.0, 82.0, 0.24), col_landmarks, mat_plaza_stone)

# Library Stepped Central Tower + Hipped Terracotta Roof Crown (X=41.0, Y=82.0, rising to 39m)
create_box("图书馆_中央主塔楼", (41.0, 82.0, 28.0), (42.0, 40.0, 16.0), col_landmarks, mat_red_brick)
create_box("图书馆_石材檐口", (41.0, 82.0, 36.4), (45.0, 43.0, 1.4), col_landmarks, mat_warm_stone)
# 4-slope pyramidal hipped terracotta roof on Library main tower
roof_verts = [
    (41.0 - 23.5, 82.0 - 22.5, 37.1),
    (41.0 + 23.5, 82.0 - 22.5, 37.1),
    (41.0 + 23.5, 82.0 + 22.5, 37.1),
    (41.0 - 23.5, 82.0 + 22.5, 37.1),
    (41.0 - 8.0,  82.0 - 6.0,  43.5),
    (41.0 + 8.0,  82.0 - 6.0,  43.5),
    (41.0 + 8.0,  82.0 + 6.0,  43.5),
    (41.0 - 8.0,  82.0 + 6.0,  43.5),
]
roof_faces = [(0,1,5,4), (1,2,6,5), (2,3,7,6), (3,0,4,7), (4,5,6,7)]
create_mesh_object("图书馆_中央四坡红顶", roof_verts, roof_faces, col_landmarks, mat_terracotta_roof)
create_box("图书馆_南门大台阶", (41.0, 42.0, 2.2), (48.0, 18.0, 4.4), col_landmarks, mat_warm_stone)

# ---------------------------------------------------------
# 7. Set up Bird's-Eye Camera looking up the Central Axis & Frame 3D Viewport
# ---------------------------------------------------------
old_cam = bpy.data.objects.get("Cam_明向中轴鸟瞰")
if old_cam:
    bpy.data.objects.remove(old_cam, do_unlink=True)
cam_data = bpy.data.cameras.new("Cam_明向中轴鸟瞰")
cam_data.lens = 32.0
cam_data.clip_start = 1.0
cam_data.clip_end = 15000.0
cam_obj = bpy.data.objects.new("Cam_明向中轴鸟瞰", cam_data)
col_cam.objects.link(cam_obj)

# Position south-southwest elevated bird's-eye looking toward Central Plaza & Library
cam_pos = Vector((-240.0, -920.0, 560.0))
target_pos = Vector((80.0, -40.0, 15.0))
cam_obj.location = cam_pos
direction = target_pos - cam_pos
cam_obj.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
scene.camera = cam_obj

# Also point the user's live 3D Viewport nicely at the campus in Material Preview shading!
for window in bpy.context.window_manager.windows:
    for area in window.screen.areas:
        if area.type == "VIEW_3D":
            for space in area.spaces:
                if space.type == "VIEW_3D":
                    space.shading.type = "MATERIAL"
                    rv3d = space.region_3d
                    if rv3d:
                        rv3d.view_perspective = "PERSP"
                        rv3d.view_location = Vector((60.0, -80.0, 0.0))
                        rv3d.view_distance = 1050.0
                        rv3d.view_rotation = direction.to_track_quat("-Z", "Y")

bpy.ops.wm.save_mainfile()
print("Foundation build complete! Counts per collection:")
for cname, c in cols.items():
    print(f"  {cname}: {len(c.objects)} objects")
