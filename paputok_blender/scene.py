# Bakit Iba-iba ang Kulay ng Paputok? — Blender scene v3 slow-mo (own design)
# v3: +11s slow-mo burst-explanation beat 11-22s (boss 2026-12-29), total 56s
# Textured semi-realistic barangay. Boss fix round: realistic models + textures.
# Usage: blender -b --python scene.py -- --frames 2,8.5 --out qa --res 540x960 --samples 12
import bpy, math, random, os, sys, time
from mathutils import Vector

argv = sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else []
def opt(name, default):
    return argv[argv.index(name)+1] if name in argv else default
OUT = os.path.abspath(opt("--out", "qa_out")); os.makedirs(OUT, exist_ok=True)
RES = opt("--res", "540x960"); W,H = [int(x) for x in RES.split("x")]
SAMPLES = int(opt("--samples", "12"))
FPS = 30; DUR = 56.0  # was 45; +11 slow-mo beat
random.seed(20261229)

bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
for _eng in ('BLENDER_EEVEE', 'BLENDER_EEVEE_NEXT'):  # 5.x id, 4.x fallback
    try:
        sc.render.engine = _eng
        break
    except TypeError:
        pass
sc.eevee.taa_render_samples = SAMPLES
sc.eevee.use_shadows = True
sc.eevee.shadow_ray_count = 1
sc.eevee.shadow_step_count = 4
try:
    sc.eevee.use_gtao = False; sc.eevee.gtao_distance = 0.4; sc.eevee.gtao_quality = 0.25
except Exception as e: print('gtao note', e)
sc.render.resolution_x, sc.render.resolution_y = W, H
sc.render.resolution_percentage = 100
sc.render.fps = FPS
sc.frame_start, sc.frame_end = 1, int(DUR*FPS)
sc.view_settings.view_transform = 'AgX'
try: sc.view_settings.look = 'Medium Contrast'
except Exception: pass
sc.view_settings.exposure = 0.12
world = bpy.data.worlds.new("W"); sc.world = world
world.use_nodes = True
bg = world.node_tree.nodes["Background"]
bg.inputs[0].default_value = (0.004, 0.008, 0.03, 1); bg.inputs[1].default_value = 0.75

# ---------------- procedural textured materials ----------------
MATS = {}
def _mixcol(nodes, links, fac_out, c1, c2):
    mix = nodes.new('ShaderNodeMix'); mix.data_type = 'RGBA'; mix.blend_type = 'MIX'
    mix.inputs[6].default_value = (*c1, 1); mix.inputs[7].default_value = (*c2, 1)
    links.new(fac_out, mix.inputs[0])
    return mix.outputs[2]

def texmat(name, base, accent, kind='noise', scale=5.0, rough=0.85, bump=0.35,
           emit=None, emit_s=0.0, metal=0.0, alpha=1.0, detail=5.0):
    """Procedural texture: base/accent variation + bump + roughness variation."""
    if name in MATS: return MATS[name]
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree; nodes, links = nt.nodes, nt.links
    bs = nodes["Principled BSDF"]
    bs.inputs["Roughness"].default_value = rough
    bs.inputs["Metallic"].default_value = metal
    tc = nodes.new('ShaderNodeTexCoord')
    mp = nodes.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (scale, scale, scale)
    links.new(tc.outputs['Object'], mp.inputs['Vector'])
    fac = None; height = None
    if kind == 'brick':
        tx = nodes.new('ShaderNodeTexBrick')
        tx.inputs['Color1'].default_value = (*base, 1)
        tx.inputs['Color2'].default_value = (*accent, 1)
        tx.inputs['Mortar'].default_value = (0.32, 0.3, 0.28, 1)
        tx.inputs['Scale'].default_value = scale
        tx.inputs['Mortar Size'].default_value = 0.035
        tx.inputs['Brick Width'].default_value = 0.42
        tx.inputs['Row Height'].default_value = 0.2
        links.new(mp.outputs['Vector'], tx.inputs['Vector'])
        # weather the bricks with noise
        nz = nodes.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = scale*0.8
        nz.inputs['Detail'].default_value = detail
        links.new(mp.outputs['Vector'], nz.inputs['Vector'])
        mix = nodes.new('ShaderNodeMix'); mix.data_type='RGBA'
        links.new(nz.outputs['Fac'], mix.inputs[0])
        links.new(tx.outputs['Color'], mix.inputs[6])
        dark = tuple(v*0.55 for v in base)
        mix.inputs[7].default_value = (*dark, 1)
        links.new(mix.outputs[2], bs.inputs['Base Color'])
        height = tx.outputs['Fac']
    elif kind in ('wave', 'wood', 'yero', 'fabric', 'hair', 'paper'):
        tx = nodes.new('ShaderNodeTexWave')
        tx.wave_type = 'BANDS'
        try: tx.bands_direction = 'X'
        except Exception: pass
        tx.inputs['Scale'].default_value = scale
        tx.inputs['Distortion'].default_value = 2.2 if kind in ('wood','hair') else 0.4
        tx.inputs['Detail'].default_value = detail
        tx.inputs['Detail Scale'].default_value = 2.0
        links.new(mp.outputs['Vector'], tx.inputs['Vector'])
        ramp = nodes.new('ShaderNodeValToRGB')
        ramp.color_ramp.elements[0].position = 0.25
        ramp.color_ramp.elements[1].position = 0.75
        links.new(tx.outputs['Fac'], ramp.inputs['Fac'])
        col = _mixcol(nodes, links, ramp.outputs['Color'], base, accent)
        links.new(col, bs.inputs['Base Color'])
        height = tx.outputs['Fac']
    elif kind == 'voronoi':
        tx = nodes.new('ShaderNodeTexVoronoi')
        tx.inputs['Scale'].default_value = scale
        links.new(mp.outputs['Vector'], tx.inputs['Vector'])
        ramp = nodes.new('ShaderNodeValToRGB')
        ramp.color_ramp.elements[0].position = 0.02
        ramp.color_ramp.elements[1].position = 0.16
        links.new(tx.outputs['Distance'], ramp.inputs['Fac'])
        col = _mixcol(nodes, links, ramp.outputs['Color'], accent, base)
        links.new(col, bs.inputs['Base Color'])
        height = tx.outputs['Distance']
    else:  # noise / concrete / skin / rust / dirt
        nz = nodes.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = scale
        nz.inputs['Detail'].default_value = detail; nz.inputs['Roughness'].default_value = 0.75
        links.new(mp.outputs['Vector'], nz.inputs['Vector'])
        ramp = nodes.new('ShaderNodeValToRGB')
        ramp.color_ramp.elements[0].position = 0.3
        ramp.color_ramp.elements[1].position = 0.72
        links.new(nz.outputs['Fac'], ramp.inputs['Fac'])
        col = _mixcol(nodes, links, ramp.outputs['Color'], base, accent)
        links.new(col, bs.inputs['Base Color'])
        height = nz.outputs['Fac']
        # roughness variation from same noise
        rr = nodes.new('ShaderNodeMapRange')
        rr.inputs['From Min'].default_value = 0; rr.inputs['From Max'].default_value = 1
        rr.inputs['To Min'].default_value = max(0.05, rough-0.25)
        rr.inputs['To Max'].default_value = min(1.0, rough+0.15)
        links.new(nz.outputs['Fac'], rr.inputs['Value'])
        links.new(rr.outputs['Result'], bs.inputs['Roughness'])
    if height is not None and bump > 0:
        bp = nodes.new('ShaderNodeBump')
        bp.inputs['Strength'].default_value = bump
        bp.inputs['Distance'].default_value = 0.06
        links.new(height, bp.inputs['Height'])
        links.new(bp.outputs['Normal'], bs.inputs['Normal'])
    if emit is not None:
        bs.inputs["Emission Color"].default_value = (*emit, 1)
        bs.inputs["Emission Strength"].default_value = emit_s
    if alpha < 1:
        bs.inputs["Alpha"].default_value = alpha
        m.surface_render_method = 'DITHERED'
    MATS[name] = m; return m

def flat(name, color, rough=0.7, emit=None, emit_s=0.0, metal=0.0, alpha=1.0):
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

def C(rgb, kind='noise', scale=7.0, rough=0.85):
    accent = tuple(max(0, v*0.42) for v in rgb)
    return texmat('t'+str(rgb)+kind+str(scale), rgb, accent, kind, scale, rough, bump=0.3)

# ---------------- geometry helpers ----------------
def link(o, material=None):
    bpy.context.collection.objects.link(o)
    if material and hasattr(o.data, 'materials'): o.data.materials.append(material)
    return o

_SHARED={}
def _unit_cube():
    if 'cube' not in _SHARED:
        v=[(-.5,-.5,-.5),(.5,-.5,-.5),(.5,.5,-.5),(-.5,.5,-.5),
           (-.5,-.5,.5),(.5,-.5,.5),(.5,.5,.5),(-.5,.5,.5)]
        f=[(0,1,2,3),(4,7,6,5),(0,4,5,1),(1,5,6,2),(2,6,7,3),(3,7,4,0)]
        me=bpy.data.meshes.new('unitcube'); me.from_pydata(v,[],f); me.update()
        _SHARED['cube']=me
    return _SHARED['cube']
def _prim(kind,verts=20):
    key=(kind,verts)
    if key in _SHARED: return _SHARED[key]
    if kind=='cyl': bpy.ops.mesh.primitive_cylinder_add(vertices=verts,radius=1,depth=1)
    elif kind=='cone': bpy.ops.mesh.primitive_cone_add(vertices=verts,radius1=1,radius2=0.4,depth=1)
    elif kind=='sph': bpy.ops.mesh.primitive_uv_sphere_add(segments=24,ring_count=14,radius=1)
    elif kind=='torus': bpy.ops.mesh.primitive_torus_add(major_radius=1,minor_radius=0.12,major_segments=28,minor_segments=10)
    o=bpy.context.object; me=o.data
    me.polygons.foreach_set('use_smooth',[True]*len(me.polygons))
    bpy.data.objects.remove(o)
    _SHARED[key]=me; return me
def _obj(name,me,loc,scale,material,rot=(0,0,0)):
    o=bpy.data.objects.new(name,me); o.location=loc; o.scale=scale; o.rotation_euler=rot
    bpy.context.collection.objects.link(o)
    if material:
        if o.material_slots: o.material_slots[0].material=material
        else: o.data=o.data.copy(); o.data.materials.append(material)
    return o
def box(name, loc, scale, material, rot=(0,0,0), bevel=0.0):
    o=_obj(name,_unit_cube(),loc,tuple(scale),material,rot)
    return o
def cyl(name, loc, radius, depth, material, rot=(0,0,0), verts=20):
    return _obj(name,_prim('cyl',min(verts,20)),loc,(radius,radius,depth),material,rot)
def cone(name, loc, r1, r2, depth, material, rot=(0,0,0), verts=18):
    # shared cone has r2/r1=0.4; approximate taper via z-scale only
    return _obj(name,_prim('cone',min(verts,18)),loc,(r1,r1,depth),material,rot)
def sph(name, loc, scale, material, seg=24):
    return _obj(name,_prim('sph'),loc,tuple(scale),material)
def torus(name, loc, major, minor, material, rot=(0,0,0)):
    k=minor/0.12
    return _obj(name,_prim('torus'),loc,(major,major,k),material,rot)
def tube(name, a, b, radius, material, verts=12):
    a,b=Vector(a),Vector(b); d=b-a
    o=cyl(name,tuple((a+b)/2),radius,d.length,material,verts=verts)
    o.rotation_mode='QUATERNION'
    o.rotation_quaternion=Vector((0,0,1)).rotation_difference(d.normalized())
    return o

def curve_wire(name, pts, material, bevel=0.012):
    cu = bpy.data.curves.new(name, 'CURVE'); cu.dimensions = '3D'
    cu.bevel_depth = bevel; cu.bevel_resolution = 2
    sp = cu.splines.new('POLY'); sp.points.add(len(pts)-1)
    for p, co in zip(sp.points, pts): p.co = (*co, 1)
    o = bpy.data.objects.new(name, cu)
    return link(o, material)

def sag_pts(a, b, sag=0.5, n=16):
    pts = []
    for i in range(n+1):
        t = i/n
        p = [a[j]+(b[j]-a[j])*t for j in range(3)]
        p[2] -= sag*4*t*(1-t); pts.append(tuple(p))
    return pts

def text_obj(name, body, loc, size, material, rot=(math.radians(90),0,0)):
    cu = bpy.data.curves.new(name, 'FONT'); cu.body = body; cu.size = size
    cu.align_x = 'CENTER'; cu.align_y = 'CENTER'; cu.extrude = 0.014
    cu.bevel_depth = 0.004
    o = bpy.data.objects.new(name, cu); o.location = loc; o.rotation_euler = rot
    return link(o, material)

# palette — richer, darker, textured
M = {
 'asphalt': texmat('asphalt', (0.055,0.058,0.07), (0.16,0.16,0.18), 'voronoi', 9, 0.92, bump=0.5),
 'sidewalk': texmat('sidewalk', (0.3,0.29,0.28), (0.16,0.15,0.15), 'noise', 3.2, 0.95, bump=0.45),
 'curb': texmat('curb', (0.42,0.4,0.36), (0.2,0.19,0.18), 'noise', 4, 0.95, bump=0.4),
 'grass': texmat('grass', (0.035,0.13,0.045), (0.1,0.2,0.05), 'noise', 9, 1.0, bump=0.6),
 'dirt': texmat('dirt', (0.22,0.15,0.09), (0.1,0.07,0.04), 'noise', 6, 1.0, bump=0.6),
 'pole': texmat('pole', (0.23,0.17,0.12), (0.1,0.07,0.05), 'wood', 3, 0.92, bump=0.5),
 'wire': flat('wire', (0.012,0.012,0.016), 0.85),
 'frame': texmat('frame', (0.16,0.1,0.06), (0.07,0.045,0.03), 'wood', 5, 0.85, bump=0.35),
 'winwarm': texmat('winwarm', (1,0.62,0.26), (0.85,0.42,0.14), 'noise', 3, 0.35, bump=0.05,
                   emit=(1,0.52,0.16), emit_s=2.4),
 'wincool': texmat('wincool', (0.62,0.78,1), (0.35,0.5,0.85), 'noise', 3, 0.35, bump=0.05,
                   emit=(0.45,0.65,1), emit_s=1.25),
 'white': texmat('white', (0.9,0.88,0.83), (0.62,0.6,0.55), 'noise', 8, 0.7, bump=0.18),
 'black': flat('black', (0.018,0.018,0.022), 0.75),
 'moon': texmat('moon', (0.94,0.92,0.8), (0.68,0.66,0.56), 'voronoi', 4, 0.65, bump=0.3,
                emit=(0.88,0.86,0.68), emit_s=1.35),
 'star': flat('star', (1,1,1), 0.5, emit=(1,1,1), emit_s=1.8),
 'puddle': flat('puddle', (0.1,0.15,0.28), 0.12, metal=0.65),
 'wood': texmat('wood', (0.36,0.21,0.11), (0.18,0.1,0.05), 'wood', 4.5, 0.85, bump=0.5),
 'wood2': texmat('wood2', (0.5,0.32,0.17), (0.26,0.15,0.08), 'wood', 4.5, 0.85, bump=0.5),
 'metal': texmat('metal', (0.42,0.45,0.5), (0.2,0.22,0.26), 'noise', 7, 0.42, bump=0.25, metal=0.75),
 'rust': texmat('rust', (0.45,0.22,0.1), (0.22,0.1,0.05), 'noise', 8, 0.9, bump=0.6, metal=0.25),
 'brass': flat('brass', (0.82,0.62,0.22), 0.32, metal=0.85),
 'leaf': texmat('leaf', (0.05,0.26,0.09), (0.02,0.12,0.04), 'noise', 10, 0.95, bump=0.55),
 'leaf2': texmat('leaf2', (0.1,0.36,0.12), (0.04,0.18,0.06), 'noise', 10, 0.95, bump=0.55),
}
def concrete(rgb, scale=6.0):
    return texmat('conc'+str(rgb), rgb, tuple(v*0.4 for v in rgb), 'noise', scale, 0.94, bump=0.75)
def hollowblock(rgb):
    return texmat('hb'+str(rgb), rgb, tuple(min(1,v*1.22) for v in rgb), 'brick', 3.2, 0.96, bump=0.65)
def yero(rgb):
    return texmat('yero'+str(rgb), rgb, (0.42,0.2,0.1), 'yero', 15, 0.58, bump=0.55, metal=0.45)
def fabric(rgb):
    return texmat('fab'+str(rgb), rgb, tuple(v*0.68 for v in rgb), 'fabric', 26, 0.92, bump=0.28)
def skinmat(rgb):
    m = texmat('skin'+str(rgb), rgb, tuple(min(1,v*1.14) for v in rgb), 'noise', 14, 0.58, bump=0.1)
    bs = m.node_tree.nodes["Principled BSDF"]
    try:
        bs.inputs["Subsurface Weight"].default_value = 0.35
    except Exception: pass
    return m
def hairmat(rgb):
    return texmat('hair'+str(rgb), rgb, tuple(min(1,v*2.4+0.05) for v in rgb), 'hair', 34, 0.62, bump=0.4)

# ---------------- ground / kalsada ----------------
box('ground',(0,11,-0.09),(64,48,0.12),M['grass'],bevel=0)
box('dirtstrip',(0,2.9,0.0),(46,1.1,0.07),M['dirt'],bevel=0)
box('road',(0,-3.1,-0.01),(46,7.6,0.09),M['asphalt'],bevel=0)
box('sidewalk',(0,1.55,0.06),(46,1.7,0.2),M['sidewalk'],bevel=0.02)
box('curb',(0,0.66,0.07),(46,0.22,0.24),M['curb'],bevel=0.02)
# sidewalk slab seams + cracks
for x in range(-21,22,2):
    box('seam',(x,1.55,0.165),(0.045,1.66,0.012),M['black'],bevel=0)
for i in range(16):
    x=random.uniform(-14,14); y=random.uniform(-6.2,0.2)
    pts=[(x,y,0.045)]
    for j in range(4):
        x+=random.uniform(-0.5,0.9); y+=random.uniform(-0.3,0.3); pts.append((x,y,0.045))
    curve_wire('crack',pts,M['black'],0.018)
for x in range(-20,21,4):
    box('dash',(x,-3.1,0.045),(1.8,0.17,0.018),
        texmat('dashpaint',(0.85,0.78,0.5),(0.45,0.4,0.26),'noise',9,0.85,bump=0.3),bevel=0.005)
# patches + puddles
for (x,y,s) in [(-6,-5,1.6),(5.5,-1.4,1.3),(8.5,-5.2,1.9),(-2.5,-0.6,1.0)]:
    p=cyl('patch',(x,y,0.04),s,0.02,texmat('patch',(0.09,0.09,0.1),(0.03,0.03,0.04),'noise',6,0.95,bump=0.4),verts=22)
    p.scale.y*=0.6
for (x,y,s) in [(-4.6,-4.4,0.95),(3.9,-1.8,0.7),(7.6,-4.7,1.1),(-1.8,-5.6,0.8)]:
    p=cyl('puddle',(x,y,0.05),s,0.014,M['puddle'],verts=30); p.scale.y*=0.52
# grass blades + stones foreground edges
for i in range(28):
    x=random.uniform(-15,15); y=random.choice([random.uniform(2.45,3.3),random.uniform(-7.4,-6.9)])
    hgt=random.uniform(0.14,0.34)
    cone('grassblade',(x,y,hgt/2),0.028,0.001,hgt,M['leaf2'],
         rot=(random.uniform(-0.3,0.3),random.uniform(-0.3,0.3),0),verts=6)
for i in range(18):
    sph('stone',(random.uniform(-14,14),random.uniform(-6.8,2.9),0.05),
        (random.uniform(0.05,0.14),)*3,M['curb'],seg=10)
for i in range(60):
    sph('star',(random.uniform(-28,28),random.uniform(20,34),random.uniform(10,27)),
        (0.05,0.05,0.05),M['star'],seg=8)
sph('moon',(-10.5,27,18.5),(1.45,0.45,1.45),M['moon'],seg=28)

# ---------------- parol / window / plant ----------------
def parol(x,y,z,scale,col):
    m=texmat('parol'+str(col),col,tuple(v*0.6 for v in col),'paper',12,0.55,bump=0.2,emit=col,emit_s=1.35)
    verts=[]
    for i in range(10):
        r=0.44*scale if i%2==0 else 0.19*scale
        a=math.pi/2+i*math.pi/5
        verts.append((r*math.cos(a),0,r*math.sin(a)))
    me=bpy.data.meshes.new('parol'); me.from_pydata(verts,[],[tuple(range(10))]); me.update()
    o=bpy.data.objects.new('parol',me); o.location=(x,y,z); link(o,m)
    o.modifiers.new('sol','SOLIDIFY').thickness=0.055*scale
    # bamboo frame spokes + ring
    for i in range(5):
        a=math.pi/2+i*math.tau/5
        tube('parolspoke',(x,y-0.045,z),(x+0.42*scale*math.cos(a),y-0.045,z+0.42*scale*math.sin(a)),
             0.014*scale,M['wood2'],verts=8)
    torus('parolring',(x,y-0.05,z),0.2*scale,0.016*scale,M['wood2'],rot=(0,0,0))
    sph('parolcore',(x,y-0.06,z),(0.115*scale,)*3,
        flat('parolcore',(1,0.85,0.4),0.4,emit=(1,0.8,0.3),emit_s=2.4),seg=14)
    for dx in (-0.24,0,0.24):
        box('paroltail',(x+dx*scale,y,z-0.58*scale),(0.075*scale,0.018,0.52*scale),m,bevel=0.005)
    return o

def window(x,y,z,w=0.66,h=0.9,cool=False,curtain=None,grille=True,silhouette=False):
    box('winrecess',(x,y+0.03,z),(w+0.2,0.1,h+0.2),M['frame'],bevel=0.02)
    box('winglass',(x,y-0.015,z),(w,0.06,h),M['wincool'] if cool else M['winwarm'],bevel=0.008)
    if silhouette:
        sph('winsilhead',(x+w*0.14,y-0.055,z+h*0.05),(0.11,0.03,0.13),M['black'],seg=14)
        box('winsilbody',(x+w*0.14,y-0.055,z-h*0.28),(0.3,0.03,0.42),M['black'],bevel=0.04)
    if curtain:
        cm=fabric(curtain)
        for s in (-1,1):
            for j in range(3):
                box('curtainfold',(x+s*(w/2-0.07-j*0.055),y-0.055,z+0.02),
                    (0.05,0.035,h*0.92),cm,bevel=0.018)
        cyl('curtainrod',(x,y-0.07,z+h/2+0.07),0.018,w+0.24,M['brass'],
            rot=(0,math.radians(90),0),verts=10)
    # frame mullions
    box('winbarv',(x,y-0.06,z),(0.05,0.035,h),M['frame'],bevel=0.008)
    box('winbarh',(x,y-0.06,z),(w,0.035,0.05),M['frame'],bevel=0.008)
    box('winsill',(x,y-0.09,z-h/2-0.07),(w+0.26,0.2,0.07),M['curb'],bevel=0.02)
    if grille:
        for i in range(3):
            gx=x-w/2+0.07+i*(w-0.14)/2
            cyl('grille',(gx,y-0.1,z),0.013,h-0.04,M['metal'],verts=8)
        cyl('grilleh',(x,y-0.1,z),0.013,w-0.04,M['metal'],rot=(0,math.radians(90),0),verts=8)

def plant(x,y,z,s=1.0,pot=True):
    if pot:
        cone('paso',(x,y,z+0.2*s),0.24*s,0.16*s,0.42*s,
             texmat('clay',(0.58,0.27,0.14),(0.32,0.14,0.07),'noise',7,0.92,bump=0.45),verts=16)
        cyl('pasorim',(x,y,z+0.42*s),0.25*s,0.07*s,
            texmat('clay2',(0.66,0.32,0.17),(0.36,0.16,0.08),'noise',7,0.92,bump=0.45),verts=16)
        cyl('soil',(x,y,z+0.44*s),0.21*s,0.04*s,M['dirt'],verts=16)
    base=z+(0.46*s if pot else 0)
    for i in range(11):
        a=i/11*math.tau; tilt=random.uniform(0.35,0.75)
        tip=(x+math.cos(a)*0.42*s,y+math.sin(a)*0.3*s,base+random.uniform(0.35,0.62)*s)
        tube('stem',(x,y,base),tip,0.016*s,M['leaf'],verts=7)
        lf=sph('leaf',tip,(0.16*s,0.055*s,0.09*s),M['leaf'] if i%2 else M['leaf2'],seg=12)
        lf.rotation_euler=(random.uniform(-0.5,0.5),random.uniform(-0.4,0.4),a)

# ---------------- houses ----------------
def roof_yero(x,y,z,w,d,h,rgb):
    m=yero(rgb)
    slope=math.hypot(d/2+0.45,h); ang=math.atan2(h,d/2+0.45)
    for s in (-1,1):
        cy=y+s*(d/4+0.1); cz=z+h/2+0.03
        panel=box('yero',(x,cy,cz),(w+0.85,slope,0.07),m,rot=(s*ang,0,0),bevel=0.015)
        # corrugation ridges running down the slope
        for i in range(int(w/0.55)+1):
            rx=x-w/2+0.1+i*0.55
            tube('yeroridge',(rx,y+s*0.06,z+h+0.05),(rx,y+s*(d/2+0.48),z-0.02),0.026,m,verts=8)
        # gutter
        cyl('gutter',(x,y+s*(d/2+0.5),z-0.06),0.065,w+0.9,M['rust'],
            rot=(0,math.radians(90),0),verts=12)
    cyl('ridge',(x,y,z+h+0.07),0.09,w+0.9,M['rust'],rot=(0,math.radians(90),0),verts=12)
    # gable triangles (concrete)
    for s in (-1,1):
        verts=[(0,-d/2,0),(0,d/2,0),(0,0,h)]
        me=bpy.data.meshes.new('gable'); me.from_pydata(verts,[],[(0,1,2)]); me.update()
        o=bpy.data.objects.new('gable',me); o.location=(x+s*w/2,y,z)
        link(o,concrete((0.72,0.66,0.56)))
        o.modifiers.new('sol','SOLIDIFY').thickness=0.09

def house(x,y,w,h,col,roofcol,roofh=1.15,parolcol=None,cool=False,fence=True):
    d=3.3; fy=y-d/2
    lower=min(1.25,h*0.38)
    box('hollowblock',(x,y,lower/2),(w,d,lower),hollowblock(tuple(v*0.92 for v in col)),bevel=0.025)
    box('houseupper',(x,y,lower+(h-lower)/2),(w,d,h-lower),concrete(col),bevel=0.025)
    # stain streaks under windows / corners
    stain=texmat('stain',(0.16,0.15,0.13),(0.07,0.07,0.06),'noise',5,0.98,bump=0.3,alpha=0.72)
    for dx in (-w*0.27,w*0.27):
        box('stain',(x+dx,fy-0.012,h*0.42),(0.5,0.015,h*0.4),stain,bevel=0)
    box('cornice',(x,y,h-0.07),(w+0.22,d+0.22,0.14),M['curb'],bevel=0.02)
    roof_yero(x,y,h,w,d,roofh,roofcol)
    window(x-w*0.27,fy,h*0.64,cool=cool,curtain=(0.72,0.24,0.3),silhouette=cool)
    window(x+w*0.27,fy,h*0.64,cool=not cool,curtain=(0.25,0.45,0.7) if cool else None)
    if h>3.9:
        window(x-w*0.27,fy,h*0.3,0.56,0.72,cool=not cool)
        window(x+w*0.27,fy,h*0.3,0.56,0.72,cool=cool,curtain=(0.8,0.65,0.3))
    # paneled door
    box('doorframe',(x,fy-0.03,0.92),(0.86,0.1,1.86),M['frame'],bevel=0.02)
    box('door',(x,fy-0.07,0.92),(0.74,0.07,1.76),
        texmat('doorwood',(0.34,0.16,0.08),(0.17,0.08,0.04),'wood',5,0.82,bump=0.45),bevel=0.015)
    for dz in (0.45,1.05,1.5):
        box('doorpanel',(x,fy-0.115,dz),(0.52,0.025,0.42),M['frame'],bevel=0.02)
    sph('knob',(x+0.26,fy-0.14,0.95),(0.05,)*3,M['brass'],seg=12)
    box('step',(x,fy-0.38,0.09),(1.2,0.65,0.18),M['sidewalk'],bevel=0.03)
    # wall lamp with shade
    cone('lampshade',(x+0.66,fy-0.22,2.08),0.16,0.06,0.16,M['rust'],verts=16)
    sph('lamp',(x+0.66,fy-0.22,1.98),(0.075,)*3,
        flat('lampg',(1,0.76,0.42),0.4,emit=(1,0.7,0.3),emit_s=3.2),seg=12)
    # aircon unit + fan
    if h>3.5:
        ax=x+w*0.27
        box('aircon',(ax,fy-0.24,h*0.64-0.78),(0.72,0.34,0.52),M['metal'],bevel=0.03)
        cyl('acfan',(ax-0.12,fy-0.43,h*0.64-0.78),0.17,0.03,M['black'],
            rot=(math.radians(90),0,0),verts=22)
        torus('acring',(ax-0.12,fy-0.45,h*0.64-0.78),0.17,0.016,M['metal'])
        for i in range(4):
            box('acvent',(ax+0.2,fy-0.42,h*0.64-0.94+i*0.11),(0.2,0.02,0.045),M['black'],bevel=0.005)
    # antenna
    ax=x-w*0.3
    cyl('antenna',(ax,y,h+roofh+0.55),0.02,1.5,M['metal'],verts=8)
    for i,dz in enumerate((0.95,1.2,1.42)):
        cyl('antbar',(ax,y,h+roofh+dz),0.012,0.85-i*0.16,M['metal'],
            rot=(0,math.radians(90),0),verts=8)
    if parolcol: parol(x-w*0.27,fy-0.34,h*0.64+1.0,1.05,parolcol)
    plant(x-w/2+0.32,fy-0.42,0,0.95)
    plant(x+w/2-0.32,fy-0.42,0,1.1)
    if fence:
        fz=0.52
        for i in range(int(w/0.42)+1):
            fx=x-w/2+i*0.42
            if abs(fx-x)<0.55: continue
            box('fencepost',(fx,fy-0.95,fz),(0.055,0.055,1.04),M['metal'],bevel=0.01)
        for dz in (0.32,0.88):
            box('fencerail',(x,fy-0.95,dz),(w,0.045,0.06),M['metal'],bevel=0.01)
        # gate slightly ajar
        gate=box('gate',(x+0.52,fy-1.12,0.52),(0.95,0.04,0.95),
                 texmat('gate',(0.2,0.42,0.5),(0.1,0.2,0.26),'noise',6,0.6,bump=0.3,metal=0.5),
                 rot=(0,0,math.radians(-16)),bevel=0.015)

house(-9.4,7.6,4.3,3.5,(0.74,0.56,0.33),(0.5,0.2,0.13),parolcol=(1,0.75,0.2))
house(-5.7,8.7,3.7,4.5,(0.36,0.56,0.64),(0.2,0.26,0.42),roofh=1.35,parolcol=(0.3,0.9,0.5),cool=True)
house(4.7,8.5,3.9,4.2,(0.7,0.43,0.52),(0.36,0.16,0.26),roofh=1.3,parolcol=(1,0.35,0.45))
house(8.8,7.5,4.5,3.3,(0.52,0.64,0.39),(0.24,0.38,0.19),parolcol=(0.4,0.6,1))
house(0.5,10.8,4.7,5.2,(0.8,0.7,0.52),(0.55,0.24,0.15),roofh=1.55,parolcol=(1,0.85,0.3))
# water tank on a roof
cyl('watertank',(6.9,9.3,5.15),0.55,1.05,
    texmat('tank',(0.15,0.35,0.62),(0.08,0.18,0.34),'noise',6,0.55,bump=0.3),verts=22)
cone('tanklid',(6.9,9.3,5.82),0.58,0.2,0.3,M['metal'],verts=22)
# far row
for (x,h,col) in [(-13.5,5.8,(0.24,0.28,0.44)),(13,6.2,(0.28,0.24,0.42)),
                  (-2.5,7.4,(0.22,0.26,0.46)),(7.5,6.8,(0.26,0.3,0.44))]:
    box('farhouse',(x,15.5,h/2),(5.2,3.6,h),concrete(col,1.6),bevel=0.03)
    roof_yero(x,15.5,h,5.2,3.6,1.45,(0.16,0.16,0.28))
    for i in range(3):
        window(x-1.5+i*1.5,13.68,h*0.56,0.58,0.8,cool=(i==1),grille=False)

# ---------------- sari-sari store (hero) ----------------
SX, SY = -2.35, 4.35
box('storehb',(SX,SY,0.62),(4.9,3.1,1.24),hollowblock((0.82,0.7,0.48)),bevel=0.03)
box('store',(SX,SY,2.32),(4.9,3.1,2.16),concrete((0.87,0.73,0.46)),bevel=0.03)
roof_yero(SX,SY,3.4,4.9,3.1,1.15,(0.66,0.2,0.12))
# striped canvas awning with scalloped edge + poles
awn_cols=[(0.08,0.42,0.38),(0.93,0.89,0.76)]
for i in range(8):
    box('awning',(SX-2.28+i*0.65,SY-2.12,2.66),(0.63,1.65,0.055),
        fabric(awn_cols[i%2]),rot=(math.radians(-15),0,0),bevel=0.012)
    sph('awnscallop',(SX-2.28+i*0.65,SY-2.88,2.45),(0.3,0.06,0.13),fabric(awn_cols[i%2]),seg=14)
for dx in (-2.45,2.45):
    cyl('awnpole',(SX+dx,SY-2.82,1.22),0.035,2.44,M['metal'],verts=10)
# sign board + text
box('signboard',(SX,SY-1.6,3.58),(4.55,0.12,0.76),
    texmat('signbd',(0.07,0.15,0.32),(0.035,0.07,0.17),'noise',4,0.6,bump=0.25),bevel=0.03)
box('signtrim',(SX,SY-1.52,3.58),(4.62,0.04,0.83),
    flat('signtrim',(1,0.78,0.3),0.45,emit=(1,0.72,0.25),emit_s=0.35),bevel=0.02)
text_obj('sign','@kwentonijeng',(SX,SY-1.78,3.6),0.53,
         flat('signtxt',(1,0.86,0.36),0.4,emit=(1,0.8,0.3),emit_s=0.55))
text_obj('sign2','SARI-SARI STORE',(SX,SY-1.72,3.14),0.175,
         flat('signtxt2',(1,1,1),0.4,emit=(1,1,1),emit_s=1.0))
# open front: counter with wood planks, shelves of labeled paninda
box('counter',(SX,SY-1.92,0.55),(4.4,0.72,1.1),M['wood2'],bevel=0.025)
for i in range(9):
    box('counterplank',(SX-2.0+i*0.5,SY-2.3,0.55),(0.44,0.03,1.02),
        M['wood'] if i%2 else M['wood2'],bevel=0.01)
box('countertop',(SX,SY-1.92,1.15),(4.6,0.9,0.09),M['wood'],bevel=0.02)
box('shelfback',(SX,SY-1.42,1.9),(4.45,0.14,1.6),
    texmat('shelfback',(0.74,0.56,0.34),(0.42,0.3,0.17),'wood',4,0.88,bump=0.45),bevel=0.02)
# warm interior glow panel behind shelves
box('storeglow',(SX,SY-1.32,1.9),(4.3,0.05,1.5),
    flat('storeglow',(1,0.72,0.38),0.5,emit=(1,0.62,0.26),emit_s=0.32),bevel=0.01)
paninda_cols=[(0.85,0.2,0.15),(0.95,0.6,0.1),(0.15,0.55,0.85),(0.2,0.75,0.3),
              (0.92,0.85,0.2),(0.7,0.3,0.8),(0.95,0.4,0.6),(0.1,0.7,0.7)]
def label_band(x,y,z,r,h,col):
    cyl('label',(x,y,z),r,h,flat('lbl'+str(col),col,0.55),verts=14)
    cyl('labelwhite',(x,y,z+h*0.28),r*1.01,h*0.34,M['white'],verts=14)
for shelf in range(3):
    z=1.36+shelf*0.5
    box('shelf',(SX,SY-1.66,z-0.17),(4.35,0.4,0.055),M['wood'],bevel=0.012)
    for i in range(13):
        x=SX-2.0+i*0.335; col=paninda_cols[(i+shelf*3)%len(paninda_cols)]
        kind=(i+shelf)%3
        if kind==0:  # lata with label
            cyl('lata',(x,SY-1.66,z+0.02),0.095,0.32,M['metal'],verts=14)
            label_band(x,SY-1.66,z+0.02,0.098,0.22,col)
            cyl('latatop',(x,SY-1.66,z+0.19),0.09,0.02,M['metal'],verts=14)
        elif kind==1:  # kahon with front label stripe
            box('kahon',(x,SY-1.66,z+0.02),(0.22,0.22,0.34),C(col,'paper',10,0.8),bevel=0.012)
            box('kahonlabel',(x,SY-1.785,z+0.05),(0.17,0.015,0.16),M['white'],bevel=0.004)
            box('kahonstripe',(x,SY-1.79,z-0.06),(0.17,0.015,0.05),
                flat('kstr'+str(col),col,0.6),bevel=0.004)
        else:  # bote with neck, cap, label
            cyl('bote',(x,SY-1.66,z+0.0),0.075,0.3,
                texmat('glass'+str(col),col,tuple(v*0.5 for v in col),'noise',6,0.18,bump=0.08),verts=12)
            cone('boteneck',(x,SY-1.66,z+0.2),0.07,0.032,0.12,
                 texmat('glass'+str(col),col,tuple(v*0.5 for v in col),'noise',6,0.18,bump=0.08),verts=12)
            cyl('takip',(x,SY-1.66,z+0.29),0.04,0.06,M['white'],verts=12)
            label_band(x,SY-1.66,z-0.02,0.078,0.15,col)
# hanging sachet strips with stripes
for i in range(6):
    x=SX-1.85+i*0.74
    cyl('sachetstring',(x,SY-2.42,2.5),0.006,0.25,M['wire'],verts=6)
    for j in range(4):
        col=paninda_cols[(i+j)%len(paninda_cols)]
        box('sachet',(x,SY-2.42,2.32-j*0.26),(0.32,0.025,0.22),C(col,'paper',12,0.65),bevel=0.008)
        box('sachetstripe',(x,SY-2.44,2.32-j*0.26),(0.32,0.028,0.07),M['white'],bevel=0.004)
# crates with slats + bottles, sacks, timba
def crate(x,y,z,col):
    cm=C(col,'noise',7,0.75)
    box('crate',(x,y,z),(0.6,0.6,0.6),cm,bevel=0.02)
    for dz in (-0.18,0,0.18):
        box('crateslat',(x,y-0.31,z+dz),(0.56,0.025,0.09),M['black'],bevel=0.008)
    for dx in (-0.18,0.18):
        box('crateslatv',(x+dx,y-0.31,z),(0.09,0.025,0.56),M['black'],bevel=0.008)
crate(SX+2.85,SY-1.75,0.32,(0.15,0.4,0.78)); crate(SX+2.85,SY-1.75,0.95,(0.82,0.26,0.16))
crate(SX+3.52,SY-1.75,0.32,(0.85,0.55,0.1))
for i in range(6):
    bx=SX+2.62+(i%3)*0.24; by=SY-1.9+(i//3)*0.3
    cyl('cratebottle',(bx,by,1.42),0.065,0.3,
        texmat('cbglass',(0.35,0.16,0.05),(0.18,0.08,0.03),'noise',6,0.2,bump=0.08),verts=12)
    cyl('cratecap',(bx,by,1.6),0.035,0.05,M['brass'],verts=10)
for i,(dx,col) in enumerate([(-2.85,(0.85,0.8,0.68)),(-2.85,(0.75,0.68,0.55))]):
    sph('sako',(SX+dx,SY-1.8,0.34+i*0.52),(0.42,0.34,0.3),fabric(col),seg=18)
    torus('sakotie',(SX+dx,SY-1.8,0.58+i*0.52),0.16,0.03,M['wood'],rot=(math.radians(90),0,0))
cone('timba',(SX-3.55,SY-1.7,0.3),0.3,0.23,0.6,C((0.15,0.45,0.85),'noise',7,0.6),verts=18)
torus('timbahandle',(SX-3.55,SY-1.7,0.62),0.27,0.018,M['metal'],rot=(0,0,0))
parol(SX+2.05,SY-1.95,3.02,1.2,(1,0.45,0.15))
parol(SX-2.1,SY-1.95,2.98,0.95,(0.35,0.85,1))
plant(SX+2.6,SY-2.6,0,1.0); plant(SX-2.75,SY-2.65,0,0.85)

# ---------------- poles, transformers, spaghetti wires, string lights ----------------
pole_tops=[]
for x in (-8.6, 1.1, 9.2):
    cyl('pole',(x,2.45,3.5),0.12,7.0,M['pole'],verts=14)
    for dz in (6.15,6.55):
        box('crossarm',(x,2.45,dz),(1.85,0.11,0.13),M['pole'],bevel=0.02)
        for dx in (-0.8,-0.28,0.28,0.8):
            cyl('insulator',(x+dx,2.45,dz+0.13),0.05,0.14,
                texmat('insul',(0.75,0.78,0.8),(0.4,0.42,0.45),'noise',8,0.35,bump=0.2),verts=12)
            torus('insulring',(x+dx,2.45,dz+0.13),0.055,0.016,M['metal'])
    # transformer can with fins + bushings
    cyl('transformer',(x+0.5,2.45,5.55),0.34,0.92,M['metal'],verts=18)
    for i in range(6):
        a=i/6*math.tau
        box('transfin',(x+0.5+math.cos(a)*0.37,2.45+math.sin(a)*0.37,5.55),
            (0.05,0.05,0.8),M['rust'],bevel=0.01)
    for dx in (-0.16,0,0.16):
        cone('bushing',(x+0.5+dx,2.45,6.14),0.055,0.025,0.26,M['white'],verts=12)
    pole_tops.append((x,2.45,6.68))
for i in range(len(pole_tops)-1):
    for off in (-0.8,-0.28,0.28,0.8):
        a=(pole_tops[i][0]+off,pole_tops[i][1],pole_tops[i][2])
        b=(pole_tops[i+1][0]+off,pole_tops[i+1][1],pole_tops[i+1][2])
        curve_wire('wire',sag_pts(a,b,0.8),M['wire'],0.015)
    for off in (-0.55,0.05,0.6):  # messy extra loops
        a=(pole_tops[i][0]+off,pole_tops[i][1]-0.15,pole_tops[i][2]-0.45)
        b=(pole_tops[i+1][0]-off*0.6,pole_tops[i+1][1]-0.15,pole_tops[i+1][2]-0.5)
        curve_wire('wiremess',sag_pts(a,b,1.15),M['wire'],0.011)
for (a,b) in [((-8.6,2.45,6.3),(-9.4,6.1,3.8)),((1.1,2.45,6.3),(0.5,9.3,5.4)),
              ((9.2,2.45,6.3),(8.8,6.1,3.6)),((1.1,2.45,6.1),(SX+1.2,3.2,3.7)),
              ((-8.6,2.45,6.0),(SX-1.8,3.2,3.7))]:
    curve_wire('dropwire',sag_pts(a,b,0.5),M['wire'],0.012)

bulb_cols=[(1,0.75,0.25),(1,0.35,0.4),(0.35,0.85,1),(0.45,1,0.55),(1,0.55,0.95)]
def string_lights(a,b,sag=0.55,n=16):
    pts=sag_pts(a,b,sag,44)
    curve_wire('stringwire',pts,M['wire'],0.008)
    for i in range(n):
        t=(i+0.5)/n; p=pts[min(44,int(t*44))]
        col=bulb_cols[i%len(bulb_cols)]
        cyl('socket',(p[0],p[1],p[2]-0.045),0.028,0.07,M['black'],verts=10)
        sph('bulb',(p[0],p[1],p[2]-0.13),(0.058,)*3,
            flat('bulb'+str(col),col,0.35,emit=col,emit_s=3.4),seg=12)
string_lights((-8.6,2.05,5.5),(1.1,2.05,5.5))
string_lights((1.1,2.05,5.5),(9.2,2.05,5.5))
string_lights((SX-2.5,SY-2.9,2.95),(SX+2.5,SY-2.9,2.95),0.34,13)

# ---------------- media noche table (foreground left) ----------------
TX,TY=-1.55,-1.15
box('tablecloth',(TX,TY,0.76),(2.55,1.25,0.07),
    texmat('cloth',(0.78,0.16,0.2),(0.45,0.08,0.11),'fabric',18,0.9,bump=0.3),bevel=0.03)
box('tabletop',(TX,TY,0.83),(2.4,1.12,0.07),M['wood2'],bevel=0.02)
for dx in (-1.05,1.05):
    for dy in (-0.45,0.45):
        cyl('tableleg',(TX+dx,TY+dy,0.4),0.05,0.8,M['wood'],verts=12)
# bilao with woven texture + round fruits with stems/leaves
cyl('bilao',(TX-0.68,TY,0.9),0.47,0.05,
    texmat('bilao',(0.8,0.64,0.36),(0.5,0.38,0.2),'wave',16,0.9,bump=0.5),verts=28)
torus('bilaorim',(TX-0.68,TY,0.93),0.47,0.028,M['wood2'])
fruit_defs=[((0.95,0.5,0.08),'orange'),((0.85,0.14,0.16),'apple'),((0.55,0.8,0.25),'peras'),
            ((0.96,0.8,0.2),'mangga'),((0.45,0.2,0.65),'ubas'),((0.9,0.75,0.55),'melon')]
for i in range(10):
    a=i/9*math.tau; r=0.26 if i<9 else 0
    col,_=fruit_defs[i%len(fruit_defs)]
    fx,fy=TX-0.68+r*math.cos(a),TY+r*math.sin(a)*0.82
    fz=1.02 if i<9 else 1.18
    sph('prutas',(fx,fy,fz),(0.12,0.115,0.12),
        texmat('fruit'+str(col),col,tuple(v*0.65 for v in col),'noise',16,0.38,bump=0.18),seg=20)
    cyl('stem',(fx,fy,fz+0.13),0.012,0.09,M['wood'],rot=(0.25,0.15,0),verts=8)
    lf=sph('fruitleaf',(fx+0.07,fy,fz+0.15),(0.085,0.03,0.04),M['leaf2'],seg=12)
    lf.rotation_euler=(0.3,0.2,0.6)
# ham with glaze, score marks, pineapple ring + cherry; queso de bola; plates; baso
sph('ham',(TX+0.42,TY-0.2,1.0),(0.37,0.26,0.22),
    texmat('ham',(0.74,0.3,0.2),(0.45,0.16,0.11),'noise',12,0.32,bump=0.2),seg=24)
for i in range(4):
    box('hamscore',(TX+0.2+i*0.15,TY-0.2,1.2),(0.035,0.42,0.03),
        texmat('hamfat',(0.95,0.8,0.62),(0.7,0.55,0.4),'noise',10,0.5,bump=0.15),
        rot=(0,0,math.radians(38)),bevel=0.01)
torus('pinya',(TX+0.42,TY-0.2,1.23),0.11,0.035,
      texmat('pinya',(0.98,0.82,0.3),(0.75,0.58,0.16),'noise',14,0.45,bump=0.3))
sph('cherry',(TX+0.42,TY-0.2,1.27),(0.05,)*3,
    texmat('cherry',(0.8,0.06,0.12),(0.45,0.03,0.07),'noise',10,0.22,bump=0.08),seg=14)
cyl('hamplate',(TX+0.42,TY-0.2,0.88),0.46,0.04,M['white'],verts=28)
sph('queso',(TX+0.88,TY+0.3,1.0),(0.2,0.2,0.17),
    texmat('queso',(0.85,0.14,0.14),(0.55,0.08,0.09),'noise',10,0.42,bump=0.2),seg=22)
cyl('quesocut',(TX+0.88,TY+0.3,1.14),0.13,0.05,
    texmat('quesoin',(0.98,0.8,0.28),(0.8,0.6,0.18),'noise',12,0.5,bump=0.2),verts=22)
for i,(dx,dy) in enumerate([(-0.1,0.42),(0.35,0.42),(0.78,-0.35)]):
    cyl('plato',(TX+dx,TY+dy,0.89),0.17,0.035,M['white'],verts=24)
    cyl('platoin',(TX+dx,TY+dy,0.905),0.125,0.02,
        texmat('platodeco',(0.3,0.5,0.85),(0.18,0.32,0.6),'noise',8,0.4,bump=0.1),verts=24)
for i in range(3):
    cyl('baso',(TX+0.02+i*0.3,TY+0.44,0.97),0.058,0.18,
        texmat('baso',(0.88,0.92,0.96),(0.6,0.68,0.78),'noise',8,0.15,bump=0.05),verts=14)
    cyl('inumin',(TX+0.02+i*0.3,TY+0.44,1.0),0.05,0.11,
        texmat('juice',(0.96,0.55,0.1),(0.75,0.38,0.06),'noise',8,0.3,bump=0.05),verts=14)
parol(TX-1.45,TY+0.15,2.05,0.66,(1,0.8,0.25))

# ---------------- people (bigger, detailed, looking up) ----------------
def hand(x,y,z,s,skin,raise_amt):
    sm=skinmat(skin)
    palm=sph('palm',(x,y,z),(0.055*s,0.028*s,0.07*s),sm,seg=14)
    # fingers: 4 + thumb, slightly curled upward
    for i in range(4):
        fx=x+(i-1.5)*0.032*s
        tube('finger',(fx,y-0.01*s,z+0.05*s),(fx+(i-1.5)*0.008*s,y-0.035*s,z+0.135*s),
             0.0135*s,sm,verts=8)
        sph('fingertip',(fx+(i-1.5)*0.008*s,y-0.035*s,z+0.14*s),(0.014*s,)*3,sm,seg=8)
    tube('thumb',(x+0.05*s,y,z),(x+0.095*s,y-0.03*s,z+0.07*s),0.015*s,sm,verts=8)
    return palm

def person(x,y,h,skin,shirt,pants,hair_col,hair='short',arm_raise=0.8,name='p',
           shoe=(0.92,0.9,0.86),apron=None):
    _before=set(bpy.data.objects)
    s=h/1.65
    sm=skinmat(skin); shm=fabric(shirt); pm=fabric(pants); hm=hairmat(hair_col)
    leg_h=h*0.44; hip_z=leg_h; shoulder_z=h*0.8; head_r=h*0.082
    head_z=h-head_r*1.02
    # legs: tapered pants with crease, cuffs
    for sd in (-1,1):
        cone('pantsleg',(x+sd*h*0.062,y,leg_h/2+0.03),h*0.052,h*0.07,leg_h,pm,verts=16)
        cyl('cuff',(x+sd*h*0.062,y,0.1*s),h*0.056,0.09*s,pm,verts=16)
        # shoe / tsinelas with sole + toe
        box('shoe',(x+sd*h*0.062,y-h*0.035,0.045*s),(h*0.085,h*0.17,0.09*s),
            fabric(shoe),bevel=0.035*s)
        box('sole',(x+sd*h*0.062,y-h*0.035,0.016*s),(h*0.09,h*0.18,0.032*s),
            M['white'],bevel=0.012*s)
    # hips + torso (tapered, belly/chest volume), shirt hem, collar, pocket, seams
    sph('hips',(x,y,hip_z+h*0.03),(h*0.125,h*0.09,h*0.09),pm,seg=20)
    torso=sph('torso',(x,y,hip_z+h*0.19),(h*0.145,h*0.105,h*0.2),shm,seg=26)
    cyl('hem',(x,y,hip_z+h*0.045),h*0.135,0.07*s,shm,verts=22).scale.y*=0.78
    torus('collar',(x,y-h*0.01,shoulder_z+h*0.015),h*0.055,0.022*s,shm,
          rot=(math.radians(78),0,0))
    box('pocket',(x-h*0.07,y-h*0.102,hip_z+h*0.24),(h*0.07,0.02,h*0.08),shm,bevel=0.012*s)
    for i in range(3):  # buttons / placket
        sph('button',(x,y-h*0.108,hip_z+h*(0.13+i*0.09)),(0.014*s,0.008*s,0.014*s),
            M['white'],seg=10)
    # fabric fold ridges on torso
    for i,dx in enumerate((-0.09,-0.045,0.05,0.095)):
        tube('fold',(x+dx*h,y-h*0.1,hip_z+h*0.08),(x+dx*h*0.8,y-h*0.105,hip_z+h*0.3),
             0.011*s,shm,verts=7)
    if apron:
        am=fabric(apron)
        box('apron',(x,y-h*0.105,hip_z+h*0.1),(h*0.2,0.025,h*0.34),am,bevel=0.03*s)
        box('apronpocket',(x,y-h*0.125,hip_z+h*0.02),(h*0.11,0.02,h*0.1),am,bevel=0.015*s)
        tube('apronstrap',(x-h*0.06,y-h*0.09,shoulder_z),(x-h*0.085,y-h*0.11,hip_z+h*0.24),
             0.016*s,am,verts=8)
        tube('apronstrap',(x+h*0.06,y-h*0.09,shoulder_z),(x+h*0.085,y-h*0.11,hip_z+h*0.24),
             0.016*s,am,verts=8)
    # neck + head (tilted up: face features raised, chin forward)
    cyl('neck',(x,y+h*0.01,shoulder_z+h*0.045),h*0.038,h*0.09,sm,verts=14)
    head=sph('head',(x,y,head_z),(head_r*0.92,head_r*0.98,head_r*1.08),sm,seg=30)
    sph('chin',(x,y-head_r*0.62,head_z-head_r*0.78),(head_r*0.42,head_r*0.4,head_r*0.36),sm,seg=16)
    for sd in (-1,1):  # ears
        sph('ear',(x+sd*head_r*0.92,y,head_z-head_r*0.05),
            (head_r*0.16,head_r*0.22,head_r*0.3),sm,seg=12)
    fy=y-head_r*0.94; eyelids=[]
    for sd in (-1,1):
        ex=x+sd*head_r*0.36; ez=head_z+head_r*0.22
        sph('eyewhite',(ex,fy,ez),(head_r*0.17,head_r*0.09,head_r*0.14),M['white'],seg=16)
        sph('iris',(ex,fy-head_r*0.07,ez+head_r*0.055),(head_r*0.085,head_r*0.05,head_r*0.085),
            flat('iris',(0.16,0.08,0.04),0.25),seg=14)
        sph('pupil',(ex,fy-head_r*0.11,ez+head_r*0.06),(head_r*0.04,)*3,M['black'],seg=10)
        sph('eyehl',(ex+head_r*0.03,fy-head_r*0.13,ez+head_r*0.1),(head_r*0.022,)*3,
            flat('eyehl',(1,1,1),0.3,emit=(1,1,1),emit_s=1.2),seg=8)
        lid=sph('eyelid',(ex,fy-head_r*0.03,ez+head_r*0.13),
                (head_r*0.19,head_r*0.1,head_r*0.05),sm,seg=14)
        eyelids.append(lid)
        brow=box('brow',(ex,fy-head_r*0.04,ez+head_r*0.3),(head_r*0.34,head_r*0.07,head_r*0.09),
                 hm,rot=(0,0,sd*math.radians(-9)),bevel=0.02*s)
        sph('cheek',(x+sd*head_r*0.52,fy+head_r*0.06,head_z-head_r*0.28),
            (head_r*0.24,head_r*0.1,head_r*0.17),
            texmat('blush',(0.94,0.52,0.42),(0.8,0.4,0.34),'noise',12,0.6,bump=0.05),seg=14)
    # nose: bridge + tip + nostrils
    tube('nosebridge',(x,fy+head_r*0.05,head_z+head_r*0.18),(x,fy-head_r*0.1,head_z-head_r*0.12),
         head_r*0.11,sm,verts=10)
    sph('nosetip',(x,fy-head_r*0.12,head_z-head_r*0.16),(head_r*0.15,head_r*0.12,head_r*0.12),sm,seg=14)
    # open smiling mouth (dark + teeth + lip)
    mouth_obj=sph('mouth',(x,fy-head_r*0.02,head_z-head_r*0.52),(head_r*0.3,head_r*0.1,head_r*0.2),
        flat('mouthin',(0.32,0.08,0.09),0.5),seg=16)
    box('teeth',(x,fy-head_r*0.09,head_z-head_r*0.42),(head_r*0.42,head_r*0.05,head_r*0.13),
        M['white'],bevel=0.015*s)
    torus('lip',(x,fy-head_r*0.05,head_z-head_r*0.52),head_r*0.3,head_r*0.055,
          texmat('lip',(0.78,0.36,0.32),(0.55,0.22,0.2),'noise',12,0.45,bump=0.08))
    # hair: clumps, not a cap
    rnd=random.Random(hash(name)%9999)
    if hair=='bun':
        sph('hairbase',(x,y+head_r*0.22,head_z+head_r*0.34),
            (head_r*1.0,head_r*0.95,head_r*0.82),hm,seg=24)
        sph('bun',(x,y+head_r*0.82,head_z+head_r*0.72),(head_r*0.48,)*3,hm,seg=18)
        torus('hairtie',(x,y+head_r*0.62,head_z+head_r*0.6),head_r*0.3,head_r*0.07,
              fabric((0.9,0.3,0.4)),rot=(math.radians(55),0,0))
        for i in range(14):
            a=rnd.uniform(-1.2,1.2)
            sph('hairclump',(x+math.sin(a)*head_r*0.85,y+head_r*0.3,head_z+head_r*(0.55+0.3*math.cos(a))),
                (head_r*0.3,head_r*0.26,head_r*0.34),hm,seg=12)
    elif hair=='long':
        sph('hairbase',(x,y+head_r*0.24,head_z+head_r*0.3),
            (head_r*1.02,head_r*0.98,head_r*0.9),hm,seg=24)
        for i in range(9):  # back strands down to waist
            dx=(i-4)*head_r*0.2
            tube('hairstrand',(x+dx,y+head_r*0.72,head_z+head_r*0.5),
                 (x+dx*1.25,y+head_r*0.85,head_z-h*0.34),head_r*0.13,hm,verts=9)
        for sd in (-1,1):  # side locks framing face
            tube('sidelock',(x+sd*head_r*0.88,y-head_r*0.25,head_z+head_r*0.55),
                 (x+sd*head_r*0.95,y-head_r*0.35,head_z-h*0.2),head_r*0.16,hm,verts=10)
        sph('hairclip',(x+head_r*0.62,y-head_r*0.62,head_z+head_r*0.62),(0.035*s,)*3,
            fabric((0.95,0.75,0.2)),seg=10)
    else:  # short messy clumps with fringe
        sph('hairbase',(x,y+head_r*0.2,head_z+head_r*0.42),
            (head_r*0.99,head_r*0.95,head_r*0.78),hm,seg=24)
        for i in range(18):
            a=rnd.uniform(-math.pi,math.pi); rr=rnd.uniform(0.35,0.95)
            cx=x+math.sin(a)*head_r*rr; cy=y+head_r*0.18+math.cos(a)*head_r*rr*0.55
            cz=head_z+head_r*(0.72+0.34*math.sqrt(max(0,1-rr*rr)))
            cl=sph('hairclump',(cx,cy,cz),(head_r*0.3,head_r*0.27,head_r*0.36),hm,seg=12)
            cl.rotation_euler=(rnd.uniform(-0.6,0.6),rnd.uniform(-0.6,0.6),rnd.uniform(0,3))
        for i in range(5):  # fringe spikes
            fx=x+(i-2)*head_r*0.34
            cone('fringe',(fx,y-head_r*0.78,head_z+head_r*0.62),head_r*0.17,0.01,head_r*0.5,
                 hm,rot=(math.radians(158),0,(i-2)*0.18),verts=10)
    # arms: shoulder ball, upper sleeve, elbow, forearm sleeve, cuff, hand w/ fingers
    for sd in (-1,1):
        raise_amt=arm_raise if sd==1 else arm_raise*0.55
        sh=(x+sd*h*0.135,y,shoulder_z)
        sph('shoulder',sh,(h*0.062,)*3,shm,seg=16)
        elbow=(x+sd*h*(0.2+0.05*raise_amt),y-h*0.03,shoulder_z-h*(0.17-0.1*raise_amt))
        handp=(x+sd*h*(0.24+0.1*raise_amt),y-h*0.09,shoulder_z+h*(-0.3+0.62*raise_amt))
        tube('uppersleeve',sh,elbow,h*0.052,shm,verts=14)
        sph('elbow',elbow,(h*0.048,)*3,shm,seg=14)
        tube('foresleeve',elbow,handp,h*0.044,shm,verts=14)
        cuffp=tuple(elbow[i]+(handp[i]-elbow[i])*0.86 for i in range(3))
        tube('cuff',cuffp,handp,h*0.052,shm,verts=14)
        hand(handp[0],handp[1],handp[2]+0.04*s,s,skin,raise_amt)
        if name=='miko' and sd==1:
            # torotot: striped cone + mouthpiece + rim
            base=(handp[0]+0.05,handp[1]-0.05,handp[2]+0.1)
            tip=(handp[0]+0.42,handp[1]-0.22,handp[2]+0.52)
            tube('torototbody',base,tip,0.045*s,C((0.95,0.45,0.1),'paper',12,0.6),verts=14)
            cone('torototbell',tip,0.17,0.05,0.24,C((0.98,0.7,0.12),'paper',12,0.6),
                 rot=(math.radians(52),0,math.radians(-38)),verts=20)
            torus('torototrim',(tip[0]+0.07,tip[1]-0.04,tip[2]+0.1),0.165,0.022,
                  C((0.85,0.18,0.2),'paper',12,0.6),rot=(math.radians(52),0,math.radians(-38)))
    parts=[o for o in bpy.data.objects if o not in _before]
    return {'x':x,'y':y,'h':h,'name':name,'parts':parts,'mouth':mouth_obj,
            'eyelids':eyelids,'head_z':head_z,'shoulder_z':shoulder_z,'hip_z':hip_z}


# ---- skeletal armature rig (boss: real bones, natural movement, no bending) ----
# Each body part is rigidly skinned (vertex group weight 1.0) to one bone, so
# limbs rotate at joints like real bones and never bend/stretch mid-part.
def rig_person(P, phase=0.0, talk=False):
    x,y,h = P['x'],P['y'],P['h']
    arm_data=bpy.data.armatures.new(P['name']+'_rig')
    arm=bpy.data.objects.new(P['name']+'_rig',arm_data)
    bpy.context.collection.objects.link(arm)
    bpy.context.view_layer.objects.active=arm
    bpy.ops.object.mode_set(mode='EDIT')
    def bone(name,head,tail,parent=None):
        b=arm_data.edit_bones.new(name); b.head=head; b.tail=tail
        if parent: b.parent=arm_data.edit_bones[parent]; b.use_connect=False
        return b
    hip=P['hip_z']; sh=P['shoulder_z']; hz=P['head_z']
    bone('hips',(x,y,hip),(x,y,hip+h*0.12))
    bone('spine',(x,y,hip+h*0.1),(x,y,sh),'hips')
    bone('neck',(x,y,sh),(x,y,hz-h*0.03),'spine')
    bone('head',(x,y,hz-h*0.03),(x,y,hz+h*0.09),'neck')
    for sd,side in [(-1,'L'),(1,'R')]:
        bone('upperarm.'+side,(x+sd*h*0.135,y,sh),(x+sd*h*0.21,y,sh-h*0.16),'spine')
        bone('forearm.'+side,(x+sd*h*0.21,y,sh-h*0.16),(x+sd*h*0.26,y,sh-h*0.3),'upperarm.'+side)
        bone('hand.'+side,(x+sd*h*0.26,y,sh-h*0.3),(x+sd*h*0.28,y,sh-h*0.38),'forearm.'+side)
        bone('thigh.'+side,(x+sd*h*0.062,y,hip),(x+sd*h*0.062,y,hip*0.52),'hips')
        bone('shin.'+side,(x+sd*h*0.062,y,hip*0.52),(x+sd*h*0.062,y,0.09),'thigh.'+side)
        bone('foot.'+side,(x+sd*h*0.062,y,0.09),(x+sd*h*0.062,y-h*0.1,0.03),'shin.'+side)
    bpy.ops.object.mode_set(mode='OBJECT')
    HEAD=('head','chin','ear','eye','iris','pupil','eyelid','brow','cheek','nose',
          'mouth','teeth','lip','hair','bun','fringe','sidelock','hairclip','hairtie')
    for o in P['parts']:
        if o.type!='MESH': continue
        nm=o.name.lower(); lx=o.location.x
        side='L' if lx<x-0.02 else 'R'
        if nm.startswith(HEAD): bn='head'
        elif nm.startswith(('palm','finger','thumb','torotot')): bn='hand.'+side
        elif nm.startswith(('foresleeve','cuff')): bn='forearm.'+side
        elif nm.startswith(('uppersleeve','shoulder','elbow')): bn='upperarm.'+side
        elif nm.startswith(('shoe','sole')): bn='foot.'+side
        elif nm.startswith('pantsleg') or nm.startswith('cuff.'): bn='thigh.'+side
        elif nm.startswith(('torso','hem','collar','pocket','button','fold','apron')): bn='spine'
        elif nm.startswith('neck'): bn='neck'
        else: bn='hips'
        from mathutils import Matrix as _M
        _mw=o.matrix_world.copy(); _basis=o.matrix_basis.copy()
        o.parent=arm; o.parent_type='BONE'; o.parent_bone=bn
        o.matrix_parent_inverse=(_M.Translation((0,-arm_data.bones[bn].length,0))
            @ arm_data.bones[bn].matrix_local.inverted() @ _mw @ _basis.inverted())
    # ---- animation: gaze up at fireworks, gestures, blink, talk ----
    def pb(name): return arm.pose.bones[name]
    def keyrot(name,t,rx,ry,rz):
        b=pb(name); b.rotation_mode='XYZ'; b.rotation_euler=(rx,ry,rz)
        b.keyframe_insert('rotation_euler',frame=int(round(t*30))+1)
    # head: look up, small nods following bursts (different phase per person)
    for t,rx,rz in [(0,-0.34,0),(2.2,-0.42,0.06),(4.8,-0.2,-0.05),(8.5,-0.3,0.04),
                    (13.5,-0.45,-0.06),(18.5,-0.48,0.05),(24.5,-0.45,-0.06),(29.5,-0.48,0.05),(36,-0.44,0),(41,-0.38,-0.04),
                    (46,-0.3,0.03),(54,-0.42,0),(56,-0.34,0)]:
        keyrot('head',t,rx,0,rz*math.cos(phase))
        keyrot('neck',t,rx*0.45,0,rz*0.5)
    # spine gentle sway (offset phase, never synchronized)
    for t in range(0,57,5):
        keyrot('spine',t,0.02*math.sin(t*0.7+phase),0,0.035*math.sin(t*0.55+phase*2))
        keyrot('hips',t,0,0,0.02*math.sin(t*0.55+phase*2+0.4))
    # arms: raised toward fireworks, wave/gesture; forearms + hands follow
    for side,sgn in [('L',-1),('R',1)]:
        base=0.55 if side=='R' else 0.3
        for t in range(0,57,3):
            wave=0.22*math.sin(t*1.9+phase+(0 if side=='R' else 1.7))
            keyrot('upperarm.'+side,t,-base-0.25*math.sin(t*0.8+phase),0,sgn*(0.35+wave*0.4))
            keyrot('forearm.'+side,t,-0.5-0.35*math.sin(t*2.2+phase),0,sgn*wave)
            keyrot('hand.'+side,t,-0.3+0.3*math.sin(t*2.6+phase),0,sgn*0.25*math.sin(t*2.2+phase))
    # feet tap
    for side,off in [('L',0),('R',1.6)]:
        for t in range(0,57,2):
            keyrot('foot.'+side,t,0.14*max(0,math.sin(t*2.4+phase+off)),0,0)
            keyrot('shin.'+side,t,0.05*math.sin(t*1.2+phase+off),0,0)
    # blink: eyelids scale down/up every ~3.4s, offset per person
    for lid in P['eyelids']:
        base=tuple(lid.scale)
        t=1.2+phase
        while t<55.5:
            for tt,sz in [(t-0.09,1),(t,3.2),(t+0.11,1)]:
                lid.scale=(base[0],base[1],base[2]*sz)
                lid.keyframe_insert('scale',frame=int(round(tt*30))+1)
            t+=3.4
        lid.scale=base
    # talking mouth (presenter) synced to narration phrases; others smile-open at finale
    m=P['mouth']; base=tuple(m.scale)
    if talk:
        t=0.4
        while t<52.5:
            for tt,sz in [(t,0.45),(t+0.16,1.25),(t+0.32,0.6),(t+0.48,1.1)]:
                m.scale=(base[0],base[1],base[2]*sz)
                m.keyframe_insert('scale',frame=int(round(tt*30))+1)
            t+=0.95
    for tt,sz in [(34.2,1.0),(35.0,1.5),(37.0,1.1),(53.5,0.8),(56,1.0)]:
        m.scale=(base[0],base[1],base[2]*sz)
        m.keyframe_insert('scale',frame=int(round(tt*30))+1)
    m.scale=base
    P['armature']=arm
    return P


SKIN1=(0.6,0.4,0.26); SKIN2=(0.72,0.5,0.33); SKIN3=(0.52,0.34,0.21); SKIN4=(0.66,0.45,0.29)
# foreground grouping, right of table, big in frame
rig_person(person(0.95,-1.35,1.38,SKIN2,(0.1,0.52,0.24),(0.15,0.2,0.48),(0.07,0.045,0.035),'short',1.0,'miko',
       shoe=(0.85,0.2,0.18)),phase=0.0,talk=True)
rig_person(person(1.95,-1.05,1.66,SKIN1,(0.88,0.42,0.52),(0.36,0.2,0.42),(0.09,0.055,0.045),'bun',0.8,'nanay',
       apron=(0.94,0.9,0.8)),phase=1.3)
rig_person(person(0.1,-0.95,1.6,SKIN4,(0.18,0.42,0.85),(0.2,0.26,0.52),(0.06,0.045,0.035),'long',0.9,'ate'),phase=2.4)
rig_person(person(2.62,-0.8,1.78,SKIN3,(0.92,0.48,0.1),(0.24,0.22,0.2),(0.11,0.08,0.06),'short',0.65,'tatay'),phase=3.6)

# dog: fur-ish, ears, snout, tail, collar, paws
DX,DY=-0.35,-1.75
dogm=texmat('dogfur',(0.72,0.54,0.34),(0.45,0.3,0.17),'hair',20,0.95,bump=0.55)
dogm2=texmat('dogfur2',(0.86,0.7,0.5),(0.58,0.42,0.26),'hair',20,0.95,bump=0.55)
sph('dogbody',(DX,DY,0.44),(0.44,0.21,0.23),dogm,seg=24)
sph('dogchest',(DX-0.34,DY,0.46),(0.24,0.2,0.22),dogm2,seg=20)
sph('doghead',(DX-0.58,DY-0.04,0.66),(0.21,0.18,0.19),dogm,seg=24)
sph('dogsnout',(DX-0.78,DY-0.07,0.58),(0.15,0.11,0.1),dogm2,seg=18)
sph('dognose',(DX-0.92,DY-0.07,0.62),(0.05,0.045,0.04),M['black'],seg=12)
box('dogmouth',(DX-0.86,DY-0.07,0.5),(0.14,0.03,0.025),M['black'],bevel=0.01)
sph('dogtongue',(DX-0.84,DY-0.07,0.45),(0.07,0.035,0.025),
    texmat('tongue',(0.92,0.45,0.5),(0.7,0.3,0.36),'noise',10,0.4,bump=0.1),seg=12)
for sd in (-1,1):
    ear=cone('dogear',(DX-0.5,DY+sd*0.13,0.86),0.09,0.012,0.26,
             texmat('dogear',(0.48,0.32,0.18),(0.28,0.17,0.09),'hair',18,0.95,bump=0.5),
             rot=(sd*0.4,0.25,0),verts=14)
    sph('dogeye',(DX-0.72,DY+sd*0.11,0.72),(0.032,)*3,M['black'],seg=12)
    sph('dogeyehl',(DX-0.74,DY+sd*0.11,0.745),(0.011,)*3,
        flat('doghl',(1,1,1),0.3,emit=(1,1,1),emit_s=1.0),seg=8)
    for lx in (-0.3,0.32):
        tube('dogleg',(DX+lx,DY+sd*0.13,0.34),(DX+lx,DY+sd*0.14,0.07),0.058,dogm,verts=12)
        sph('dogpaw',(DX+lx-0.05,DY+sd*0.14,0.05),(0.09,0.06,0.045),dogm2,seg=12)
for i in range(5):  # tail segments curving up, wagging pose
    t=i/4
    sph('dogtail',(DX+0.46+t*0.3,DY+math.sin(t*2)*0.05,0.58+t*0.34),(0.055-0.02*t,)*3,dogm,seg=12)
torus('collar',(DX-0.44,DY-0.02,0.6),0.185,0.04,fabric((0.85,0.14,0.17)),
      rot=(0,math.radians(80),0))
sph('dogtag',(DX-0.52,DY-0.17,0.44),(0.045,0.016,0.055),M['brass'],seg=12)

# trees with leaf clusters
for (x,y,s) in [(-7.4,3.2,1.0),(7.8,3.0,1.15),(-11.2,5,1.3),(11.4,5.2,1.25)]:
    tube('trunk',(x,y,0),(x+0.15*s,y,2.3*s),0.15*s,
         texmat('bark',(0.27,0.17,0.1),(0.13,0.08,0.05),'wood',6,0.98,bump=0.65),verts=12)
    for i in range(5):
        a=i/5*math.tau
        tube('branch',(x+0.12*s,y,1.9*s),(x+math.cos(a)*0.95*s,y+math.sin(a)*0.5*s,2.85*s),
             0.06*s,M['wood'],verts=9)
    rnd=random.Random(int(x*10))
    for i in range(9):
        a=rnd.uniform(0,math.tau); rr=rnd.uniform(0.2,1.35)*s
        sph('canopy',(x+math.cos(a)*rr,y+math.sin(a)*rr*0.55,(3.05+rnd.uniform(-0.55,0.75))*s),
            (rnd.uniform(0.32,0.55)*s,)*3,M['leaf'] if i%2 else M['leaf2'],seg=14)

# ---------------- lights (shadows + AO + firework spill) ----------------
def light(name,typ,loc,energy,color,rot=(0,0,0),size=1.0,shadow=False):
    ld=bpy.data.lights.new(name,typ); ld.energy=energy; ld.color=color
    if typ=='AREA': ld.shape='DISK'; ld.size=size
    if typ=='SUN': ld.angle=0.35
    try: ld.use_shadow=shadow
    except Exception: pass
    o=bpy.data.objects.new(name,ld); o.location=loc; o.rotation_euler=rot
    return link(o)
light('moonlight','SUN',(0,0,20),0.7,(0.55,0.68,1.0),rot=(math.radians(42),0,math.radians(-28)),shadow=True)
light('storewarm','POINT',(SX,SY-3.6,3.1),190,(1,0.6,0.28))
light('streetwarm','POINT',(4.4,-1.6,4.8),170,(1,0.7,0.38))
light('fill','AREA',(0,-12,6.5),420,(0.52,0.62,1.0),rot=(math.radians(74),0,0),size=9)
light('facewarm','POINT',(1.2,-4.6,2.6),70,(1,0.72,0.45))
cyl('lampost',(6.7,1.75,2.6),0.075,5.2,M['metal'],verts=12)
box('lamparm',(6.32,1.42,5.18),(0.85,0.72,0.09),M['metal'],bevel=0.02)
cone('lampshade2',(6.05,1.2,5.12),0.24,0.1,0.2,M['rust'],verts=16)
sph('lampbulb',(6.05,1.2,4.98),(0.13,)*3,
    flat('streetbulb',(1,0.8,0.45),0.4,emit=(1,0.75,0.35),emit_s=4.2),seg=14)
light('streetlamp','POINT',(6.05,1.2,4.9),240,(1,0.72,0.35),shadow=True)

# ---------------- fireworks ----------------
def burst_mesh(name, center, radius, color, n=190, seed=1, streak=0.4, thick=0.03):
    rnd=random.Random(seed); verts=[]; faces=[]
    for i in range(n):
        u=rnd.uniform(-1,1); th=rnd.uniform(0,math.tau)
        rxy=math.sqrt(max(0,1-u*u))
        d=Vector((rxy*math.cos(th),rxy*math.sin(th)*0.55,u))
        dist=radius*rnd.uniform(0.6,1.0)
        tip=d*dist; base=d*(dist-streak*rnd.uniform(0.7,1.35))
        up=Vector((0,0,1)) if abs(d.z)<0.9 else Vector((1,0,0))
        p1=d.cross(up).normalized()*thick; p2=d.cross(p1).normalized()*thick
        idx=len(verts)
        for p in (base+p1,base-p1,base+p2,base-p2): verts.append(tuple(p))
        verts.append(tuple(tip))
        for a,b in [(0,1),(1,2),(2,3),(3,0)]: faces.append((idx+a,idx+b,idx+4))
    me=bpy.data.meshes.new(name); me.from_pydata(verts,[],faces); me.update()
    m=bpy.data.materials.new(name+'mat'); m.use_nodes=True
    bs=m.node_tree.nodes["Principled BSDF"]
    bs.inputs["Base Color"].default_value=(*color,1)
    bs.inputs["Emission Color"].default_value=(*color,1)
    bs.inputs["Emission Strength"].default_value=0
    bs.inputs["Alpha"].default_value=1
    m.surface_render_method='DITHERED'
    o=bpy.data.objects.new(name,me); o.location=center; link(o,m)
    core=sph(name+'core',center,(0.22,0.22,0.22),
             flat(name+'core',color,0.4,emit=color,emit_s=0),seg=16)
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

F=lambda t:int(round(t*FPS))+1
def anim_burst(parts, t0, t_peak, t_end, max_scale=1.0, fade_to=0.0, drop=0.55):
    o,core,glow,m=parts
    bs=m.node_tree.nodes["Principled BSDF"]
    emit=bs.inputs["Emission Strength"]; alpha=bs.inputs["Alpha"]
    corem=core.data.materials[0].node_tree.nodes["Principled BSDF"].inputs["Emission Strength"]
    center=tuple(o.location)
    key(o,F(max(0,t0-0.05)),scale=(0.03,)*3,hide=True)
    key(o,F(t0),scale=(0.12,)*3,hide=False)
    key(o,F(t_peak),scale=(max_scale,)*3)
    key(o,F(t_end),scale=(max_scale*1.22,)*3,loc=(center[0],center[1],center[2]-drop))
    key(o,F(t_end+0.05),hide=True)
    CB=0.2
    key(core,F(max(0,t0-0.05)),scale=(CB*0.1,)*3,hide=True)
    key(core,F(t0),scale=(CB*1.6,)*3,hide=False)
    key(core,F(t_peak),scale=(CB,)*3)
    key(core,F(t_end),scale=(CB*0.35,)*3,loc=(center[0],center[1],center[2]-drop))
    key(core,F(t_end+0.05),hide=True)
    for fr,val in [(F(t0),8.0),(F(t_peak),6.0),(F(t_end),fade_to)]:
        emit.default_value=val; emit.keyframe_insert('default_value',frame=fr)
        corem.default_value=val*1.4; corem.keyframe_insert('default_value',frame=fr)
    for fr,val in [(F(t0),1.0),(F(t_peak),1.0),(F(t_end),0.0 if fade_to==0 else 0.35)]:
        alpha.default_value=val; alpha.keyframe_insert('default_value',frame=fr)
    for fr,val in [(F(max(0,t0-0.05)),0),(F(t0),3200),(F(t_peak),1900),(F(t_end),0)]:
        glow.data.energy=val; glow.data.keyframe_insert('energy',frame=fr)
    o.scale=(0.03,)*3; core.scale=(0.02,)*3

RED=(1,0.16,0.12); GREEN=(0.2,1,0.35); YEL=(1,0.78,0.12); BLUE=(0.25,0.55,1)
PINK=(1,0.4,0.75); PURPLE=(0.65,0.35,1); CYAN=(0.3,0.9,1); ORANGE=(1,0.5,0.12)
anim_burst(burst_mesh('hookR',(-3.2,14,11.8),2.9,RED,170,11),0.35,1.15,4.6)
anim_burst(burst_mesh('hookG',(0.5,15,13.4),3.3,GREEN,180,12),0.55,1.4,4.7)
anim_burst(burst_mesh('hookB',(4.0,14,11.6),2.8,BLUE,170,13),0.75,1.6,4.8)
anim_burst(burst_mesh('hookY',(0.3,14.5,9.9),2.4,YEL,150,14),0.95,1.8,4.9)
anim_burst(burst_mesh('peroP',(-5.6,15,12.8),2.3,PINK,140,21),5.2,6.0,10.8,drop=1.1)
anim_burst(burst_mesh('peroC',(5.8,15,13.2),2.4,CYAN,140,22),6.4,7.2,11.0,drop=1.1)
anim_burst(burst_mesh('sr',(-1.2,14,12.5),3.8,RED,240,31),22.2,23.1,25.3)
anim_burst(burst_mesh('ba',(1.7,14,12.9),3.8,GREEN,240,32),25.4,26.1,26.9)
anim_burst(burst_mesh('na',(-1.4,14,12.7),3.8,YEL,240,33),26.9,27.6,28.2)
anim_burst(burst_mesh('cu',(0.7,14,13.1),4.0,BLUE,260,34),28.2,29.2,34.0,fade_to=0.25,drop=1.3)
for i,(col,x,z) in enumerate([(RED,-4.8,13.0),(GREEN,-1.7,14.4),(YEL,1.7,14.4),(BLUE,4.8,13.0),(PURPLE,0,11.1)]):
    anim_burst(burst_mesh('fin'+str(i),(x,14.5,z),3.1,col,200,41+i),34.3+i*0.18,35.2+i*0.18,38.5)
anim_burst(burst_mesh('payO',(-5.0,15,13.6),2.8,ORANGE,170,51),38.6,39.5,43.6,drop=1.2)
anim_burst(burst_mesh('payP',(5.1,15,13.8),2.8,PURPLE,170,52),39.6,40.5,43.8,drop=1.2)
anim_burst(burst_mesh('safeC',(0,16,14.6),2.6,CYAN,150,53),44.0,45.0,48.2,drop=1.0)
anim_burst(burst_mesh('outR',(-3.2,14,11.8),2.9,RED,170,61),48.6,49.5,55.6,drop=1.4)
anim_burst(burst_mesh('outG',(0.5,15,13.4),3.3,GREEN,180,62),48.9,49.8,55.8,drop=1.4)
anim_burst(burst_mesh('outB',(4.0,14,11.6),2.8,BLUE,170,63),49.2,50.1,56.0,drop=1.4)
anim_burst(burst_mesh('outY',(0.3,14.5,9.9),2.4,YEL,150,64),49.5,50.4,56.0,drop=1.4)

def rising_shell(x,y,z_top,t0,t1,color):
    m=flat('shell'+str(color),color,0.4,emit=color,emit_s=4)
    o=sph('riser',(x,y,3.4),(0.09,0.09,0.17),m,seg=12)
    trail=cyl('trail',(x,y,2.3),0.038,2.1,
              flat('trail'+str(color),(1,0.8,0.45),0.5,emit=(1,0.72,0.3),emit_s=2.6),verts=10)
    for obj,off in [(o,0),(trail,-1.2)]:
        key(obj,F(max(0,t0-0.05)),hide=True,loc=(x,y,3.4+off))
        key(obj,F(t0),hide=False,loc=(x,y,3.4+off))
        key(obj,F(t1),loc=(x,y,z_top+off))
        key(obj,F(t1+0.04),hide=True)
rising_shell(-1.2,14,12.5,21.55,22.2,RED)
rising_shell(1.7,14,12.9,24.85,25.4,GREEN)
rising_shell(-1.4,14,12.7,26.35,26.9,YEL)
rising_shell(0.7,14,13.1,27.6,28.2,BLUE)

# ---------------- cutaway shell: real aerial shell, paper casing, compartments ----------------
# Spherical paper shell split into two hemispheres, inner cardboard tray facing
# camera with pellet compartments around a central burst charge. Fuse on top.
CX,CY,CZ=0.15,-2.55,4.35
paper=texmat('shellpaper',(0.52,0.1,0.08),(0.3,0.05,0.045),'paper',7,0.82,bump=0.5)
paper_in=texmat('shellinner',(0.88,0.74,0.5),(0.6,0.47,0.3),'noise',9,0.92,bump=0.45)
cardboard=texmat('cardboard',(0.72,0.55,0.34),(0.47,0.34,0.2),'noise',10,0.95,bump=0.5)
cut_objs=[]; halves=[]
for sd in (-1,1):
    # hemisphere: sphere clipped by scaling + inner disc rim
    h=sph('shellhalf',(CX+sd*0.92,CY,CZ),(0.78,0.72,0.92),paper,seg=36)
    halves.append(h); cut_objs.append(h)
    # paper wrap stripes around casing
    for dz,rr in [(-0.5,0.66),(0,0.78),(0.5,0.66)]:
        t=torus('shellstripe',(CX+sd*0.92,CY,CZ+dz),rr,0.035,
                texmat('shellgold',(0.95,0.74,0.24),(0.65,0.46,0.13),'noise',8,0.5,bump=0.25,metal=0.35))
        halves.append(t); cut_objs.append(t)
    # inner cardboard face (flat disc toward center)
    disc=cyl('shellface',(CX+sd*0.42,CY,CZ),0.8,0.09,paper_in,
             rot=(0,math.radians(90),0),verts=36)
    disc.scale=(0.9,0.8,0.09); halves.append(disc); cut_objs.append(disc)
    rim=torus('shellrim',(CX+sd*0.36,CY,CZ),0.8,0.055,cardboard,rot=(0,math.radians(90),0))
    rim.scale=(0.9,0.8,rim.scale.z); halves.append(rim); cut_objs.append(rim)
# central tray: compartment dividers + pellets in cells + burst charge
tray=cyl('tray',(CX,CY+0.18,CZ),0.78,0.14,cardboard,rot=(math.radians(90),0,0),verts=36)
tray.scale=(0.78,0.87,0.14); cut_objs.append(tray)
for i in range(6):
    a=i/6*math.tau
    div=box('divider',(CX+math.cos(a)*0.4,CY-0.02,CZ+math.sin(a)*0.45),
            (0.8,0.05,0.07),cardboard,rot=(0,-a,0),bevel=0.01)
    cut_objs.append(div)
ring=torus('trayring',(CX,CY-0.04,CZ),0.42,0.035,cardboard)
ring.scale=(0.42,0.47,ring.scale.z); cut_objs.append(ring)
pellet_cols=[RED,GREEN,YEL,BLUE,PURPLE,ORANGE]
pellets=[]
for ring_i,(rr,count,pr) in enumerate([(0.62,14,0.105),(0.3,8,0.09)]):
    for i in range(count):
        a=i/count*math.tau+ring_i*0.35
        col=pellet_cols[(i+ring_i*2)%len(pellet_cols)]
        p=sph('pellet',(CX+math.cos(a)*rr,CY-0.34,CZ+math.sin(a)*rr*1.12),(pr*1.25,pr*1.1,pr*1.25),
              texmat('pellet'+str(col),col,tuple(v*0.55 for v in col),'noise',14,0.42,bump=0.25,
                     emit=col,emit_s=1.5),seg=18)
        pellets.append(p); cut_objs.append(p)
charge=sph('burstcharge',(CX,CY-0.18,CZ),(0.17,0.14,0.17),
           texmat('charge',(0.24,0.2,0.18),(0.1,0.09,0.08),'voronoi',12,0.95,bump=0.6),seg=20)
cut_objs.append(charge)
# fuse: twisted cord from top + spark + label band text
fuse_pts=[(CX,CY,CZ+0.95),(CX+0.14,CY-0.05,CZ+1.2),(CX+0.34,CY-0.08,CZ+1.34),(CX+0.55,CY-0.1,CZ+1.3)]
fuse=curve_wire('fuse',fuse_pts,texmat('fusecord',(0.55,0.42,0.24),(0.32,0.23,0.13),'hair',22,0.9,bump=0.4),0.035)
cut_objs.append(fuse)
spark=sph('fusespark',(CX+0.58,CY-0.1,CZ+1.3),(0.09,)*3,
          flat('fuse',(1,0.86,0.42),0.4,emit=(1,0.8,0.3),emit_s=5.5),seg=12)
cut_objs.append(spark)
for i in range(10):
    a=i/10*math.tau
    sp=sph('sparkbit',(CX+0.58+math.cos(a)*0.17,CY-0.12,CZ+1.3+math.sin(a)*0.17),(0.022,)*3,
           flat('sparkbit',(1,0.8,0.35),0.4,emit=(1,0.75,0.25),emit_s=4),seg=8)
    cut_objs.append(sp)
label=text_obj('shelllabel','PAPUTOK',(CX-0.92,CY-0.74,CZ+0.08),0.21,
               flat('shelltxt',(1,0.88,0.5),0.5,emit=(1,0.82,0.4),emit_s=0.3))
cut_objs.append(label)
for o in cut_objs:
    base=tuple(o.location); bs=tuple(o.scale)
    key(o,F(4.45),hide=True,loc=(base[0],base[1],base[2]-1.7),scale=tuple(v*0.55 for v in bs))
    key(o,F(4.95),hide=False,loc=base,scale=bs)
    key(o,F(10.7),loc=(base[0],base[1],base[2]+0.22),scale=tuple(v*1.05 for v in bs))
    key(o,F(11.15),hide=True,loc=(base[0],base[1],base[2]+1.9),scale=tuple(v*0.45 for v in bs))
# hemispheres drift apart during pero
for o in halves:
    sd=-1 if o.location.x<CX else 1
    base=tuple(o.location)
    key(o,F(6.4),loc=(base[0]+sd*0.52,base[1],base[2]+0.14))
    if o.name=='shellhalf':
        o.rotation_euler=(0,sd*0.42,0); o.keyframe_insert('rotation_euler',frame=F(6.4))


# ---------------- SLOW-MO beat 11-22s: how a firework bursts (boss 2026-12-29) ----------------
# (a) shell rises w/ spark trail + burning fuse (b) casing bursts, burst charge
# (c) pellets fly out slowly, labeled (d) pellets ignite one by one, ramp to normal
SM_APEX=(0.3,5.6,9.3); SM_START=(-1.3,3.2,4.3)
sm_paper=texmat('smpaper',(0.55,0.11,0.08),(0.3,0.05,0.045),'paper',7,0.82,bump=0.5)
sm_gold=texmat('smgold',(0.95,0.74,0.24),(0.65,0.46,0.13),'noise',8,0.5,bump=0.25,metal=0.35)
sm_inner=texmat('sminner',(0.88,0.74,0.5),(0.6,0.47,0.3),'noise',9,0.92,bump=0.45)
# whole shell (rise)
sm_shell=[]
sm_shell.append(sph('smshell',SM_START,(0.78,0.7,0.86),sm_paper,seg=28))
for dz,rr in [(-0.48,0.68),(0,0.78),(0.48,0.68)]:
    sm_shell.append(torus('smshellstripe',(SM_START[0],SM_START[1],SM_START[2]+dz),rr,0.03,sm_gold))
sm_shell.append(text_obj('smshelllabel','PAPUTOK',(SM_START[0],SM_START[1]-0.72,SM_START[2]+0.05),0.26,
    flat('smtxt',(1,0.88,0.5),0.5,emit=(1,0.82,0.4),emit_s=0.4)))
sm_fuse=curve_wire('smfuse',[(0,0,0.55),(0.12,-0.04,0.78),(0.3,-0.06,0.88),(0.48,-0.08,0.82)],
    texmat('smfusecord',(0.55,0.42,0.24),(0.32,0.23,0.13),'hair',22,0.9,bump=0.4),0.032)
sm_fuse.location=SM_START; sm_shell.append(sm_fuse)
sm_spark=sph('smspark',(SM_START[0]+0.5,SM_START[1]-0.08,SM_START[2]+0.82),(0.08,)*3,
    flat('smspark',(1,0.86,0.42),0.4,emit=(1,0.8,0.3),emit_s=6),seg=12)
sm_shell.append(sm_spark)
sm_trail=cyl('smtrail',(SM_START[0],SM_START[1],SM_START[2]-1.1),0.05,1.0,
    flat('smtrail',(1,0.8,0.45),0.5,emit=(1,0.72,0.3),emit_s=3.0),verts=10)
sm_shell.append(sm_trail)
for i in range(14):  # spark bits in trail
    a=i/14*math.tau
    sm_shell.append(sph('smsparkbit',(SM_START[0]+math.cos(a)*0.16,SM_START[1]+math.sin(a)*0.1,
        SM_START[2]-0.5-(i%5)*0.35),(0.028,)*3,
        flat('smsparkbit',(1,0.8,0.35),0.4,emit=(1,0.75,0.25),emit_s=4.5),seg=8))
sm_path=[(11.15,SM_START,True),(11.3,SM_START,False),(12.7,(-0.7,4.6,6.9),False),
         (14.3,(0.1,5.4,8.9),False),(15.0,SM_APEX,False),(15.06,SM_APEX,True)]
for o in sm_shell:
    off=tuple(o.location[i]-SM_START[i] for i in range(3)); bs=tuple(o.scale)
    for t,pos,hide in sm_path:
        key(o,F(t),hide=hide,loc=tuple(pos[i]+off[i] for i in range(3)))
    o.scale=bs
# fuse spark grows just before burst
for t,sc_ in [(14.3,1.0),(14.85,2.1),(15.0,2.8)]:
    sm_spark.scale=(0.08*sc_,)*3; sm_spark.keyframe_insert('scale',frame=F(t))
# (b) casing halves burst apart
sm_halves=[]
for sd in (-1,1):
    h=sph('smhalf',(SM_APEX[0]+sd*0.42,SM_APEX[1],SM_APEX[2]),(0.5,0.66,0.82),sm_paper,seg=24)
    d=cyl('smhalf face',(SM_APEX[0]+sd*0.08,SM_APEX[1],SM_APEX[2]),0.5,0.06,sm_inner,
          rot=(0,math.radians(90),0),verts=24)
    d.scale=(0.52,0.46,0.06)
    for o in (h,d):
        base=tuple(o.location); bs=tuple(o.scale)
        key(o,F(14.95),hide=True,loc=base)
        key(o,F(15.05),hide=False,loc=base)
        key(o,F(16.4),loc=(base[0]+sd*1.05,base[1],base[2]+0.22))
        key(o,F(17.8),loc=(base[0]+sd*1.55,base[1],base[2]-0.05),scale=tuple(v*0.92 for v in bs))
        key(o,F(18.6),hide=True,loc=(base[0]+sd*1.8,base[1],base[2]-0.55),scale=tuple(v*0.5 for v in bs))
        o.scale=bs
        o.rotation_euler=(0,sd*0.15,0); o.keyframe_insert('rotation_euler',frame=F(15.05))
        o.rotation_euler=(0,sd*0.45,sd*0.18); o.keyframe_insert('rotation_euler',frame=F(17.8))
    sm_halves.append(h)
# central burst charge + flash
sm_charge=sph('smcharge',SM_APEX,(0.2,0.18,0.2),
    texmat('smcharge',(0.3,0.24,0.18),(0.12,0.1,0.08),'voronoi',12,0.95,bump=0.6,
           emit=(1,0.72,0.3),emit_s=2.2),seg=20)
for t,sc_,hide in [(14.95,0.6,True),(15.05,1.0,False),(15.35,2.6,False),(16.2,0.75,False),(17.2,0.5,True)]:
    key(sm_charge,F(t),hide=hide,scale=(0.2*sc_,0.18*sc_,0.2*sc_))
sm_flash=light('smflash','POINT',SM_APEX,0,(1,0.78,0.45))
for t,e in [(14.95,0),(15.1,4200),(15.6,1500),(17.5,500),(20.5,900),(21.6,0)]:
    sm_flash.data.energy=e; sm_flash.data.keyframe_insert('energy',frame=F(t))
# (c)+(d) pellets: slow sphere spread, ghost trails, ignite one by one
sm_cols=[RED,GREEN,YEL,BLUE,PURPLE,ORANGE]
sm_ghost={c:flat('smghost'+str(c),c,0.5,emit=c,emit_s=1.1) for c in sm_cols}
NP=48
for i in range(NP):
    yy=1-(i/(NP-1))*2; rr=math.sqrt(max(0,1-yy*yy)); th=i*2.39996
    d=Vector((math.cos(th)*rr,math.sin(th)*rr*0.5,yy)).normalized()
    col=sm_cols[i%len(sm_cols)]
    pm=flat('smpellet%d'%i,(0.36,0.31,0.27),0.55,emit=col,emit_s=0.0)
    pr=0.105+0.04*((i*7)%3)/2
    p=sph('smpellet',SM_APEX,(pr,)*3,pm,seg=12)
    ghosts=[sph('smghost',SM_APEX,(pr*f,)*3,sm_ghost[col],seg=8) for f in (0.62,0.38)]
    times=[(14.95,0.22,True),(15.05,0.3,False),(16.6,1.35,False),(18.4,2.35,False),
           (19.8,3.05,False),(20.9,4.3,False),(21.5,5.4,True)]
    for t,dist,hide in times:
        drop=0.55 if t>20 else 0.0
        pos=tuple(SM_APEX[k]+d[k]*dist-(drop if k==2 else 0) for k in range(3))
        key(p,F(t),hide=hide,loc=pos)
        for gi,g in enumerate(ghosts):
            gd=max(0.12,dist-(0.42+gi*0.42))
            gpos=tuple(SM_APEX[k]+d[k]*gd-(drop if k==2 else 0) for k in range(3))
            key(g,F(t),hide=hide,loc=gpos)
    # ignite staggered 16.4 -> 19.6 (one by one, readable)
    ig=16.4+3.2*(i/(NP-1))
    bsdf=pm.node_tree.nodes["Principled BSDF"]
    for t,val in [(15.05,0.0),(ig,0.0),(ig+0.4,4.2),(21.2,3.2)]:
        bsdf.inputs["Emission Strength"].default_value=val
        bsdf.inputs["Emission Strength"].keyframe_insert('default_value',frame=F(t))
    for t,c in [(15.05,(0.36,0.31,0.27,1)),(ig,(0.36,0.31,0.27,1)),(ig+0.4,(*col,1))]:
        bsdf.inputs["Base Color"].default_value=c
        bsdf.inputs["Base Color"].keyframe_insert('default_value',frame=F(t))
# labels with leader lines + dark backing plates (phone-readable)
sm_labmat=flat('smlabel',(1,0.93,0.75),0.5,emit=(1,0.9,0.65),emit_s=0.85)
sm_plate=flat('smplate',(0.05,0.06,0.14),0.6,emit=(0.04,0.05,0.12),emit_s=0.35)
def sm_label(text,loc,leader_to,size=0.36):
    objs=[]
    w=len(text)*size*0.62
    objs.append(box('smplate',(loc[0],loc[1]+0.09,loc[2]),(w/2+0.14,0.045,size*0.78),sm_plate,bevel=0.03))
    objs.append(text_obj('smlabel',text,loc,size,sm_labmat))
    objs.append(tube('smleader',(loc[0],loc[1]+0.05,loc[2]-size*0.7),leader_to,0.022,sm_labmat,verts=8))
    objs.append(sph('smleaderdot',leader_to,(0.05,)*3,sm_labmat,seg=10))
    for o in objs:
        base=tuple(o.location); bs=tuple(o.scale)
        key(o,F(15.55),hide=True,loc=base,scale=tuple(v*0.6 for v in bs))
        key(o,F(15.95),hide=False,loc=base,scale=bs)
        key(o,F(20.3),loc=base,scale=bs)
        key(o,F(20.75),hide=True,loc=(base[0],base[1],base[2]+0.35),scale=tuple(v*0.6 for v in bs))
        o.scale=bs
sm_label('CASING',(-1.95,5.0,11.0),(-1.4,5.5,9.8))
sm_label('BURST CHARGE',(2.1,5.0,11.35),(0.5,5.55,9.7))
sm_label('PELLETS = METAL SALT',(0.3,4.9,6.85),(1.05,5.3,7.7),size=0.34)
# bridge: pellets fully lit -> normal-speed mini bursts into Strontium beat
anim_burst(burst_mesh('smbridgeR',(-0.7,10.5,10.6),2.4,RED,150,71),20.35,21.05,22.3)
anim_burst(burst_mesh('smbridgeG',(1.4,10.5,11.2),2.4,GREEN,150,72),20.55,21.25,22.4)
anim_burst(burst_mesh('smbridgeY',(0.3,11,9.6),2.1,YEL,140,73),20.75,21.45,22.5)

# ---------------- camera: closer, barangay fills lower 2/3, people readable ----------------
cam_data=bpy.data.cameras.new('cam'); cam_data.lens=26
cam=bpy.data.objects.new('cam',cam_data); link(cam); sc.camera=cam
def cam_key(t,loc,look):
    cam.location=loc
    d=Vector(look)-Vector(loc)
    cam.rotation_euler=d.to_track_quat('-Z','Y').to_euler()
    cam.keyframe_insert('location',frame=F(t))
    cam.keyframe_insert('rotation_euler',frame=F(t))
cam_key(0.0,(-0.25,-11.4,2.3),(-0.2,4,5.1))
cam_key(4.6,(0.15,-10.0,3.0),(0,4,5.3))
cam_key(5.2,(0.35,-8.6,4.15),(0.15,-1,4.6))    # push to cutaway
cam_key(10.7,(0.2,-8.0,4.4),(0.15,-1,4.7))
cam_key(11.3,(0.1,-10.6,3.6),(0.2,4,5.6))      # slow-mo: barangay context, shell rises
cam_key(13.8,(0.3,-5.2,5.2),(0.3,4.8,7.6))     # follow shell up, push in
cam_key(15.2,(0.3,-4.3,7.7),(0.3,5.6,9.25))     # close on casing burst (rooftops below)
cam_key(19.6,(0.5,-5.0,8.0),(0.3,5.6,9.15))     # pellets spread/ignite, slight pull
cam_key(21.6,(0.1,-10.8,4.4),(-0.2,7,7.2))     # ramp back to normal speed, pull out
cam_key(22.4,(0.1,-11.6,4.1),(-0.4,7,7.0))     # color beats tilt up
cam_key(29.4,(0.7,-11.1,4.3),(0.4,7,7.4))
cam_key(34.2,(0.1,-12.3,3.9),(0,7,6.8))        # finale
cam_key(38.6,(0.1,-12.4,3.5),(0,5,5.7))        # payoff
cam_key(43.8,(-1.2,-13.2,3.7),(0.4,4,5.1))     # safety farther
cam_key(48.4,(-0.25,-11.4,2.3),(-0.2,4,5.1))    # outro = shot 1 (loop)
cam_key(56.0,(-0.25,-11.4,2.3),(-0.2,4,5.1))

# compositor glare
if hasattr(sc,'compositing_node_group'):
    # Blender 5.x: compositor is a node group, options are node inputs
    nt=bpy.data.node_groups.new('PaputokComp','CompositorNodeTree')
    sc.compositing_node_group=nt
    nt.interface.new_socket(name='Image', in_out='OUTPUT', socket_type='NodeSocketColor')
    rl=nt.nodes.new('CompositorNodeRLayers')
    gl=nt.nodes.new('CompositorNodeGlare')
    try:
        gl.inputs['Type'].default_value='Bloom'; gl.inputs['Quality'].default_value='Medium'
        gl.inputs['Threshold'].default_value=0.6; gl.inputs['Size'].default_value=0.75
    except Exception as e:
        print('glare setup note:',e)
    comp=nt.nodes.new('NodeGroupOutput')
    nt.links.new(rl.outputs['Image'],gl.inputs['Image'])
    nt.links.new(gl.outputs['Image'],comp.inputs['Image'])
else:
    # Blender 4.x legacy compositor
    sc.use_nodes=True
    nt=sc.node_tree
    for n in list(nt.nodes): nt.nodes.remove(n)
    rl=nt.nodes.new('CompositorNodeRLayers')
    gl=nt.nodes.new('CompositorNodeGlare')
    try:
        gl.glare_type='BLOOM'; gl.quality='MEDIUM'; gl.threshold=0.6; gl.size=7
    except Exception as e:
        print('glare setup note:',e)
    comp=nt.nodes.new('CompositorNodeComposite')
    nt.links.new(rl.outputs['Image'],gl.inputs['Image'])
    nt.links.new(gl.outputs['Image'],comp.inputs['Image'])

sc.render.image_settings.file_format='PNG'
if '--frames' in argv:
    times=[float(x) for x in opt('--frames','2').split(',')]
    for t in times:
        sc.frame_set(F(t))
        sc.render.filepath=os.path.join(OUT,f'frame_{t:05.1f}.png')
        t_start=time.time(); bpy.ops.render.render(write_still=True)
        print(f'RENDERED t={t} frame={F(t)} secs={time.time()-t_start:.1f}',flush=True)
elif '--framelist' in argv:
    for fr in [int(x) for x in opt('--framelist','1').split(',')]:
        sc.frame_set(fr)
        sc.render.filepath=os.path.join(OUT,f'f_{fr:05d}.png')
        t_start=time.time(); bpy.ops.render.render(write_still=True)
        print(f'RENDERED frame={fr} secs={time.time()-t_start:.1f}',flush=True)
elif '--range' in argv:
    i=argv.index('--range'); a,b=int(argv[i+1]),int(argv[i+2])
    for fr in range(a,b+1):
        sc.frame_set(fr)
        sc.render.filepath=os.path.join(OUT,f'f_{fr:05d}.png')
        t_start=time.time(); bpy.ops.render.render(write_still=True)
        print(f'RENDERED frame={fr} secs={time.time()-t_start:.1f}',flush=True)
print('SCENE_DONE objects=',len(bpy.data.objects))
