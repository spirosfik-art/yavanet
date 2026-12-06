# «Χτίζουμε σε 3D»: ελληνικό σοκάκι νησιού σε 6 στάδια (Blender Cycles), για reels.
#   blender -b -P island.py -- --stage 1..6 --out dir [--samples 64] [--res 1.0]
# 1 σχήματα (πηλός) · 2 χρώμα · 3 υλικά · 4 φως (χρυσή ώρα) · 5 λουλούδια · 6 βράδυ (φώτα)
import bpy, bmesh, sys, math, random, argparse, os
from mathutils import Vector, Matrix

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
ap = argparse.ArgumentParser()
ap.add_argument("--stage", type=int, default=6); ap.add_argument("--out", default="out")
ap.add_argument("--samples", type=int, default=0); ap.add_argument("--res", type=float, default=1.0)
ap.add_argument("--variant", default="santorini")
A = ap.parse_args(argv)
ST = A.stage
import json
VAR = next(v for v in json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "scenes.json"))) if v["id"] == A.variant)

def lin(h):
    h = h.lstrip("#"); c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return tuple((x / 12.92 if x <= .04045 else ((x + .055) / 1.055) ** 2.4) for x in c) + (1.0,)

# ---------- σκηνή ----------
bpy.ops.wm.read_factory_settings(use_empty=True)
S = bpy.context.scene
S.render.engine = "CYCLES"; S.cycles.device = "CPU"
S.cycles.samples = A.samples or (110 if ST == 6 else 72)
S.cycles.use_denoising = True
try: S.cycles.denoiser = "OPENIMAGEDENOISE"
except Exception: pass
S.cycles.max_bounces = 6; S.cycles.caustics_reflective = False; S.cycles.caustics_refractive = False
S.render.resolution_x = int(1080 * A.res); S.render.resolution_y = int(1920 * A.res); S.render.resolution_percentage = 100
try: S.view_settings.view_transform = "AgX"; S.view_settings.look = "AgX - Medium High Contrast"
except Exception: S.view_settings.view_transform = "Filmic"
S.render.image_settings.file_format = "PNG"

# ---------- υλικά ανά ρόλο και στάδιο ----------
FLAT = {"white": "#F4F1EA", "blue": "#1F5FA8", "wood": "#8A5A34", "stone": "#8E8B84", "mortar": "#F3F0E9",
        "terra": "#C2653A", "plant": "#3F7A3A", "flower": "#D61C7B", "glass": "#22313F", "bronze": "#8C6A3C",
        "sea": "#1E6FA8", "island": "#7B8C9B", "bulb": "#FFE2A8", "lamp": "#2B2B2B", "wire": "#2B2B2B", "cream": "#EADFC8", "dome": "#1F5FA8", "thatch": "#7A5A3A", "sail": "#F1EBDD"}
FLAT["blue"] = VAR["door"]; FLAT["flower"] = VAR["flower"]
CLAY = "#D9D6D0"
MAT = {}

def nodes_mat(name):
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree; b = nt.nodes["Principled BSDF"]; return m, nt, b

def bump(nt, b, scale, strength, coord="Object", kind="noise"):
    tc = nt.nodes.new("ShaderNodeTexCoord")
    tx = nt.nodes.new("ShaderNodeTexNoise" if kind == "noise" else "ShaderNodeTexVoronoi")
    tx.inputs["Scale"].default_value = scale
    nt.links.new(tc.outputs[coord], tx.inputs["Vector"])
    bp = nt.nodes.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = strength
    nt.links.new(tx.outputs["Fac"] if kind == "noise" else tx.outputs["Distance"], bp.inputs["Height"])
    nt.links.new(bp.outputs["Normal"], b.inputs["Normal"]); return tx

def mix_color(nt, b, fac_out, c1, c2):
    r = nt.nodes.new("ShaderNodeValToRGB")
    r.color_ramp.elements[0].color = lin(c1); r.color_ramp.elements[1].color = lin(c2)
    nt.links.new(fac_out, r.inputs[0]); nt.links.new(r.outputs[0], b.inputs["Base Color"]); return r

def M(role):
    if role in MAT: return MAT[role]
    m, nt, b = nodes_mat(role)
    if ST == 1:
        b.inputs["Base Color"].default_value = lin(CLAY); b.inputs["Roughness"].default_value = .75
        if role in ("bulb",):
            b.inputs["Base Color"].default_value = lin("#EEEEEE")
    elif ST == 2:
        b.inputs["Base Color"].default_value = lin(FLAT[role]); b.inputs["Roughness"].default_value = 1.0
        try: b.inputs["Specular IOR Level"].default_value = 0.0
        except Exception: pass
    else:
        b.inputs["Base Color"].default_value = lin(FLAT[role]); b.inputs["Roughness"].default_value = .6
        if role in ("white", "cream"):
            tc = nt.nodes.new("ShaderNodeTexCoord"); nz = nt.nodes.new("ShaderNodeTexNoise")
            nz.inputs["Scale"].default_value = 3.0; nz.inputs["Detail"].default_value = 6
            nt.links.new(tc.outputs["Object"], nz.inputs["Vector"])
            r = mix_color(nt, b, nz.outputs["Fac"], "#E6E0D4" if role == "white" else "#D9CBB0", FLAT[role])
            r.color_ramp.elements[0].position = .35; r.color_ramp.elements[1].position = .65
            b.inputs["Roughness"].default_value = .9
            bump(nt, b, 40, .18)
        elif role == "mortar":
            b.inputs["Roughness"].default_value = .9; bump(nt, b, 30, .2)
        elif role == "stone":
            tc = nt.nodes.new("ShaderNodeTexCoord"); vo = nt.nodes.new("ShaderNodeTexVoronoi")
            vo.inputs["Scale"].default_value = 2.8
            nt.links.new(tc.outputs["Generated"], vo.inputs["Vector"])
            sep = nt.nodes.new("ShaderNodeSeparateColor"); nt.links.new(vo.outputs["Color"], sep.inputs[0])
            mix_color(nt, b, sep.outputs[0], "#6F6C66", "#A9A499")
            b.inputs["Roughness"].default_value = .7; bump(nt, b, 18, .35)
        elif role in ("blue", "dome"):
            b.inputs["Roughness"].default_value = .32
            try: b.inputs["Coat Weight"].default_value = .25
            except Exception: pass
            bump(nt, b, 60, .06)
        elif role == "wood":
            tc = nt.nodes.new("ShaderNodeTexCoord"); wv = nt.nodes.new("ShaderNodeTexWave")
            wv.inputs["Scale"].default_value = 6; wv.inputs["Distortion"].default_value = 6
            nt.links.new(tc.outputs["Object"], wv.inputs["Vector"])
            mix_color(nt, b, wv.outputs["Fac"], "#5E3A1F", "#9C6A40"); b.inputs["Roughness"].default_value = .55
        elif role == "terra":
            b.inputs["Roughness"].default_value = .8; bump(nt, b, 50, .15)
        elif role == "plant":
            b.inputs["Roughness"].default_value = .5
            try: b.inputs["Subsurface Weight"].default_value = .15
            except Exception: pass
        elif role == "flower":
            b.inputs["Roughness"].default_value = .45
            try: b.inputs["Subsurface Weight"].default_value = .2
            except Exception: pass
        elif role == "glass":
            b.inputs["Roughness"].default_value = .06
        elif role == "sea":
            b.inputs["Roughness"].default_value = .06
            tc = nt.nodes.new("ShaderNodeTexCoord"); nz = nt.nodes.new("ShaderNodeTexNoise")
            nz.inputs["Scale"].default_value = .9; nz.inputs["Detail"].default_value = 8
            nt.links.new(tc.outputs["Object"], nz.inputs["Vector"])
            bp = nt.nodes.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = .25
            nt.links.new(nz.outputs["Fac"], bp.inputs["Height"]); nt.links.new(bp.outputs["Normal"], b.inputs["Normal"])
        elif role == "bronze":
            b.inputs["Metallic"].default_value = 1.0; b.inputs["Roughness"].default_value = .35
        elif role in ("lamp", "wire"):
            b.inputs["Roughness"].default_value = .5
        if ST == 6 and role == "bulb":
            b.inputs["Emission Color"].default_value = lin("#FFC77A"); b.inputs["Emission Strength"].default_value = 28
        if ST == 6 and role == "glass":
            b.inputs["Emission Color"].default_value = lin("#FFB45E"); b.inputs["Emission Strength"].default_value = 2.2
            b.inputs["Base Color"].default_value = lin("#3A2A18")
    MAT[role] = m; return m

# ---------- βοηθητικά γεωμετρίας ----------
def smooth(o, bevel=0.0, seg=3):
    for p in o.data.polygons: p.use_smooth = True
    if bevel:
        md = o.modifiers.new("b", "BEVEL"); md.width = bevel; md.segments = seg; md.limit_method = "ANGLE"
        try: md.harden_normals = True
        except Exception: pass
    return o

def box(x0, x1, y0, y1, z0, z1, role="white", bevel=.03, seg=3):
    bpy.ops.mesh.primitive_cube_add(size=1, location=((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2))
    o = bpy.context.active_object; o.scale = (abs(x1 - x0), abs(y1 - y0), abs(z1 - z0))
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    smooth(o, bevel, seg); o.data.materials.append(M(role)); return o

def cyl(r, h, loc, role="white", verts=48, r2=None, bevel=.01):
    if r2 is None:
        bpy.ops.mesh.primitive_cylinder_add(radius=r, depth=h, vertices=verts, location=loc)
    else:
        bpy.ops.mesh.primitive_cone_add(radius1=r, radius2=r2, depth=h, vertices=verts, location=loc)
    o = bpy.context.active_object; smooth(o, bevel); o.data.materials.append(M(role)); return o

def sphere(r, loc, role, scale=(1, 1, 1), half=False):
    bpy.ops.mesh.primitive_uv_sphere_add(radius=r, location=loc, segments=64, ring_count=32)
    o = bpy.context.active_object; o.scale = scale
    if half:
        bm = bmesh.new(); bm.from_mesh(o.data)
        bmesh.ops.delete(bm, geom=[v for v in bm.verts if v.co.z < -1e-4], context="VERTS")
        bm.to_mesh(o.data); bm.free()
    smooth(o); o.data.materials.append(M(role)); return o

def blobs(points, role, name="blobs"):
    """Πολλές μικρές σφαίρες σε ένα mesh (λουλούδια, φύλλα, λάμπες)."""
    me = bpy.data.meshes.new(name); bm = bmesh.new()
    for (p, r) in points:
        bmesh.ops.create_icosphere(bm, subdivisions=2, radius=r, matrix=Matrix.Translation(Vector(p)))
    bm.to_mesh(me); bm.free()
    o = bpy.data.objects.new(name, me); bpy.context.collection.objects.link(o)
    for f in o.data.polygons: f.use_smooth = True
    o.data.materials.append(M(role)); return o

def curve(pts, r, role, name="wire"):
    cu = bpy.data.curves.new(name, "CURVE"); cu.dimensions = "3D"; cu.bevel_depth = r; cu.bevel_resolution = 3
    sp = cu.splines.new("POLY"); sp.points.add(len(pts) - 1)
    for i, p in enumerate(pts): sp.points[i].co = (p[0], p[1], p[2], 1)
    o = bpy.data.objects.new(name, cu); bpy.context.collection.objects.link(o); o.data.materials.append(M(role)); return o

R = random.Random(VAR.get("seed", 7))

# ---------- έδαφος: πέτρες με άσπρους αρμούς (το κλασικό νησιώτικο καλντερίμι) ----------
W = 1.6  # μισό πλάτος σοκακιού
box(-W - .2, W + .2, -4, 12.2, -.3, 0.0, "mortar", bevel=0)
st = box(-.16, .16, -.16, .16, 0, .05, "stone", bevel=.035, seg=3)
st.location = (-W + .2, -3.8, 0)
a1 = st.modifiers.new("ax", "ARRAY"); a1.count = 9; a1.use_relative_offset = False; a1.use_constant_offset = True; a1.constant_offset_displace = (.4, 0, 0)
a2 = st.modifiers.new("ay", "ARRAY"); a2.count = 40; a2.use_relative_offset = False; a2.use_constant_offset = True; a2.constant_offset_displace = (0, .4, 0)
# άσπρο περίγραμμα στις άκρες του δρόμου
box(-W, -W + .14, -4, 12, 0, .035, "white", bevel=.01); box(W - .14, W, -4, 12, 0, .035, "white", bevel=.01)

# ---------- σπίτια ----------
def house(side, y0, y1, h, depth=3.2, door=None, windows=(), balcony=False, cornice=True, setback=0.0):
    """side=-1 αριστερά (πρόσοψη προς +x), +1 δεξιά (πρόσοψη προς -x)."""
    xf = side * (W + setback)            # επιφάνεια πρόσοψης
    xb = side * (W + setback + depth)
    x0, x1 = min(xf, xb), max(xf, xb)
    box(x0, x1, y0, y1, 0, h, "white", bevel=.06, seg=4)
    if cornice:
        box(x0 - (.06 if side > 0 else 0), x1 + (.06 if side < 0 else 0), y0 - .04, y1 + .04, h, h + .14, "white", bevel=.04)
    out = -side  # προς τον δρόμο
    def on_face(t):  # x λίγο έξω από την πρόσοψη
        return xf + out * t
    if door:
        yd, wd, hd, role = door
        # πλαίσιο + πόρτα σε εσοχή
        box(min(on_face(0), on_face(.05)), max(on_face(0), on_face(.05)), yd - wd / 2 - .12, yd + wd / 2 + .12, 0, hd + .14, "white", bevel=.02)
        box(min(on_face(-.02), on_face(.07)), max(on_face(-.02), on_face(.07)), yd - wd / 2, yd + wd / 2, .02, hd, role, bevel=.012)
        for k in range(1, 4):  # σανίδες
            yy = yd - wd / 2 + k * wd / 4
            box(min(on_face(.07), on_face(.08)), max(on_face(.07), on_face(.08)), yy - .008, yy + .008, .05, hd - .04, role, bevel=0)
        # σκαλοπάτι και πόμολο
        box(min(on_face(0), on_face(.32)), max(on_face(0), on_face(.32)), yd - wd / 2 - .15, yd + wd / 2 + .15, 0, .12, "white", bevel=.02)
        sphere(.035, (on_face(.11), yd + wd / 2 - .12, 1.0), "bronze")
        # φανάρι τοίχου
        lx = on_face(.14)
        box(min(on_face(0), on_face(.06)), max(on_face(0), on_face(.06)), yd + wd / 2 + .3, yd + wd / 2 + .36, hd - .1, hd + .25, "lamp", bevel=.005)
        box(min(lx - .09, lx + .09), max(lx - .09, lx + .09), yd + wd / 2 + .24, yd + wd / 2 + .42, hd - .25, hd + .02, "lamp", bevel=.01)
        blobs([((lx, yd + wd / 2 + .33, hd - .12), .065)], "bulb", "lantern")
        LANTERNS.append((on_face(.35), yd + wd / 2 + .33, hd - .12))
    for (yw, zw, ww, hw) in windows:
        box(min(on_face(-.06), on_face(.02)), max(on_face(-.06), on_face(.02)), yw - ww / 2, yw + ww / 2, zw - hw / 2, zw + hw / 2, "glass", bevel=0)
        # περβάζι
        box(min(on_face(0), on_face(.1)), max(on_face(0), on_face(.1)), yw - ww / 2 - .08, yw + ww / 2 + .08, zw - hw / 2 - .06, zw - hw / 2, "white", bevel=.015)
        # ανοιχτά παντζούρια
        for sgn in (-1, 1):
            yc = yw + sgn * (ww / 2 + ww / 4 + .02)
            box(min(on_face(.02), on_face(.06)), max(on_face(.02), on_face(.06)), yc - ww / 4, yc + ww / 4, zw - hw / 2, zw + hw / 2, "blue", bevel=.01)
            for k in range(1, 6):
                zz = zw - hw / 2 + k * hw / 6
                box(min(on_face(.06), on_face(.075)), max(on_face(.06), on_face(.075)), yc - ww / 4 + .02, yc + ww / 4 - .02, zz - .01, zz + .01, "blue", bevel=0)
    if balcony:
        yb0, yb1, zb = balcony
        box(min(on_face(0), on_face(.7)), max(on_face(0), on_face(.7)), yb0, yb1, zb, zb + .1, "white", bevel=.02)
        for k in range(int((yb1 - yb0) / .14) + 1):
            yy = yb0 + .05 + k * .14
            if yy > yb1 - .03: break
            cyl(.015, .8, (on_face(.65), yy, zb + .5), "wood", verts=12, bevel=0)
        box(min(on_face(.6), on_face(.7)), max(on_face(.6), on_face(.7)), yb0, yb1, zb + .88, zb + .96, "wood", bevel=.01)
    return xf

LANTERNS = []
house(-1, -4, 5.8, 3.3, door=(2.6, 1.0, 2.15, "blue"), windows=[(.4, 1.75, .8, 1.0), (4.6, 1.75, .8, 1.0)])
house(-1, 6.0, 11.2, 5.4, setback=.0, door=(9.2, .95, 2.1, "blue"), windows=[(7.2, 1.7, .75, .95), (7.2, 4.1, .75, .95), (9.6, 4.1, .75, .95)])
house(1, -4, 3.6, 2.9, door=(1.4, .95, 2.05, "blue"), windows=[(-1.6, 1.7, .8, 1.0)])
house(1, 3.8, 11.2, 4.6, setback=0, windows=[(5.2, 1.6, .75, .95), (8.8, 1.6, .75, .95)], balcony=(4.6, 7.8, 2.6))
# μπλε σκαλάκια/πεζούλι στο δεξί σπίτι
box(W - .5, W, 9.3, 11, 0, .45, "white", bevel=.03)

# ---------- τέλος σοκακιού: πεζούλι, εκκλησάκι με μπλε τρούλο, θάλασσα ----------
box(-W - .2, W + .2, 12.0, 12.4, 0, .9, "white", bevel=.05)
box(-.6, 2.4, 12.4, 16.8, -6, 0, "white", bevel=.05)          # πλατωματάκι
if VAR["end"] == "windmill":
    # ανεμόμυλος (Μύκονος)
    cx, cy = .7, 15.4
    cyl(1.05, 4.2, (cx, cy, 2.1), "white", verts=64, r2=.92, bevel=.04)
    cyl(.98, .18, (cx, cy, 4.25), "white", verts=64)
    cyl(1.0, 1.1, (cx, cy, 4.85), "thatch", verts=48, r2=.05, bevel=.02)
    box(cx - .38, cx + .38, cy - 1.0, cy - .93, 0, 1.7, "blue", bevel=.02)
    box(cx - .25, cx + .25, cy - 1.0, cy - .9, 2.6, 3.1, "glass", bevel=.01)
    hub = (cx, cy - 1.15, 4.1)
    cyl(.12, .5, (cx, cy - .95, 4.1), "wood", verts=24)
    bpy.context.active_object.rotation_euler = (math.radians(90), 0, 0)
    for k in range(8):
        ang = k * math.pi / 4 + .2
        dx, dz = math.cos(ang), math.sin(ang)
        L = 2.3
        bpy.ops.mesh.primitive_cube_add(size=1, location=(hub[0] + dx * L / 2, hub[1], hub[2] + dz * L / 2), rotation=(0, -ang, 0))
        o = bpy.context.active_object; o.scale = (L, .05, .05); bpy.ops.object.transform_apply(scale=True, rotation=False, location=False)
        o.data.materials.append(M("wood"))
        # τριγωνικό πανί
        me = bpy.data.meshes.new("sail"); px, pz = -dz, dx
        v = [(hub[0] + dx * .35, hub[1] - .02, hub[2] + dz * .35), (hub[0] + dx * L, hub[1] - .02, hub[2] + dz * L),
             (hub[0] + dx * (L * .9) + px * .55, hub[1] - .02, hub[2] + dz * (L * .9) + pz * .55)]
        me.from_pydata(v, [], [(0, 1, 2)]); so = bpy.data.objects.new("sail", me); bpy.context.collection.objects.link(so)
        sol = so.modifiers.new("s", "SOLIDIFY"); sol.thickness = .015; so.data.materials.append(M("sail"))
else:
    cx, cy = .75, 15.2
    box(cx - 1.1, cx + 1.1, cy - 1.1, cy + 1.1, 0, 2.6, "white", bevel=.08, seg=4)
    box(cx - 1.2, cx + 1.2, cy - 1.2, cy + 1.2, 2.6, 2.8, "white", bevel=.05)
    cyl(.95, .45, (cx, cy, 3.02), "white", verts=64)
    sphere(.95, (cx, cy, 3.25), "dome", half=True)
    box(cx - .03, cx + .03, cy - .03, cy + .03, 4.15, 4.7, "white", bevel=.01)
    box(cx - .16, cx + .16, cy - .03, cy + .03, 4.45, 4.51, "white", bevel=.01)
    # καμπαναριό μπροστά
    bx = cx - .55
    box(bx - .4, bx + .4, cy - 1.32, cy - 1.02, 2.6, 3.8, "white", bevel=.04)
    box(bx - .22, bx + .22, cy - 1.37, cy - .97, 2.85, 3.45, "glass", bevel=.02)
    cyl(.13, .2, (bx, cy - 1.17, 3.2), "bronze", r2=.07, verts=32)
    box(cx - .4, cx + .4, cy - 1.16, cy - 1.08, 0, 1.8, "dome", bevel=.02)   # πόρτα εκκλησίας
# θάλασσα + νησάκια στον ορίζοντα
bpy.ops.mesh.primitive_plane_add(size=4000, location=(0, 1900, -6)); sea = bpy.context.active_object; sea.data.materials.append(M("sea"))
for (x, y, sx, sz) in [(-160, 900, 260, 28), (220, 1300, 380, 42), (-520, 1500, 300, 36)]:
    sphere(1, (x, y, -6), "island", scale=(sx, 60, sz), half=True)

# ---------- μικροπράγματα: γλάστρες, τραπεζάκι ----------
def pot(x, y, h=.42, r=.2):
    cyl(r, h, (x, y, h / 2), "terra", verts=40, r2=r * .72, bevel=.01)
    cyl(r * 1.08, .06, (x, y, h - .03), "terra", verts=40)
    return (x, y, h)

POTS = [pot(-W + .3, 1.65), pot(-W + .3, 3.55, .5, .17), pot(W - .3, 2.4), pot(-W + .3, 8.4, .36, .16), pot(W - .35, 9.0, .45, .18), pot(.9, 11.8, .4, .18)]
# τραπεζάκι καφενείου με δύο μπλε καρέκλες
tx, ty = W - .55, 5.4
cyl(.32, .04, (tx, ty, .74), "wood", verts=48); cyl(.035, .72, (tx, ty, .37), "lamp", verts=16)
for dy in (-.55, .55):
    yy = ty + dy
    box(tx - .2, tx + .2, yy - .2, yy + .2, .44, .48, "blue", bevel=.01)
    for ox in (-.17, .17):
        for oy in (-.17, .17):
            box(tx + ox - .018, tx + ox + .018, yy + oy - .018, yy + oy + .018, 0, .44, "blue", bevel=0)
    by = yy + (.19 if dy > 0 else -.19)
    box(tx - .2, tx + .2, by - .02, by + .02, .48, .9, "blue", bevel=.01)

# ---------- στάδιο 5+: φυτά και βουκαμβίλιες ----------
if ST >= 5:
    leaves = []
    for (x, y, h) in POTS:
        for _ in range(26):
            a = R.random() * 6.283; rr = R.random() * .2
            leaves.append(((x + math.cos(a) * rr, y + math.sin(a) * rr, h + .08 + R.random() * .35), .06 + R.random() * .05))
    flowers, fleaves = [], []
    # βουκαμβίλια πάνω από την πόρτα του αριστερού σπιτιού και κατεβαίνει στο πλάι
    for _ in range(2600):
        y = 1.2 + R.random() * 3.2
        top = 3.35 - .6 * ((y - 2.6) / 1.6) ** 2
        z = top - (R.random() ** 1.8) * (1.5 if abs(y - 2.6) > .8 else .55)
        x = -W + .05 + R.random() ** 2 * .45
        (flowers if R.random() < .62 else fleaves).append(((x, y, z), .014 + R.random() * .018))
    # δεύτερη πάνω από το μπαλκόνι δεξιά
    for _ in range(1400):
        y = 4.4 + R.random() * 3.6; z = 4.55 - R.random() ** 1.6 * 1.1; x = W - .05 - R.random() ** 2 * .4
        (flowers if R.random() < .6 else fleaves).append(((x, y, z), .013 + R.random() * .016))
    blobs(leaves + fleaves, "plant", "leaves"); blobs(flowers, "flower", "flowers")

# ---------- στάδιο 6: γιρλάντες με λαμπάκια ----------
if ST >= 6 or ST == 1:
    pass
if ST >= 6:
    for (y0, y1, z0, z1, sag) in [(1.2, 2.2, 3.15, 2.8, .45), (4.4, 5.0, 3.2, 3.6, .5), (7.4, 8.0, 4.4, 3.9, .55), (10.2, 10.8, 4.6, 4.1, .5)]:
        pts, bulbs = [], []
        for i in range(41):
            t = i / 40; x = -W + t * 2 * W; y = y0 + (y1 - y0) * t
            z = z0 + (z1 - z0) * t - sag * 4 * t * (1 - t)
            pts.append((x, y, z))
            if i % 3 == 1: bulbs.append(((x, y, z - .07), .045))
        curve(pts, .006, "wire"); blobs(bulbs, "bulb", "bulbs")

# ---------- φωτισμός ----------
w = bpy.data.worlds.new("w"); S.world = w; w.use_nodes = True
nt = w.node_tree; bg = nt.nodes["Background"]
tc = nt.nodes.new("ShaderNodeTexCoord"); sep = nt.nodes.new("ShaderNodeSeparateXYZ"); ramp = nt.nodes.new("ShaderNodeValToRGB")
nt.links.new(tc.outputs["Generated"], sep.inputs[0]); nt.links.new(sep.outputs["Z"], ramp.inputs[0]); nt.links.new(ramp.outputs[0], bg.inputs[0])
el = ramp.color_ramp.elements

def sky(h1, h2, z2=.55, strength=1.0, h0=None):
    el[0].position = 0.0; el[0].color = lin(h0 or h1)
    el[1].position = z2; el[1].color = lin(h2)
    if h0: e = el.new(.03); e.color = lin(h1)
    bg.inputs[1].default_value = strength

def sun(elev, az, strength, color="#FFFFFF", angle=1.0):
    bpy.ops.object.light_add(type="SUN")
    L = bpy.context.active_object; L.rotation_euler = (math.radians(90 - elev), 0, math.radians(az))
    L.data.energy = strength; L.data.color = lin(color)[:3]; L.data.angle = math.radians(angle); return L

if ST == 1:
    sky("#F2F2F2", "#DADADA", strength=1.1); sun(50, -35, 2.6, angle=12)
elif ST in (2, 3):
    sky("#DCEBF5", "#5C9BD1", strength=1.0); sun(55, -35, 4.2, "#FFF6EA", angle=1.5)
elif ST in (4, 5):
    sky("#FFBE85", "#5E8BC0", z2=.5, strength=.85, h0="#FF9F5E"); sun(24, -112, 6.5, "#FFA95C", angle=1.0)
else:
    sky("#5A5F8E", "#0D1836", z2=.45, strength=.45, h0="#C9826A")
    for (x, y, z) in LANTERNS:
        bpy.ops.object.light_add(type="POINT", location=(x, y, z)); L = bpy.context.active_object
        L.data.energy = 90; L.data.color = lin("#FFB766")[:3]; L.data.shadow_soft_size = .15
    for (x, y, z) in [(0, 1.8, 2.6), (0, 4.7, 3.0), (0, 7.7, 3.7), (0, 10.5, 3.9)]:
        bpy.ops.object.light_add(type="POINT", location=(x, y, z)); L = bpy.context.active_object
        L.data.energy = 32; L.data.color = lin("#FFC27A")[:3]; L.data.shadow_soft_size = 1.2
    # φεγγαράκι-φως από τη θάλασσα για περίγραμμα
    sun(14, 160, .25, "#9DB6FF", angle=2)

# ---------- κάμερα ----------
cd = bpy.data.cameras.new("cam"); cd.lens = 22; cd.sensor_fit = "VERTICAL"; cd.sensor_height = 36 * 16 / 9 * .5 * 1.0
cd.sensor_height = 32
cam = bpy.data.objects.new("cam", cd); bpy.context.collection.objects.link(cam); S.camera = cam
cam.location = (.1, -3.6, 1.55)
tgt = bpy.data.objects.new("t", None); bpy.context.collection.objects.link(tgt); tgt.location = (.3, 12, 2.0)
c = cam.constraints.new("TRACK_TO"); c.target = tgt; c.track_axis = "TRACK_NEGATIVE_Z"; c.up_axis = "UP_Y"
if ST == 6:
    cd.dof.use_dof = True; cd.dof.aperture_fstop = 4.0; cd.dof.focus_distance = 7.5

os.makedirs(A.out, exist_ok=True)
S.render.filepath = os.path.join(os.path.abspath(A.out), f"stage{ST}.png")
bpy.ops.render.render(write_still=True)
print("OK", S.render.filepath)
