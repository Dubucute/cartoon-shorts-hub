# Bakit Iba-iba ang Kulay ng Paputok? — Blender scene (own design)
# Usage: blender -b --python scene.py -- --frames 2,6,9 --out qa_out --res 540x960 --samples 16
#        blender -b --python scene.py -- --range 1 150 --out frames --res 720x1280 --samples 32
import bpy, math, random, os, sys
from mathutils import Vector

argv = sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else []
def opt(name, default):
    return argv[argv.index(name)+1] if name in argv else default
OUT = os.path.abspath(opt("--out", "qa_out")); os.makedirs(OUT, exist_ok=True)
RES = opt("--res", "540x960"); W,H = [int(x) for x in RES.split("x")]
SAMPLES = int(opt("--samples", "16"))
FPS = 30; DUR = 45.0
random.seed(20261228)

bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
sc.render.engine = 'BLENDER_EEVEE_NEXT'
sc.eevee.taa_render_samples = SAMPLES
sc.eevee.use_shadows = False
sc.render.resolution_x, sc.render.resolution_y = W, H
sc.render.resolution_percentage = 100
sc.render.fps = FPS
sc.frame_start, sc.frame_end = 1, int(DUR*FPS)
sc.view_settings.view_transform = 'Standard'
sc.view_settings.look = 'None'
sc.view_settings.exposure = 0.38
world = bpy.data.worlds.new("W"); sc.world = world
world.use_nodes = True
bg = world.node_tree.nodes["Background"]
bg.inputs[0].default_value = (0.012, 0.02, 0.07, 1); bg.inputs[1].default_value = 0.85

MATS = {}
def mat(name, color, rough=0.75, emit=None, emit_s=0.0, metal=0.0, alpha=1.0):
    if name in MATS: return MATS[name]
    m = bpy.data.materials.new(name); m.use_nodes = True
    bs = m.node_tree.nodes["Principled BSDF"]
    bs.inputs["Base Color"].default_value = (*color, 1)
    bs.inputs["Roughness"].default_value = rough
    bs.inputs["Metallic"].default_value = metal
    if emit is not None:
        bs.inputs["Emission Color"].default_value = (*emit, 1)
        bs.inputs["Emission Strength"].default_value = emit_s
    if alpha < 1:
        bs.inputs["Alpha"].default_value = alpha
        m.surface_render_method = 'DITHERED'
    MATS[name] = m; return m

def link(obj, material=None):
    bpy.context.collection.objects.link(obj)
    if material: obj.data.materials.append(material)
    return obj

def box(name, loc, scale, material, rot=(0,0,0), bevel=0.0):
    bpy.ops.mesh.primitive_cube_add(location=loc, rotation=rot)
    o = bpy.context.object; o.name = name; o.dimensions = scale
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    if bevel:
        mod = o.modifiers.new("bev", 'BEVEL'); mod.width = bevel; mod.segments = 2
    if material: o.data.materials.append(material)
    return o

def cyl(name, loc, radius, depth, material, rot=(0,0,0), verts=20):
    bpy.ops.mesh.primitive_cylinder_add(vertices=verts, radius=radius, depth=depth, location=loc, rotation=rot)
    o = bpy.context.object; o.name = name
    if material: o.data.materials.append(material)
    return o

def sph(name, loc, scale, material, seg=24):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=seg, ring_count=max(8,seg//2), location=loc)
    o = bpy.context.object; o.name = name; o.scale = scale
    bpy.ops.object.shade_smooth()
    if material: o.data.materials.append(material)
    return o

def cone(name, loc, r1, r2, depth, material, rot=(0,0,0), verts=20):
    bpy.ops.mesh.primitive_cone_add(vertices=verts, radius1=r1, radius2=r2, depth=depth, location=loc, rotation=rot)
    o = bpy.context.object; o.name = name
    if material: o.data.materials.append(material)
    return o

def prism_roof(name, loc, w, d, h, material):
    # triangular prism along X
    hw, hd = w/2, d/2
    verts = [(-hw,-hd,0),(hw,-hd,0),(hw,hd,0),(-hw,hd,0),(-hw,0,h),(hw,0,h)]
    faces = [(0,1,5,4),(3,2,5,4),(0,4,3),(1,2,5),(0,3,2,1)]
    me = bpy.data.meshes.new(name); me.from_pydata(verts, [], faces); me.update()
    o = bpy.data.objects.new(name, me); o.location = loc
    return link(o, material)

def curve_wire(name, pts, material, bevel=0.012):
    cu = bpy.data.curves.new(name, 'CURVE'); cu.dimensions = '3D'
    cu.bevel_depth = bevel; cu.bevel_resolution = 2
    sp = cu.splines.new('POLY'); sp.points.add(len(pts)-1)
    for p, co in zip(sp.points, pts): p.co = (*co, 1)
    o = bpy.data.objects.new(name, cu)
    return link(o, material)

def sag_pts(a, b, sag=0.5, n=14):
    pts = []
    for i in range(n+1):
        t = i/n
        p = [a[j]+(b[j]-a[j])*t for j in range(3)]
        p[2] -= sag*4*t*(1-t); pts.append(tuple(p))
    return pts

def text_obj(name, body, loc, size, material, rot=(math.radians(90),0,0), align='CENTER'):
    cu = bpy.data.curves.new(name, 'FONT'); cu.body = body; cu.size = size
    cu.align_x = align; cu.align_y = 'CENTER'; cu.extrude = 0.012
    o = bpy.data.objects.new(name, cu); o.location = loc; o.rotation_euler = rot
    return link(o, material)

# ---------- palette ----------
M = {
 'road': mat('road',(0.05,0.055,0.07),0.95), 'walk': mat('walk',(0.16,0.15,0.16),0.95),
 'line': mat('line',(0.85,0.8,0.55),0.8), 'grass': mat('grass',(0.03,0.12,0.05),1),
 'pole': mat('pole',(0.16,0.12,0.09),0.9), 'wire': mat('wire',(0.01,0.01,0.015),0.9),
 'winwarm': mat('winwarm',(1,0.62,0.25),0.4,emit=(1,0.55,0.18),emit_s=2.6),
 'wincool': mat('wincool',(0.65,0.8,1),0.4,emit=(0.5,0.7,1),emit_s=1.4),
 'frame': mat('frame',(0.09,0.06,0.04),0.85), 'door': mat('door',(0.25,0.1,0.05),0.8),
 'white': mat('white',(0.92,0.9,0.86),0.7), 'black': mat('black',(0.02,0.02,0.025),0.8),
 'moon': mat('moon',(0.95,0.93,0.8),0.6,emit=(0.9,0.88,0.7),emit_s=1.6),
 'star': mat('star',(1,1,1),0.5,emit=(1,1,1),emit_s=2.0),
 'puddle': mat('puddle',(0.05,0.09,0.18),0.08,metal=0.85),
 'wood': mat('wood',(0.32,0.19,0.1),0.85), 'wood2': mat('wood2',(0.45,0.28,0.15),0.85),
}
def C(rgb): return mat('c'+str(rgb), rgb, 0.78)

# ---------- ground / kalsada ----------
box('ground',(0,10,-0.06),(60,46,0.1),M['grass'])
box('road',(0,-2.6,0.0),(44,7.4,0.08),M['road'])
box('sidewalk',(0,1.7,0.05),(44,1.6,0.16),M['walk'])
for x in range(-20,21,4):
    box('dash',(x,-2.6,0.05),(1.7,0.16,0.02),M['line'])
for (x,y,s) in [(-4.5,-4.2,1.5),(3.8,-1.2,1.1),(7.5,-4.6,1.8)]:
    p = cyl('puddle',(x,y,0.045),s,0.012,M['puddle'],verts=28); p.scale.y = 0.55
# stars + moon
for i in range(140):
    sph('star',(random.uniform(-26,26),random.uniform(18,30),random.uniform(9,26)),
        (0.05,0.05,0.05),M['star'],seg=8)
sph('moon',(-11,26,19),(1.5,0.5,1.5),M['moon'])

# ---------- houses ----------
def parol(x,y,z,scale,col):
    m = mat('parol'+str(col),col,0.5,emit=col,emit_s=1.5)
    # 5-point star, flat, facing -Y
    verts=[]; 
    for i in range(10):
        r = 0.42*scale if i%2==0 else 0.18*scale
        a = math.pi/2 + i*math.pi/5
        verts.append((r*math.cos(a),0,r*math.sin(a)))
    me=bpy.data.meshes.new('parol'); me.from_pydata(verts,[],[tuple(range(10))]); me.update()
    o=bpy.data.objects.new('parol',me); o.location=(x,y,z); link(o,m)
    o.modifiers.new('sol','SOLIDIFY').thickness=0.05*scale
    sph('parolcore',(x,y-0.04,z),(0.11*scale,)*3,mat('parolcore',(1,0.85,0.4),0.4,emit=(1,0.8,0.3),emit_s=2.2),seg=12)
    for dx in (-0.22,0,0.22):
        box('paroltail',(x+dx*scale,y,z-0.55*scale),(0.07*scale,0.02,0.5*scale),m)
    return o

def window(x,y,z,w=0.62,h=0.85,cool=False,curtain=None):
    box('winframe',(x,y,z),(w+0.1,0.07,h+0.1),M['frame'])
    box('winglass',(x,y-0.03,z),(w,0.05,h),M['wincool'] if cool else M['winwarm'])
    box('winbarv',(x,y-0.07,z),(0.045,0.03,h),M['frame'])
    box('winbarh',(x,y-0.07,z),(w,0.03,0.045),M['frame'])
    if curtain:
        box('curtain',(x-w*0.28,y-0.06,z+h*0.18),(w*0.4,0.03,h*0.62),C(curtain))

def house(x,y,w,h,col,roofcol,roofh=1.1,parolcol=None,cool=False):
    d=3.2
    box('house',(x,y,h/2),(w,d,h),C(col),bevel=0.03)
    prism_roof('roof',(x,y,h),w+0.7,d+0.7,roofh,C(roofcol))
    box('ridge',(x,y,h+roofh+0.03),(w+0.75,0.16,0.09),C(roofcol))
    fy = y-d/2
    window(x-w*0.27,fy-0.02,h*0.62,cool=cool,curtain=(0.75,0.25,0.3))
    window(x+w*0.27,fy-0.02,h*0.62,cool=not cool)
    box('door',(x,fy-0.04,0.85),(0.72,0.08,1.7),M['door'])
    sph('knob',(x+0.24,fy-0.11,0.85),(0.045,)*3,mat('brass',(0.8,0.6,0.2),0.35,metal=0.8),seg=10)
    box('step',(x,fy-0.35,0.09),(1.1,0.6,0.18),M['walk'])
    # wall lamp
    sph('lamp',(x+0.62,fy-0.16,1.95),(0.09,)*3,mat('lampg',(1,0.75,0.4),0.4,emit=(1,0.7,0.3),emit_s=3),seg=12)
    if parolcol: parol(x-w*0.27,fy-0.28,h*0.62+0.95,1.0,parolcol)
    # plants / paso
    for dx in (-w/2+0.3, w/2-0.3):
        cyl('paso',(x+dx,fy-0.35,0.22),0.2,0.44,C((0.55,0.25,0.12)),verts=14)
        sph('plant',(x+dx,fy-0.35,0.62),(0.34,0.3,0.34),C((0.06,0.3,0.1)),seg=14)

house(-9.2,7.5,4.2,3.4,(0.72,0.55,0.32),(0.45,0.16,0.1),parolcol=(1,0.75,0.2))
house(-5.6,8.6,3.6,4.3,(0.35,0.55,0.62),(0.16,0.2,0.35),roofh=1.3,parolcol=(0.3,0.9,0.5),cool=True)
house(4.6,8.4,3.8,4.0,(0.68,0.42,0.5),(0.3,0.12,0.22),roofh=1.25,parolcol=(1,0.35,0.45))
house(8.6,7.4,4.4,3.2,(0.5,0.62,0.38),(0.2,0.32,0.16),parolcol=(0.4,0.6,1))
house(0.4,10.5,4.6,5.0,(0.78,0.68,0.5),(0.5,0.2,0.12),roofh=1.5,parolcol=(1,0.85,0.3))
# second row silhouettes
for (x,h,col) in [(-13,5.5,(0.2,0.24,0.4)),(12.5,6,(0.24,0.2,0.38)),(-2,7,(0.18,0.22,0.42)),(7,6.4,(0.22,0.26,0.4))]:
    box('farhouse',(x,15,h/2),(5,3.5,h),C(col))
    prism_roof('farroof',(x,15,h),5.6,4.1,1.4,C((0.1,0.1,0.2)))
    for i in range(3):
        window(x-1.4+i*1.4,13.2,h*0.55,0.55,0.75,cool=(i==1))

# ---------- sari-sari store (hero, left-center) ----------
SX, SY = -1.5, 4.6
box('store',(SX,SY,1.7),(4.6,3.0,3.4),C((0.85,0.72,0.45)),bevel=0.03)
prism_roof('storeroof',(SX,SY,3.4),5.3,3.7,1.15,C((0.62,0.18,0.1)))
box('awning',(SX,SY-2.0,2.62),(4.9,1.5,0.08),C((0.1,0.45,0.4)),rot=(math.radians(-14),0,0))
for i in range(7):
    box('awningstripe',(SX-2.1+i*0.7,SY-2.02,2.64),(0.34,1.52,0.09),C((0.92,0.88,0.75)),rot=(math.radians(-14),0,0))
# sign board + text
box('signboard',(SX,SY-1.62,3.18),(4.3,0.1,0.72),C((0.08,0.16,0.3)))
text_obj('sign','@kwentonijeng',(SX,SY-1.72,3.18),0.46,mat('signtxt',(1,0.85,0.35),0.4,emit=(1,0.8,0.3),emit_s=0.45))
text_obj('sign2','SARI-SARI STORE',(SX,SY-1.7,2.78),0.17,mat('signtxt2',(1,1,1),0.4,emit=(1,1,1),emit_s=1.0))
# open front: counter + shelves of paninda
box('counter',(SX,SY-1.85,0.55),(4.2,0.7,1.1),M['wood2'],bevel=0.02)
box('countertop',(SX,SY-1.85,1.14),(4.4,0.85,0.08),M['wood'])
box('shelfback',(SX,SY-1.45,1.85),(4.2,0.12,1.5),C((0.72,0.55,0.34)))
paninda_cols=[(0.85,0.2,0.15),(0.95,0.6,0.1),(0.15,0.55,0.85),(0.2,0.75,0.3),(0.9,0.85,0.2),(0.7,0.3,0.8),(0.95,0.4,0.6)]
for shelf in range(3):
    z=1.32+shelf*0.48
    box('shelf',(SX,SY-1.62,z-0.16),(4.1,0.34,0.05),M['wood'])
    for i in range(13):
        x=SX-1.9+i*0.32; col=paninda_cols[(i+shelf*3)%len(paninda_cols)]
        if (i+shelf)%3==0:
            cyl('lata',(x,SY-1.62,z+0.02),0.09,0.3,C(col),verts=12)
        elif (i+shelf)%3==1:
            box('kahon',(x,SY-1.62,z+0.02),(0.2,0.2,0.32),C(col))
        else:
            cyl('bote',(x,SY-1.62,z+0.05),0.07,0.38,C(col),verts=10)
            cyl('takip',(x,SY-1.62,z+0.27),0.045,0.07,M['white'],verts=10)
# hanging sachet strips
for i in range(6):
    x=SX-1.75+i*0.7
    for j in range(4):
        box('sachet',(x,SY-2.25,2.35-j*0.24),(0.3,0.02,0.2),C(paninda_cols[(i+j)%len(paninda_cols)]))
# crates + bottles beside store
for i,(dx,dz) in enumerate([(2.7,0.3),(2.7,0.92),(3.35,0.3)]):
    box('crate',(SX+dx,SY-1.7,dz),(0.58,0.58,0.58),C((0.15,0.4,0.75) if i%2 else (0.8,0.25,0.15)),bevel=0.02)
parol(SX+1.9,SY-1.85,3.0,1.15,(1,0.45,0.15))
parol(SX-1.95,SY-1.85,2.95,0.9,(0.35,0.85,1))

# ---------- poles + spaghetti wires + string lights ----------
pole_tops=[]
for x in (-8.5, 0.8, 9.0):
    cyl('pole',(x,2.6,3.4),0.11,6.8,M['pole'],verts=12)
    box('crossarm',(x,2.6,6.35),(1.7,0.1,0.12),M['pole'])
    cyl('transformer',(x+0.45,2.6,5.7),0.32,0.85,C((0.35,0.38,0.42)),verts=14)
    pole_tops.append((x,2.6,6.45))
for i in range(len(pole_tops)-1):
    for off in (-0.7,-0.25,0.25,0.7):
        a=(pole_tops[i][0]+off,pole_tops[i][1],pole_tops[i][2]-abs(off)*0.2)
        b=(pole_tops[i+1][0]+off,pole_tops[i+1][1],pole_tops[i+1][2]-abs(off)*0.2)
        curve_wire('wire',sag_pts(a,b,0.75),M['wire'],0.014)
for (a,b) in [((-8.5,2.6,6.2),(-9.2,6,3.6)),((0.8,2.6,6.2),(0.4,8.8,5.2)),((9,2.6,6.2),(8.6,6,3.4)),((0.8,2.6,6.0),(SX+1,3.4,3.6))]:
    curve_wire('dropwire',sag_pts(a,b,0.45),M['wire'],0.012)

bulb_cols=[(1,0.75,0.25),(1,0.35,0.4),(0.35,0.85,1),(0.45,1,0.55),(1,0.55,0.95)]
def string_lights(a,b,sag=0.55,n=16):
    pts=sag_pts(a,b,sag,40)
    curve_wire('stringwire',pts,M['wire'],0.008)
    for i in range(n):
        t=(i+0.5)/n; idx=min(40,int(t*40)); p=pts[idx]
        col=bulb_cols[i%len(bulb_cols)]
        sph('bulb',(p[0],p[1],p[2]-0.09),(0.055,)*3,
            mat('bulb'+str(col),col,0.4,emit=col,emit_s=3.2),seg=10)
string_lights((-8.5,2.2,5.4),(0.8,2.2,5.4))
string_lights((0.8,2.2,5.4),(9.0,2.2,5.4))
string_lights((SX-2.3,SY-2.4,2.9),(SX+2.3,SY-2.4,2.9),0.35,13)

# ---------- media noche table ----------
TX,TY=0.65,-0.55
box('tabletop',(TX,TY,0.78),(2.3,1.05,0.09),C((0.9,0.85,0.78)),bevel=0.02)
box('tablecloth',(TX,TY,0.72),(2.42,1.16,0.05),C((0.75,0.18,0.22)))
for dx in (-1.0,1.0):
    for dy in (-0.42,0.42):
        cyl('tableleg',(TX+dx,TY+dy,0.37),0.045,0.74,M['wood'],verts=10)
cyl('bilao',(TX-0.62,TY,0.86),0.44,0.045,C((0.78,0.62,0.35)),verts=24)
fruit_cols=[(0.95,0.5,0.08),(0.85,0.15,0.18),(0.55,0.8,0.25),(0.95,0.8,0.2),(0.45,0.2,0.65)]
for i in range(9):
    a=i/9*math.tau; r=0.24 if i<8 else 0
    sph('prutas',(TX-0.62+r*math.cos(a),TY+r*math.sin(a),0.97 if i<8 else 1.1),(0.115,)*3,C(fruit_cols[i%5]),seg=16)
sph('ham',(TX+0.45,TY-0.18,0.95),(0.34,0.24,0.2),C((0.72,0.3,0.22)),seg=18)
cyl('queso',(TX+0.82,TY+0.28,0.92),0.19,0.13,C((0.98,0.78,0.25)),verts=20)
for i in range(3):
    cyl('baso',(TX+0.05+i*0.28,TY+0.36,0.93),0.055,0.17,C((0.85,0.9,0.95)),verts=12)
parol(TX-1.35,TY+0.1,1.9,0.62,(1,0.8,0.25))

# ---------- cast cameo (new playbook style: hair, skin, long sleeves) ----------
def person(x,y,h,skin,shirt,pants,hair_col,hair='short',arm_raise=0.0,name='p'):
    g=bpy.data.objects.new(name,None); g.location=(x,y,0); link(g)
    parts=[]
    def add(o): o.parent=g; parts.append(o); return o
    leg_h=h*0.42
    for s in (-1,1):
        add(cyl('leg',(x+s*h*0.09,y,leg_h/2),h*0.062,leg_h,C(pants),verts=14))
        add(box('shoe',(x+s*h*0.09,y-h*0.05,0.05),(h*0.11,h*0.2,0.1),C((0.9,0.9,0.88)),bevel=0.03))
    torso=add(sph('torso',(x,y,leg_h+h*0.21),(h*0.21,h*0.15,h*0.24),C(shirt),seg=22))
    add(cyl('neck',(x,y,leg_h+h*0.44),h*0.05,h*0.08,C(skin),verts=12))
    head=add(sph('head',(x,y,leg_h+h*0.58),(h*0.155,h*0.145,h*0.165),C(skin),seg=26))
    hz=leg_h+h*0.58
    if hair=='bun':
        add(sph('hair',(x,y+h*0.03,hz+h*0.07),(h*0.16,h*0.15,h*0.13),C(hair_col),seg=22))
        add(sph('bun',(x,y+h*0.13,hz+h*0.14),(h*0.075,)*3,C(hair_col),seg=14))
    elif hair=='long':
        add(sph('hair',(x,y+h*0.045,hz+h*0.05),(h*0.165,h*0.15,h*0.16),C(hair_col),seg=22))
        add(box('hairback',(x,y+h*0.13,hz-h*0.16),(h*0.3,h*0.09,h*0.42),C(hair_col),bevel=0.05))
    else:
        add(sph('hair',(x,y+h*0.025,hz+h*0.075),(h*0.16,h*0.15,h*0.115),C(hair_col),seg=22))
    for s in (-1,1):
        add(sph('eye',(x+s*h*0.055,y-h*0.135,hz+h*0.01),(h*0.018,)*3,M['black'],seg=10))
        add(sph('cheek',(x+s*h*0.095,y-h*0.125,hz-h*0.045),(h*0.03,h*0.015,h*0.022),
                C((0.95,0.55,0.45)),seg=10))
    add(sph('nose',(x,y-h*0.148,hz-h*0.03),(h*0.02,)*3,C(skin),seg=10))
    add(box('mouth',(x,y-h*0.14,hz-h*0.085),(h*0.055,0.015,h*0.016),C((0.45,0.15,0.12))))
    for s in (-1,1):
        raise_amt = arm_raise if s==1 else 0.25
        sh=(x+s*h*0.2,y,leg_h+h*0.38)
        hand=(x+s*h*(0.3+0.08*raise_amt),y-h*0.06,leg_h+h*(0.16+0.42*raise_amt))
        mid=tuple((sh[i]+hand[i])/2 for i in range(3))
        d=Vector(hand)-Vector(sh); length=d.length
        arm=add(cyl('sleeve',mid,h*0.055,length,C(shirt),verts=14))
        arm.rotation_mode='QUATERNION'
        arm.rotation_quaternion=Vector((0,0,1)).rotation_difference(d.normalized())
        add(sph('hand',hand,(h*0.05,)*3,C(skin),seg=12))
        if name=='miko' and s==1:
            tor=add(cone('torotot',(hand[0]+0.16,hand[1]-0.1,hand[2]+0.22),0.16,0.035,0.55,
                         C((0.95,0.45,0.1)),rot=(math.radians(38),0,math.radians(-32)),verts=18))
    return g

SKIN1=(0.62,0.42,0.28); SKIN2=(0.72,0.5,0.34); SKIN3=(0.55,0.36,0.23)
person(1.7,0.3,1.18,SKIN2,(0.12,0.55,0.25),(0.16,0.2,0.45),(0.08,0.05,0.04),'short',1.0,'miko')
person(2.55,0.5,1.55,SKIN1,(0.9,0.45,0.55),(0.35,0.2,0.4),(0.1,0.06,0.05),'bun',0.75,'nanay')
person(0.95,0.6,1.5,SKIN2,(0.2,0.45,0.85),(0.2,0.25,0.5),(0.07,0.05,0.04),'long',0.85,'ate')
person(3.35,0.65,1.68,SKIN3,(0.92,0.5,0.12),(0.25,0.22,0.2),(0.12,0.09,0.07),'short',0.6,'tatay')

# dog with collar, correct scale
DX,DY=-0.55,-0.3; dogm=C((0.72,0.55,0.35))
sph('dogbody',(DX,DY,0.42),(0.42,0.2,0.22),dogm,seg=20)
sph('doghead',(DX-0.48,DY-0.05,0.62),(0.2,0.17,0.18),dogm,seg=20)
sph('dogsnout',(DX-0.66,DY-0.08,0.55),(0.13,0.1,0.09),C((0.85,0.7,0.5)),seg=14)
sph('dognose',(DX-0.78,DY-0.08,0.58),(0.045,)*3,M['black'],seg=10)
for s in (-1,1):
    cone('dogear',(DX-0.42,DY+s*0.12,0.82),0.08,0.01,0.22,C((0.5,0.35,0.2)),rot=(s*0.35,0.2,0),verts=12)
    sph('dogeye',(DX-0.6,DY+s*0.1,0.68),(0.028,)*3,M['black'],seg=10)
    for lx in (-0.28,0.3):
        cyl('dogleg',(DX+lx,DY+s*0.12,0.17),0.055,0.34,dogm,verts=12)
cyl('dogtail',(DX+0.52,DY,0.62),0.045,0.42,dogm,rot=(0,math.radians(-50),0),verts=10)
bpy.ops.mesh.primitive_torus_add(major_radius=0.17,minor_radius=0.035,location=(DX-0.36,DY-0.03,0.58),
                                 rotation=(0,math.radians(78),0))
collar=bpy.context.object; collar.name='collar'; collar.data.materials.append(C((0.85,0.15,0.18)))
sph('dogtag',(DX-0.44,DY-0.16,0.44),(0.04,0.015,0.05),mat('tag',(0.9,0.75,0.3),0.3,metal=0.85),seg=10)

# trees
for (x,y,s) in [(-7.2,3.4,1.0),(7.6,3.2,1.15),(-11,5,1.3),(11.2,5.2,1.25)]:
    cyl('trunk',(x,y,1.1*s),0.14*s,2.2*s,C((0.25,0.16,0.1)),verts=12)
    for (dx,dy,dz,r) in [(0,0,2.9,1.25),(-0.7,0.2,2.4,0.9),(0.7,-0.1,2.5,0.95),(0.1,0.3,3.5,0.85)]:
        sph('canopy',(x+dx*s,y+dy*s,dz*s),(r*s,r*s*0.85,r*s*0.8),C((0.05,0.22,0.09)),seg=16)

# ---------- lights ----------
def light(name,typ,loc,energy,color,rot=(0,0,0),size=1.0):
    ld=bpy.data.lights.new(name,typ); ld.energy=energy; ld.color=color
    if typ=='AREA': ld.shape='DISK'; ld.size=size
    if typ=='SUN': ld.angle=0.4
    o=bpy.data.objects.new(name,ld); o.location=loc; o.rotation_euler=rot
    return link(o)
light('moonlight','SUN',(0,0,20),0.55,(0.55,0.68,1.0),rot=(math.radians(38),0,math.radians(-25)))
light('storewarm','POINT',(SX,SY-3.4,3.0),170,(1,0.62,0.3))
light('streetwarm','POINT',(4.2,-1.5,4.6),180,(1,0.7,0.38))
light('fill','AREA',(0,-13,7),1500,(0.55,0.65,1.0),rot=(math.radians(72),0,0),size=9)
# street lamp
cyl('lampost',(6.6,1.9,2.5),0.07,5.0,C((0.2,0.22,0.26)),verts=12)
box('lamparm',(6.25,1.55,5.0),(0.8,0.7,0.09),C((0.2,0.22,0.26)))
sph('lampbulb',(6.0,1.3,4.92),(0.13,)*3,mat('streetbulb',(1,0.8,0.45),0.4,emit=(1,0.75,0.35),emit_s=4),seg=14)
light('streetlamp','POINT',(6.0,1.3,4.85),220,(1,0.72,0.35))

# ---------- fireworks ----------
def burst_mesh(name, center, radius, color, n=170, seed=1, streak=0.34, thick=0.028):
    rnd=random.Random(seed)
    verts=[]; faces=[]
    for i in range(n):
        # direction biased to a shell, some inner
        u=rnd.uniform(-1,1); th=rnd.uniform(0,math.tau)
        rxy=math.sqrt(max(0,1-u*u))
        d=Vector((rxy*math.cos(th),rxy*math.sin(th)*0.55,u))
        dist=radius*rnd.uniform(0.62,1.0)
        tip=d*dist; base=d*(dist-streak*rnd.uniform(0.7,1.3))
        # perpendicular frame
        up=Vector((0,0,1)) if abs(d.z)<0.9 else Vector((1,0,0))
        p1=d.cross(up).normalized()*thick; p2=d.cross(p1).normalized()*thick
        idx=len(verts)
        for p in (base+p1,base-p1,base+p2,base-p2):
            verts.append(tuple(p))
        verts.append(tuple(tip))
        for a,b in [(0,1),(1,2),(2,3),(3,0)]:
            faces.append((idx+a,idx+b,idx+4))
    me=bpy.data.meshes.new(name); me.from_pydata(verts,[],faces); me.update()
    m=bpy.data.materials.new(name+'mat'); m.use_nodes=True
    bs=m.node_tree.nodes["Principled BSDF"]
    bs.inputs["Base Color"].default_value=(*color,1)
    bs.inputs["Emission Color"].default_value=(*color,1)
    bs.inputs["Emission Strength"].default_value=0
    bs.inputs["Alpha"].default_value=1
    m.surface_render_method='DITHERED'
    o=bpy.data.objects.new(name,me); o.location=center
    link(o,m)
    core=sph(name+'core',center,(0.22,0.22,0.22),
             mat(name+'core',color,0.4,emit=color,emit_s=0),seg=16)
    glow=light(name+'light','POINT',center,0,color)
    return o,core,glow,m

def key(obj, frame, scale=None, loc=None, hide=None):
    if scale is not None:
        obj.scale=scale; obj.keyframe_insert('scale',frame=frame)
    if loc is not None:
        obj.location=loc; obj.keyframe_insert('location',frame=frame)
    if hide is not None:
        obj.hide_render=hide; obj.keyframe_insert('hide_render',frame=frame)
        obj.hide_viewport=hide

def anim_burst(parts, t0, t_peak, t_end, max_scale=1.0, fade_to=0.0, drop=0.55):
    o,core,glow,m=parts
    bs=m.node_tree.nodes["Principled BSDF"]
    emit=bs.inputs["Emission Strength"]; alpha=bs.inputs["Alpha"]
    corem=core.data.materials[0].node_tree.nodes["Principled BSDF"].inputs["Emission Strength"]
    F=lambda t:int(round(t*FPS))+1
    center=tuple(o.location)
    key(o,F(max(0,t0-0.05)),scale=(0.03,)*3,hide=True)
    key(o,F(t0),scale=(0.12,)*3,hide=False)
    key(o,F(t_peak),scale=(max_scale,)*3)
    key(o,F(t_end),scale=(max_scale*1.22,)*3,loc=(center[0],center[1],center[2]-drop))
    key(o,F(t_end+0.05),hide=True)
    CB=0.20
    key(core,F(max(0,t0-0.05)),scale=(CB*0.1,)*3,hide=True)
    key(core,F(t0),scale=(CB*1.6,)*3,hide=False)
    key(core,F(t_peak),scale=(CB,)*3)
    key(core,F(t_end),scale=(CB*0.35,)*3,loc=(center[0],center[1],center[2]-drop))
    key(core,F(t_end+0.05),hide=True)
    for fr,val in [(F(t0),7.0),(F(t_peak),5.2),(F(t_end),fade_to)]:
        emit.default_value=val; emit.keyframe_insert('default_value',frame=fr)
        corem.default_value=val*1.4; corem.keyframe_insert('default_value',frame=fr)
    for fr,val in [(F(t0),1.0),(F(t_peak),1.0),(F(t_end),0.0 if fade_to==0 else 0.35)]:
        alpha.default_value=val; alpha.keyframe_insert('default_value',frame=fr)
    for fr,val in [(F(max(0,t0-0.05)),0),(F(t0),2600),(F(t_peak),1500),(F(t_end),0)]:
        glow.data.energy=val; glow.data.keyframe_insert('energy',frame=fr)
    # reset to start state for frame 1 evaluation consistency
    o.scale=(0.03,)*3; core.scale=(0.02,)*3

RED=(1,0.16,0.12); GREEN=(0.2,1,0.35); YEL=(1,0.78,0.12); BLUE=(0.25,0.55,1)
PINK=(1,0.4,0.75); PURPLE=(0.65,0.35,1); CYAN=(0.3,0.9,1); ORANGE=(1,0.5,0.12)
# hook multicolor cluster
anim_burst(burst_mesh('hookR',(-3.4,15,12.6),2.7,RED,150,11),0.35,1.15,4.6)
anim_burst(burst_mesh('hookG',(0.4,16,14.2),3.1,GREEN,160,12),0.55,1.4,4.7)
anim_burst(burst_mesh('hookB',(3.8,15,12.4),2.6,BLUE,150,13),0.75,1.6,4.8)
anim_burst(burst_mesh('hookY',(0.2,15.5,10.6),2.2,YEL,130,14),0.95,1.8,4.9)
# pero: small background bursts while cutaway is hero
anim_burst(burst_mesh('peroP',(-5.5,16,13.5),2.2,PINK,120,21),5.2,6.0,10.8,drop=1.1)
anim_burst(burst_mesh('peroC',(5.6,16,14),2.3,CYAN,120,22),6.4,7.2,11.0,drop=1.1)
# color beats — big single bursts
anim_burst(burst_mesh('sr',(-1.2,15,13.2),3.6,RED,220,31),11.2,12.1,14.3)
anim_burst(burst_mesh('ba',(1.6,15,13.6),3.6,GREEN,220,32),14.4,15.1,15.9)
anim_burst(burst_mesh('na',(-1.4,15,13.4),3.6,YEL,220,33),15.9,16.6,17.2)
# copper blue: rises, then fades pale when too hot (fade_to low, stays visible till 23)
anim_burst(burst_mesh('cu',(0.6,15,13.8),3.8,BLUE,240,34),17.2,18.2,23.0,fade_to=0.25,drop=1.3)
# metal salts finale
for i,(col,x,z) in enumerate([(RED,-4.6,13.8),(GREEN,-1.6,15.2),(YEL,1.6,15.2),(BLUE,4.6,13.8),(PURPLE,0,11.8)]):
    anim_burst(burst_mesh('fin'+str(i),(x,15.5,z),2.9,col,180,41+i),23.3+i*0.18,24.2+i*0.18,27.5)
# payoff / safety / outro ambient bursts
anim_burst(burst_mesh('payO',(-4.8,16,14.4),2.6,ORANGE,150,51),27.6,28.5,32.6,drop=1.2)
anim_burst(burst_mesh('payP',(4.9,16,14.6),2.6,PURPLE,150,52),28.6,29.5,32.8,drop=1.2)
anim_burst(burst_mesh('safeC',(0,17,15.5),2.4,CYAN,130,53),33.0,34.0,37.2,drop=1.0)
anim_burst(burst_mesh('outR',(-3.4,15,12.6),2.7,RED,150,61),37.6,38.5,44.6,drop=1.4)
anim_burst(burst_mesh('outG',(0.4,16,14.2),3.1,GREEN,160,62),37.9,38.8,44.8,drop=1.4)
anim_burst(burst_mesh('outB',(3.8,15,12.4),2.6,BLUE,150,63),38.2,39.1,45.0,drop=1.4)
anim_burst(burst_mesh('outY',(0.2,15.5,10.6),2.2,YEL,130,64),38.5,39.4,45.0,drop=1.4)

# rising shells with trails for color beats
def rising_shell(x,y,z_top,t0,t1,color):
    m=mat('shell'+str(color),color,0.4,emit=color,emit_s=4)
    o=sph('riser',(x,y,3.2),(0.09,0.09,0.16),m,seg=12)
    trail=cyl('trail',(x,y,2.2),0.035,2.0,mat('trail'+str(color),(1,0.8,0.45),0.5,emit=(1,0.72,0.3),emit_s=2.4),verts=10)
    F=lambda t:int(round(t*FPS))+1
    for obj,off in [(o,0),(trail,-1.15)]:
        key(obj,F(max(0,t0-0.05)),hide=True,loc=(x,y,3.2+off))
        key(obj,F(t0),hide=False,loc=(x,y,3.2+off))
        key(obj,F(t1),loc=(x,y,z_top+off))
        key(obj,F(t1+0.04),hide=True)
rising_shell(-1.2,15,13.2,10.55,11.2,RED)
rising_shell(1.6,15,13.6,13.85,14.4,GREEN)
rising_shell(-1.4,15,13.4,15.35,15.9,YEL)
rising_shell(0.6,15,13.8,16.6,17.2,BLUE)

# ---------- cutaway shell (pero beat hero) ----------
shell_grp=bpy.data.objects.new('cutaway',None); shell_grp.location=(0.2,-3.4,4.6); link(shell_grp)
shell_mat=C((0.45,0.09,0.07)); shell_in=C((0.92,0.78,0.55))
halves=[]
for s in (-1,1):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=32,ring_count=20,location=(0.2+s*0.78,-3.2,4.35))
    o=bpy.context.object; o.name='shellhalf'; o.scale=(0.62,0.62,0.78)
    o.data.materials.append(shell_mat)
    # gold band + paper label stripes
    halves.append(o)
    band=cyl('shellband',(0.2+s*0.78,-3.2,4.35),0.64,0.16,C((0.95,0.75,0.25)),verts=32)
    band.scale.y=0.98; halves.append(band)
pellet_cols=[RED,GREEN,YEL,BLUE,PURPLE,ORANGE,PINK,CYAN]
pellets=[]
rnd=random.Random(7)
for i in range(38):
    a=rnd.uniform(0,math.tau); rr=rnd.uniform(0.15,0.8); zz=rnd.uniform(-0.8,0.8)
    col=pellet_cols[i%len(pellet_cols)]
    p=sph('pellet',(0.2+rr*math.cos(a)*1.15,-3.95+rr*math.sin(a)*0.35,4.35+zz*0.85),(0.115,)*3,
          mat('pellet'+str(col),col,0.35,emit=col,emit_s=0.85),seg=16)
    pellets.append(p)
# fuse spark
spark=sph('fuse',(0.2,-3.2,5.45),(0.09,)*3,mat('fuse',(1,0.85,0.4),0.4,emit=(1,0.8,0.3),emit_s=5),seg=12)
F=lambda t:int(round(t*FPS))+1
cut_objs=halves+pellets+[spark]
for o in cut_objs:
    base=tuple(o.location); bs=tuple(o.scale)
    key(o,F(4.45),hide=True,loc=(base[0],base[1],base[2]-1.6),scale=tuple(v*0.6 for v in bs))
    key(o,F(4.9),hide=False,loc=base,scale=bs)
    key(o,F(10.7),loc=(base[0],base[1],base[2]+0.25),scale=tuple(v*1.06 for v in bs))
    key(o,F(11.15),hide=True,loc=(base[0],base[1],base[2]+1.8),scale=tuple(v*0.5 for v in bs))
# halves drift apart
for i,o in enumerate(halves):
    if o.name=='shellhalf':
        s=-1 if i==0 else 1
        key(o,F(6.2),loc=(0.2+s*1.02,-3.2,4.5))
        o.rotation_euler=(0,s*0.5,0); o.keyframe_insert('rotation_euler',frame=F(6.2))

# ---------- camera ----------
cam_data=bpy.data.cameras.new('cam'); cam_data.lens=30
cam=bpy.data.objects.new('cam',cam_data); link(cam); sc.camera=cam
def cam_key(t,loc,look):
    cam.location=loc
    d=Vector(look)-Vector(loc)
    cam.rotation_euler=d.to_track_quat('-Z','Y').to_euler()
    cam.keyframe_insert('location',frame=F(t))
    cam.keyframe_insert('rotation_euler',frame=F(t))
cam_key(0.0,(0.2,-12.8,2.7),(0.2,5,5.9))
cam_key(4.6,(0,-11.8,3.4),(0,5,5.9))
cam_key(5.2,(0.4,-10.5,4.4),(0.2,-1,4.9))     # push to cutaway
cam_key(10.7,(0.2,-9.6,4.7),(0.2,-1,5.0))
cam_key(11.4,(0,-13.8,4.6),(-0.6,8,7.6))      # color beats, tilt up
cam_key(18.4,(0.6,-13.2,4.8),(0.4,8,8.0))
cam_key(23.2,(0,-14.6,4.4),(0,8,7.4))         # finale wide
cam_key(27.6,(0,-14.8,4.0),(0,6,6.2))         # payoff
cam_key(32.8,(-1.5,-15.5,4.2),(0.5,5,5.6))    # safety: farther
cam_key(37.4,(0.2,-12.8,2.7),(0.2,5,5.9))         # outro = shot 1 framing (loop)
cam_key(45.0,(0.2,-12.8,2.7),(0.2,5,5.9))

# ---------- compositor glare ----------
sc.use_nodes=True
nt=sc.node_tree
for n in list(nt.nodes): nt.nodes.remove(n)
rl=nt.nodes.new('CompositorNodeRLayers')
gl=nt.nodes.new('CompositorNodeGlare')
try:
    gl.glare_type='BLOOM'; gl.quality='MEDIUM'; gl.threshold=0.55; gl.size=7
except Exception as e:
    print('glare setup note:',e)
comp=nt.nodes.new('CompositorNodeComposite')
nt.links.new(rl.outputs['Image'],gl.inputs['Image'])
nt.links.new(gl.outputs['Image'],comp.inputs['Image'])

# ---------- render ----------
sc.render.image_settings.file_format='PNG'
import time
if '--frames' in argv:
    times=[float(x) for x in opt('--frames','2').split(',')]
    for t in times:
        sc.frame_set(F(t))
        sc.render.filepath=os.path.join(OUT,f'frame_{t:05.1f}.png')
        t_start=time.time(); bpy.ops.render.render(write_still=True)
        print(f'RENDERED t={t} frame={F(t)} secs={time.time()-t_start:.1f}',flush=True)
elif '--range' in argv:
    i=argv.index('--range'); a,b=int(argv[i+1]),int(argv[i+2])
    for fr in range(a,b+1):
        sc.frame_set(fr)
        sc.render.filepath=os.path.join(OUT,f'f_{fr:05d}.png')
        t_start=time.time(); bpy.ops.render.render(write_still=True)
        print(f'RENDERED frame={fr} secs={time.time()-t_start:.1f}',flush=True)
print('SCENE_DONE objects=',len(bpy.data.objects))
