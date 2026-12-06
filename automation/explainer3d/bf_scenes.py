# ---------- Black Friday στην Ερμού (μινιατούρα / diorama) ----------
import random as _rnd

BF_COLS = ["#E9D7B5", "#E7C3A6", "#F1E6CF", "#D9C2A0", "#EBD2C2", "#E2D9C4", "#D8B79A"]
CLOTH = ["#C0392B", "#2E86C1", "#F4D03F", "#1E8449", "#AF7AC5", "#F5F5F5", "#212F3D", "#E67E22", "#EC7099"]

def bf_world(dark="#0A1A2C"):
    """Νυχτερινός κόσμος: σκοτεινό φόντο, χαμηλό ψυχρό γέμισμα (τα φώτα τα δίνουν βιτρίνες και γιρλάντες)."""
    s = bpy.context.scene
    nt = s.world.node_tree
    for n in list(nt.nodes):
        if n.type not in ("OUTPUT_WORLD",): nt.nodes.remove(n)
    bg = nt.nodes.new("ShaderNodeBackground"); bg.inputs[0].default_value = hexc(dark); bg.inputs[1].default_value = .35
    nt.links.new(bg.outputs[0], nt.nodes["World Output"].inputs[0])
    bpy.ops.object.light_add(type="AREA", location=(-6, -10, 14), rotation=(math.radians(40), 0, math.radians(-30)))
    L = bpy.context.active_object; L.data.energy = 900; L.data.size = 10; L.data.color = hexc("#8FB4FF")[:3]
    bpy.ops.mesh.primitive_plane_add(size=200, location=(0, 0, -.95)); f = bpy.context.active_object
    f.data.materials.append(mat("void", "#07121F", rough=.9))


import bmesh as _bm
from mathutils import Matrix as _Mx

def mesh_obj(name, parts, mats, smooth_all=False):
    """parts: λίστα (kind, center, size, mat_index). kind: cube | ico | cyl. Ένα αντικείμενο, πολλά υλικά."""
    me = bpy.data.meshes.new(name); bm = _bm.new()
    for kind, c, sz, mi in parts:
        M = _Mx.Translation(c) @ _Mx.Diagonal((sz[0], sz[1], sz[2], 1))
        if kind == "cube": g = _bm.ops.create_cube(bm, size=1.0, matrix=M)
        elif kind == "ico": g = _bm.ops.create_icosphere(bm, subdivisions=2, radius=1.0, matrix=M)
        else: g = _bm.ops.create_cone(bm, cap_ends=True, segments=14, radius1=1.0, radius2=1.0, depth=1.0, matrix=M)
        for f in {f for v in g["verts"] for f in v.link_faces}:
            f.material_index = mi; f.smooth = kind != "cube" or smooth_all
    bm.to_mesh(me); bm.free()
    o = bpy.data.objects.new(name, me); bpy.context.collection.objects.link(o)
    for m in mats: o.data.materials.append(m)
    return o

_PT = {}
def person_mesh(rng, h, bags, suitcase):
    """Πρότυπα ανθρώπων (κοινά mesh) — κάθε άνθρωπος είναι απλώς αντίγραφο αντικειμένου."""
    key_ = (bags, suitcase, rng.randrange(14))
    if key_ in _PT: return _PT[key_]
    r2 = _rnd.Random(hash(key_))
    col = r2.choice(CLOTH + ["#3B4A5A", "#5D4037", "#1B2631"]); legs = r2.choice(["#1B2631", "#34495E", "#5D6D7E", "#212121"])
    skin = r2.choice(["#F1C9A5", "#E0AC69", "#C68642", "#F6D7B0", "#8D5524"]); hair = r2.choice(["#1C1C1C", "#4E342E", "#8D6E63", "#D7B56D"])
    mats = [mat("pb" + col, col, rough=.6), mat("lg" + legs, legs, rough=.7), mat("sk" + skin, skin, rough=.55), mat("hr" + hair, hair, rough=.7)]
    P = [("cyl", (0, 0, .95), (.28, .28, .62), 0), ("cyl", (0, 0, .33), (.22, .22, .62), 1), ("ico", (0, 0, 1.48), (.21, .21, .21), 2), ("ico", (0, .03, 1.55), (.215, .215, .15), 3)]
    for k in range(bags):
        bc = r2.choice(["#F5F5F5", "#111111", "#C0392B", "#F0B650", "#E8DCC8"]); mats.append(mat("bag" + bc, bc, rough=.5))
        P.append(("cube", ((1 if k == 0 else -1) * .36, 0, .62), (.32, .12, .38), len(mats) - 1))
    if suitcase:
        sc = r2.choice(["#2E86C1", "#C0392B", "#F4D03F", "#17202A", "#AF7AC5", "#48C9B0"]); mats.append(mat("sc" + sc, sc, rough=.35, coat=.6))
        P.append(("cube", (.44, -.1, .36), (.42, .26, .62), len(mats) - 1)); mats.append(mat("hdl", "#555555", rough=.4, metal=.6))
        P.append(("cube", (.44, -.1, .86), (.05, .05, .4), len(mats) - 1))
    o = mesh_obj("ptpl", P, mats); o.hide_render = True; o.hide_viewport = True
    _PT[key_] = o.data
    return o.data

def bf_person(loc, rng, h=.5, bags=0, suitcase=False, rot_z=0.0):
    me = person_mesh(rng, h, bags, suitcase)
    o = bpy.data.objects.new("p", me); bpy.context.collection.objects.link(o)
    o.location = loc; o.scale = (h, h, h); o.rotation_euler = (0, 0, rot_z)
    return o

def bob(o, amp=.025):
    """Μικρό «πήγαινε-έλα» σαν βήμα, με Noise πάνω στο z."""
    key(o, "location", 1, tuple(o.location), "LINEAR")
    fc = o.animation_data.action.fcurves.find("location", index=2)
    m = fc.modifiers.new("NOISE"); m.strength = amp * 2; m.scale = 4 + _rnd.random() * 3; m.phase = _rnd.random() * 100

def walk(o, dy, rng):
    x, y, z = o.location
    key(o, "location", 1, (x, y, z), "LINEAR"); key(o, "location", N, (x, y + dy, z), "LINEAR")
    fc = o.animation_data.action.fcurves.find("location", index=2)
    m = fc.modifiers.new("NOISE"); m.strength = .05; m.scale = 3 + rng.random() * 2; m.phase = rng.random() * 100

def bf_building(side, y0, y1, h, rng, sign=None, floor_h=.95):
    """Νεοκλασικό κτίριο της Ερμού με φωτισμένη βιτρίνα. side=-1 αριστερά (κοιτάει +x), +1 δεξιά."""
    W = 2.2; dep = 3.0
    xf = side * W; xb = side * (W + dep); cx = (xf + xb) / 2; cy = (y0 + y1) / 2; w = y1 - y0
    col = rng.choice(BF_COLS)
    box((dep, w - .06, h), (cx, cy, h / 2), mat("fac" + col, col, rough=.85), bevel=.04)
    box((dep + .12, w + .02, .18), (cx - side * .06, cy, h + .02), mat("corn", "#F3EAD8", rough=.7), bevel=.04)
    out = -side
    # βιτρίνα ισογείου
    gx = xf + out * .03
    box((.06, w - .5, 1.25), (gx, cy, .72), mat("shopglass", "#FFE2B0", emit="#FFD39A", estr=5.5, rough=.2), bevel=0)
    box((.1, w - .3, .12), (xf + out * .05, cy, 1.42), mat("frame", "#1B1B1B", rough=.4), bevel=.01)
    if sign:
        rot = (math.radians(90), 0, math.radians(90 if side < 0 else -90))
        plane_img(T(sign), min(w - .5, 2.1), (min(w - .5, 2.1)) / 4, (xf + out * .09, cy, 1.78), rot=rot, emit=2.2, rough=.4)
    # παράθυρα, περβάζια, μπαλκόνια: ένα mesh ανά κτίριο
    P = []
    nfl = int((h - 1.7) / floor_h)
    for f in range(nfl):
        z = 2.15 + f * floor_h
        nw = max(2, int(w / .75))
        for k in range(nw):
            y = y0 + (k + .5) * w / nw
            P.append(("cube", (xf + out * .02, y, z), (.05, .32, .52), 0 if rng.random() < .55 else 1))
            P.append(("cube", (xf + out * .05, y, z + .32), (.08, .42, .06), 2))
        if f == 0:
            P.append(("cube", (xf + out * .16, cy, z - .32), (.32, w - .3, .05), 2))
            for k in range(int((w - .3) / .12)):
                P.append(("cube", (xf + out * .3, y0 + .2 + k * .12, z - .17), (.015, .015, .26), 3))
    if P:
        mesh_obj("win", P, [mat("winL", "#FFC77A", emit="#FFB766", estr=3.2, rough=.3), mat("winD", "#1A2533", rough=.25), mat("corn", "#F3EAD8", rough=.7), mat("rail", "#222222", rough=.4, metal=.5)])

def bf_street(rng, y0=-14, y1=14, signs=None):
    box((5.0, y1 - y0, .3), (0, (y0 + y1) / 2, -.15), mat("pave", "#9A948A", rough=.75), bevel=.02)
    # πλάκες
    mesh_obj("joints", [("cube", (0, y + .5, .005), (4.2, .03, .02), 0) for y in range(int(y0), int(y1))], [mat("joint", "#7E786F", rough=.9)])
    box((12, y1 - y0 + 1, .6), (0, (y0 + y1) / 2, -.6), mat("plinth", "#2B1D14", rough=.4, coat=.6), bevel=.08)  # βάση μακέτας
    signs = signs or {}
    for side in (-1, 1):
        y = y0
        i = 0
        while y < y1 - .5:
            w = rng.choice([2.6, 3.0, 3.4])
            h = rng.choice([4.6, 5.5, 6.4, 7.2])
            bf_building(side, y, min(y1, y + w), h, rng, sign=signs.get((side, i), rng.choice(["sign_shop1.png", "sign_shop2.png", "sign_shop3.png", "sign_sale.png", None])))
            y += w; i += 1
    # πανό BLACK FRIDAY και γιρλάντες πάνω από τον δρόμο
    for y in (-6.5, 1.5, 9.5):
        plane_img(T("sign_bf.png"), 3.6, .8, (0, y, 4.2), emit=3.0)
        for sx in (-1, 1): cyl(.012, 1.0, (sx * 2.0, y, 4.2), mat("wire", "#222222"), verts=8)
    B = []
    for y in (-10, -2.5, 5.5, 12.5):
        for i in range(25):
            t = i / 24; B.append(("ico", (-2.2 + 4.4 * t, y, 4.9 - .55 * 4 * t * (1 - t)), (.045, .045, .045), 0))
    mesh_obj("bulbs", B, [mat("bulb", "#FFE7B0", emit="#FFC77A", estr=18)])

def bf_crowd(rng, n, y0, y1, xs=(-1.8, 1.8), move=True, bags_p=.6, suit_p=.25, h=.5):
    ppl = []
    for i in range(n):
        x = rng.uniform(*xs); y = rng.uniform(y0, y1)
        d = rng.choice([-1, 1])
        p = bf_person((x, y, 0), rng, h=h, bags=(2 if rng.random() < .25 else 1) if rng.random() < bags_p else 0,
                      suitcase=rng.random() < suit_p, rot_z=(0 if d > 0 else math.pi) + rng.uniform(-.3, .3))
        if move: walk(p, d * rng.uniform(.25, .55) * A.dur, rng)
        ppl.append(p)
    return ppl

def s_bf_aerial():
    bf_world()
    rng = _rnd.Random(5)
    bf_street(rng, signs={(-1, 2): "sign_zara.png", (1, 3): "sign_pb.png"})
    bf_crowd(rng, 170, -13, 13)
    camera((9, -22, 19), (5.5, -15, 9.5), (0, 0, 1.0), lens=45, fstop=1.6)

def s_bf_queue():
    bf_world()
    rng = _rnd.Random(9)
    bf_street(rng, y0=-10, y1=12, signs={(-1, 2): "sign_zara.png", (-1, 4): "sign_pb.png"})
    # ουρά έξω από τη ZARA (αριστερά) — ξέρουμε περίπου πού πέφτει
    for k in range(18):
        p = bf_person((-1.5 + (k % 2) * .25, -3.5 - k * .42, 0), rng, h=.5, bags=0, suitcase=rng.random() < .4, rot_z=math.radians(rng.uniform(-20, 20)))
        bob(p, .01)
    for k in range(16):
        p = bf_person((-1.5 + (k % 2) * .25, 5.0 + k * .42, 0), rng, h=.5, bags=0, suitcase=rng.random() < .4, rot_z=math.pi + math.radians(rng.uniform(-20, 20)))
        bob(p, .01)
    bf_crowd(rng, 60, -10, 12, xs=(-.6, 1.9))
    camera((4.2, -11.5, 2.6), (3.4, -6.5, 2.1), (-1.6, 0, 1.2), lens=30, fstop=2.2)

def s_bf_israelis():
    bf_world()
    rng = _rnd.Random(13)
    bf_street(rng, y0=-8, y1=10, signs={(-1, 1): "sign_zara.png", (1, 1): "sign_pb.png"})
    grp = []
    for k in range(9):
        x = -1.0 + (k % 3) * .7; y = -1.5 + (k // 3) * .7
        p = bf_person((x, y, 0), rng, h=.5 if k % 4 else .36, bags=2 if k % 2 else 1, suitcase=k % 3 == 0, rot_z=math.radians(rng.uniform(-25, 25)))
        bob(p, .015); grp.append(p)
    for i, p in enumerate(grp[:6]):
        bb = plane_img(T("bubble_il.png"), .55, .48, (p.location.x, p.location.y - .1, p.location.z + 1.25), emit=1.0)
        pop(bb, F(.35 + .18 * i), 10)
    bf_crowd(rng, 50, -8, 10)
    camera((2.6, -7.5, 2.4), (1.6, -6.0, 2.0), (-.3, -.4, .75), lens=38, fstop=2.0)

def s_bf_suitcase():
    stage("#0D3350")
    rng = _rnd.Random(21)
    # ανοιχτή βαλίτσα
    m = mat("suit", "#2E86C1", rough=.3, coat=.8)
    box((2.6, 1.7, .5), (0, 0, .3), m, bevel=.12)
    box((2.4, 1.5, .02), (0, 0, .56), mat("lining", "#1B2F45", rough=.9), bevel=0)
    lid = empty((0, .85, .55))
    lb = box((2.6, .5, 1.7), (0, 1.1, 1.4), m, bevel=.12); parent(lb, lid)
    lid.rotation_euler = (math.radians(-10), 0, 0)
    key(lid, "rotation_euler", 1, (math.radians(-10), 0, 0), "SINE")
    close_f = max(F(A.dur * .78), 2)
    key(lid, "rotation_euler", close_f - F(.5), (math.radians(-10), 0, 0), "SINE")
    key(lid, "rotation_euler", close_f, (math.radians(-90), 0, 0), "BACK", "EASE_OUT")
    # ρούχα που πέφτουν μέσα και στοιβάζονται
    k = 0
    for layer in range(4):
        for cx in (-.6, .6):
            col = CLOTH[k % len(CLOTH)]
            c = box((1.0, 1.25, .14), (cx, 0, .65 + layer * .15), mat("cl" + col, col, rough=.85), bevel=.05)
            fall(c, F(.15 + .17 * k), 4.0 + layer, 12)
            k += 1
    # άδεια κρεμάστρα πίσω
    for x in (-2.0, 2.0): cyl(.04, 2.6, (x, 2.6, 1.3), mat("pole", "#C9CED6", rough=.25, metal=1))
    cyl(.04, 4.0, (0, 2.6, 2.6), mat("pole", "#C9CED6", rough=.25, metal=1), rot=(0, math.radians(90), 0))
    for i in range(7):
        hg = cone(.25, .0, .2, (-1.5 + i * .5, 2.6, 2.35), mat("hang", "#C9CED6", rough=.3, metal=.8), verts=3)
    camera((3.2, -6.8, 4.6), (2.4, -5.8, 4.0), (0, .2, .9), lens=40, fstop=3.2)

def s_bf_scale():
    stage()
    gm = mat("gold", GOLD, rough=.22, metal=1)
    cyl(.9, .25, (0, 0, .13), gm); cyl(.09, 3.2, (0, 0, 1.75), gm); sphere(.16, (0, 0, 3.4), gm)
    beam = empty((0, 0, 3.3))
    bm = box((4.6, .14, .14), (0, 0, 3.3), gm, bevel=.05); parent(bm, beam)
    pans = []
    for sx, tex in ((-1, "tag_il.png"), (1, "tag_gr.png")):
        pe = empty((sx * 2.2, 0, 3.3)); parent(pe, beam)
        for dx in (-.35, .35): parent(cyl(.012, 1.3, (sx * 2.2 + dx, 0, 2.65), gm, verts=8), pe)
        parent(cyl(.65, .08, (sx * 2.2, 0, 2.0), gm), pe)
        tg = plane_img(T(tex), 1.2, .74, (sx * 2.2, -.05, 2.5), emit=.5); parent(tg, pe)
        pans.append(pe)
    # η ζυγαριά γέρνει: το Ισραήλ (αριστερά) βαραίνει
    key(beam, "rotation_euler", 1, (0, 0, 0), "SINE")
    key(beam, "rotation_euler", F(.5), (0, 0, 0), "SINE")
    key(beam, "rotation_euler", F(1.4), (0, math.radians(-14), 0), "ELASTIC", "EASE_OUT")
    for pe in pans:  # τα πιάτα μένουν κάθετα
        key(pe, "rotation_euler", 1, (0, 0, 0), "SINE"); key(pe, "rotation_euler", F(.5), (0, 0, 0), "SINE")
        key(pe, "rotation_euler", F(1.4), (0, math.radians(14), 0), "ELASTIC", "EASE_OUT")
    for i in range(6):
        c = coin((-2.2 + (i % 3 - 1) * .3, 0, 2.15 + (i // 3) * .09)); c.rotation_euler = (0, 0, 0); parent(c, pans[0]); pop(c, F(.2 + .08 * i), 8)
    camera((0, -10.5, 3.2), (.6, -9.4, 3.0), (0, 0, 2.6), lens=50, fstop=2.8)

def s_bf_taxfree():
    stage("#0D3350")
    box((5.0, 1.4, 1.2), (0, 0, .6), mat("desk", "#E8E1D3", rough=.6), bevel=.06)
    box((5.2, 1.6, .1), (0, 0, 1.25), mat("deskt", NAVY, rough=.3, coat=.6), bevel=.03)
    plane_img(T("taxfree.png"), 3.2, .96, (0, 1.4, 3.1), emit=1.6)
    for x in (-1.7, 1.7): cyl(.03, 1.6, (x, 1.42, 3.9), mat("pole", "#C9CED6", rough=.25, metal=1), verts=8)
    rc = plane_img(T("receipt.png"), .7, 1.17, (-.3, -.2, 1.32), rot=(0, 0, math.radians(8)), emit=.3)
    pop(rc, 2, 10)
    # σφραγίδα
    st = empty((.9, -.1, 2.6))
    parent(cyl(.28, .14, (.9, -.1, 2.6), mat("stamp", "#C0102A", rough=.5)), st)
    parent(cyl(.08, .7, (.9, -.1, 3.0), mat("wood", "#8A5A34", rough=.6)), st)
    parent(sphere(.18, (.9, -.1, 3.4), mat("wood", "#8A5A34", rough=.6)), st)
    hit = F(1.0)
    key(st, "location", 1, (.9, -.1, 2.6), "SINE"); key(st, "location", hit - 6, (.9, -.1, 2.6), "SINE")
    key(st, "location", hit, (-.25, -.15, 1.5), "SINE", "EASE_IN"); key(st, "location", hit + 8, (.9, -.1, 2.6), "BACK", "EASE_OUT")
    for i in range(7):
        c = coin((-.3 + (i - 3) * .35, -1.2, 1.8 + (i % 2) * .4)); c.rotation_euler = (math.radians(70), 0, math.radians(15 * i))
        pop(c, hit + 4 + i * 2, 10); spin(c, 1, .6)
    camera((2.4, -7.6, 3.6), (1.6, -6.6, 3.2), (0, 0, 1.6), lens=42, fstop=3.0)

def s_bf_plane():
    bf_world("#10294A")
    # λόφος της Ακρόπολης με Παρθενώνα
    hill = sphere(1, (0, 3, -1.2), mat("rock", "#B8A587", rough=.9)); hill.scale = (5.5, 3.2, 2.4)
    stn = mat("marble", "#EFE6D2", rough=.6, emit="#FFD8A0", estr=.6)
    box((3.0, 1.4, .18), (0, 3, 1.25), stn, bevel=.03)
    for i in range(8):
        for yy in (2.4, 3.6): cyl(.08, .9, (-1.3 + i * .37, yy, 1.8), stn, verts=16)
    box((3.0, 1.4, .16), (0, 3, 2.32), stn, bevel=.03)
    cone(1.65, .0, .38, (0, 3, 2.6), stn, verts=4).rotation_euler = (0, 0, math.radians(45))
    # αεροπλάνο που απογειώνεται
    pl = empty((-9, -2, 1.5))
    wm = mat("plane", "#F4F6F8", rough=.25, coat=.7)
    parent(cyl(.35, 4.2, (-9, -2, 1.5), wm, rot=(0, math.radians(90), 0)), pl)
    parent(sphere(.35, (-6.9, -2, 1.5), wm), pl)
    wg = box((1.1, 4.4, .06), (-9.2, -2, 1.45), wm, bevel=.03); parent(wg, pl)
    parent(box((.8, .06, .9), (-10.9, -2, 1.95), mat("tail", "#0B3A5B", rough=.3), bevel=.03), pl)
    parent(box((.6, 1.6, .05), (-10.9, -2, 1.55), wm, bevel=.02), pl)
    for x in (-8.6, -9.4, -8.0, -7.4):
        parent(box((.22, .02, .14), (x, -2.36, 1.62), mat("win", "#1A2533", rough=.2), bevel=.01), pl)
    key(pl, "location", 1, (0, 0, 0), "SINE")
    key(pl, "location", N, (14, 0, 4.2), "SINE", "EASE_IN")
    key(pl, "rotation_euler", 1, (0, 0, 0)); key(pl, "rotation_euler", N, (0, math.radians(-12), 0))
    mesh_obj("city", [("ico", (_rnd.uniform(-14, 14), _rnd.uniform(6, 14), _rnd.uniform(-.8, .2)), (.04, .04, .04), 0) for i in range(40)], [mat("cityl", "#FFE0A0", emit="#FFC77A", estr=10)])
    camera((2.5, -14, 3.0), (1.5, -12.5, 3.4), (0, 1.5, 2.0), lens=34, fstop=4.5)

SCENES.update({"bf_aerial": s_bf_aerial, "bf_queue": s_bf_queue, "bf_israelis": s_bf_israelis, "bf_suitcase": s_bf_suitcase,
               "bf_scale": s_bf_scale, "bf_taxfree": s_bf_taxfree, "bf_plane": s_bf_plane})
