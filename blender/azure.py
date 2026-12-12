"""Build the independent Blender 5.3 Cycles edition in background mode."""
import bpy as b, numpy as np, sys
from math import pi, sin, cos, radians
from pathlib import Path
from mathutils import Vector

ROOT = Path(__file__).resolve().parent
args = sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
draft = '--draft' in args
if not b.app.background: raise RuntimeError("Run from the command line with --background")
if not draft:
    import json
    score=np.load(args[0])
    features=score['features']
    music = Path(str(score['music']))
    assert music.is_file()
b.ops.wm.read_factory_settings(use_empty=True)
s = b.context.scene
s.render.engine='CYCLES'
p=b.context.preferences.addons['cycles'].preferences
if any(x.type=='OPTIX' for x in p.get_devices_for_type('OPTIX')):
    p.compute_device_type='OPTIX'
    for d in p.devices: d.use=d.type=='OPTIX'
    s.cycles.device='GPU'
s.cycles.samples=48
s.cycles.use_denoising=True
s.cycles.max_bounces=3
s.cycles.sample_clamp_indirect=2
s.render.resolution_x=1920
s.render.resolution_y=1080
s.render.fps=60
s.frame_end=4800 if draft else len(features)
s.render.filepath='//frames/Azure_'
s.render.image_settings.file_format='PNG'
s.render.image_settings.color_depth='16'
s.view_settings.look='AgX - Medium High Contrast'
s.render.use_motion_blur=True
s.render.motion_blur_shutter=.34
rng=np.random.default_rng(177)
def collection(name):
    c=b.data.collections.new(name)
    s.collection.children.link(c)
    return c
core=collection('01   /   Pelagos   •   planetary system')
orbit=collection('02   /   Caelum   •   ice streams')
sky=collection('03   /   Lyra   •   stellar field')
stage=collection('04   /   Observatory   •   camera + light')

def obj(name,group,data=None,parent=None,pos=(0,0,0)):
    o=b.data.objects.new(name,data)
    group.objects.link(o)
    o.parent=parent
    o.location=pos
    if not data: o.empty_display_size=.16
    return o

# Helpers preserve a spread-out, editable node graph.
def node(t,kind,x,y,values=None,label=''):
    n=t.nodes.new(kind)
    n.location=(x,y)
    n.label=label
    for k,v in (values or {}).items():
        if isinstance(v,b.types.NodeSocket): t.links.new(v,n.inputs[k])
        else: n.inputs[k].default_value=v
    return n
def shader(t,kind,*a,**kw): return node(t,'ShaderNode'+kind,*a,**kw)
def material(name):
    m=b.data.materials.new(name)
    m.use_nodes=True
    t=m.node_tree
    t.nodes.clear()
    return m,t
def ramp(t,x,y,fac,stops,label=''):
    a=shader(t,'ValToRGB',x,y,{0:fac},label)
    e=a.color_ramp.elements
    e.remove(e[1])
    for i,(f,c) in enumerate(stops):
        u=e.new(f) if i else e[0]
        u.position=f
        u.color=(*c,1)
    return a.outputs[0]
def mix(t,x,y,f,a,c,blend='MIX',label=''):
    n=shader(t,'MixRGB',x,y,{0:f,1:a,2:c},label)
    n.blend_type=blend
    return n.outputs[0]
def noise(t,x,y,uv,scale,detail,rough,dist=0):
    return shader(t,'TexNoise',x,y,{0:uv,'Scale':scale,'Detail':detail,'Roughness':rough,'Distortion':dist})
def emissive(name,color,power):
    m,t=material(name)
    n=shader(t,'Emission',0,0,{0:(*color,1),1:power})
    shader(t,'OutputMaterial',250,0,{0:n.outputs[0]})
    return m,n.inputs[1]
def sphere(name,r,mat,at=(0,0,0),sub=6):
    b.ops.mesh.primitive_ico_sphere_add(subdivisions=sub,radius=r,location=at)
    a=b.context.object
    a.name=name
    for c in list(a.users_collection): c.objects.unlink(a)
    core.objects.link(a)
    a.data.materials.append(mat)
    for face in a.data.polygons: face.use_smooth=True
    return a

# Deep-sky gas filaments / angular noise in world space
w=s.world=b.data.worlds.new('Lyra   /   Dust lanes')
w.use_nodes=True
t=w.node_tree
t.nodes.clear()
uv=shader(t,'TexCoord',-1150,0).outputs['Normal']
gas=noise(t,-900,0,uv,2.3,9,.64,1.45)
fine=noise(t,-900,-450,uv,7,7,.65,.6)
gasfac=mix(t,-630,0,.31,gas.outputs[0],fine.outputs[0])
skycol=ramp(t,-350,0,gasfac,[(.34,(.0004,.0006,.002)),(.44,(.001,.003,.012)),(.505,(.004,.014,.045)),(.56,(.034,.023,.11)),(.608,(.026,.145,.26)),(.67,(.48,.24,.17))])
bg=shader(t,'Background',0,0,{0:skycol,1:.8})
shader(t,'OutputWorld',250,0,{0:bg.outputs[0]})

m,t=material('Abyss   /   basalt, sapphire shelf, ion channels')
uv=shader(t,'TexCoord',-1750,0).outputs['Object']
land=noise(t,-1510,300,uv,2.1,11,.61,.44)
rock=noise(t,-1510,-160,uv,47,6,.7,.26)
elev=mix(t,-1260,310,.14,land.outputs[0],rock.outputs[0],label='Continental elevation')
albedo=ramp(t,-970,500,elev,[(.41,(.001,.007,.028)),(.49,(.004,.047,.12)),(.506,(.025,.21,.28)),(.512,(.038,.064,.081)),(.56,(.13,.18,.24)),(.61,(.57,.71,.83))],'Ocean to ice')
warp=mix(t,-1250,-110,.24,uv,land.outputs[1],'ADD')
v=shader(t,'TexVoronoi',-1000,-140,{'Vector':warp,'Scale':5.4})
v.feature='DISTANCE_TO_EDGE'
crack=ramp(t,-755,-130,v.outputs[0],[(0,(.22,.7,1)),(.009,(.014,.18,.42)),(.024,(0,0,0))],'Subduction')
shore=ramp(t,-660,520,elev,[(.45,(0,0,.001)),(.492,(0,.051,.09)),(.504,(.03,.54,.89)),(.509,(.001,.063,.12)),(.513,(0,0,.001))],'Luminous shallows')
gate=ramp(t,-975,-610,rock.outputs[0],[(.36,(.003,.003,.003)),(.54,(.07,.13,.2)),(.65,(1,1,1))])
fissure=mix(t,-420,-190,1,crack,gate,'MULTIPLY')
em=mix(t,-140,250,1,shore,fissure,'ADD')
bump=shader(t,'Bump',-130,-200,{'Height':elev,'Strength':.53,'Distance':.078})
surf=shader(t,'BsdfPrincipled',180,440,{'Base Color':albedo,'Roughness':.47,'Metallic':.19,'Normal':bump.outputs[0],'Emission Color':em,'Emission Strength':1.3})
shader(t,'OutputMaterial',550,440,{0:surf.outputs[0]})
planet=sphere('Pelagos   /   Lithosphere',1,m,sub=7)
planet.rotation_euler[1]=-.32
# Independent rotating cloud shell
m,t=material('Cirrus   /   wind shear')
uv=shader(t,'TexCoord',-1000,0).outputs['Object']
n=noise(t,-740,0,uv,3.8,11,.63,1.44)
cover=ramp(t,-450,0,n.outputs[0],[(.518,(0,0,0)),(.58,(.28,.28,.28)),(.665,(1,1,1))])
thin=shader(t,'BsdfTransparent',-140,180)
cloud=shader(t,'BsdfDiffuse',-140,-65,{0:(.67,.85,1,1)})
out=shader(t,'MixShader',90,0,{0:cover,1:thin.outputs[0],2:cloud.outputs[0]})
shader(t,'OutputMaterial',340,0,{0:out.outputs[0]})
clouds=sphere('Cirrus   /   Upper atmosphere',1.009,m)
m,t=material('Mesosphere   /   cyan limb')
edge=shader(t,'LayerWeight',-740,0,{'Blend':.5}).outputs['Facing']
a=ramp(t,-535,5,edge,[(.5,(0,0,0)),(.79,(.015,.15,.45)),(.92,(.048,.49,1)),(1,(.001,.007,.018))])
glow=shader(t,'Emission',-185,0,{0:a,1:2.2})
tr=shader(t,'BsdfTransparent',-185,220)
add=shader(t,'AddShader',85,100,{0:tr.outputs[0],1:glow.outputs[0]})
shader(t,'OutputMaterial',330,100,{0:add.outputs[0]})
limb=sphere('Mesosphere   /   Limb glow',1.033,m)
limb.visible_shadow=False
limb.visible_diffuse=False
m,t=material('Nix   /   silver regolith')
uv=shader(t,'TexCoord',-830,0).outputs['Generated']
reg=noise(t,-610,0,uv,8,8,.64)
bump=shader(t,'Bump',-380,0,{'Height':reg.outputs[0],'Strength':.58,'Distance':.014})
moon=shader(t,'BsdfPrincipled',-140,0,{'Base Color':(.25,.3,.36,1),'Normal':bump.outputs[0]})
shader(t,'OutputMaterial',175,0,{0:moon.outputs[0]})
sphere('Nix   /   inner moon',.128,m,(-1.75,1.2,.79),5)
sphere('Kerberos   /   distant moon',.067,m,(2.46,3,-.78),4)
# Geometry nodes reuse a single faceted crystal for each field.
def scatter(name,group,parent,pos,radii,mat):
    mesh=b.data.meshes.new(name)
    mesh.from_pydata(pos.tolist(),[],[])
    a=mesh.attributes.new('grain','FLOAT','POINT')
    a.data.foreach_set('value',radii.astype('f'))
    o=obj(name,group,mesh,parent)
    mod=o.modifiers.new('Facets','NODES')
    t=mod.node_group=b.data.node_groups.new(name,'GeometryNodeTree')
    for side in ['INPUT','OUTPUT']:
        t.interface.new_socket(name='Geometry',in_out=side,socket_type='NodeSocketGeometry')
    pts=node(t,'NodeGroupInput',-400,250)
    ico=node(t,'GeometryNodeMeshIcoSphere',-610,0,{'Subdivisions':1})
    assign=node(t,'GeometryNodeSetMaterial',-385,0,{0:ico.outputs[0],'Material':mat})
    grain=node(t,'GeometryNodeInputNamedAttribute',-375,-230,{'Name':'grain'})
    inst=node(t,'GeometryNodeInstanceOnPoints',-110,240,{0:pts.outputs[0],'Instance':assign.outputs[0],'Scale':grain.outputs[0]})
    node(t,'NodeGroupOutput',170,235,{0:inst.outputs[0]})
    o.visible_diffuse=False
    o.visible_glossy=False
    return o
tilt=obj('Inclination',orbit)
tilt.rotation_euler=(.20,-.32,0)
spokes=[]
silver,t=material('Glacier   /   ice grains')
ice=shader(t,'BsdfPrincipled',0,0,{'Base Color':(.31,.58,.8,1),'Metallic':.24,'Emission Color':(.08,.23,.42,1),'Emission Strength':.52})
shader(t,'OutputMaterial',255,0,{0:ice.outputs[0]})
aqua,ap=emissive('Aurora   /   cyan',(.1,.65,1),3)
amber,wp=emissive('Perihelion   /   amber',(1,.48,.16),4)
silverline,sp=emissive('Frost   /   silver',(.57,.83,1),1)
for i,(rad,width,num,mat) in enumerate([(1.46,.03,11000,silver),(1.63,.022,11000,silver),(1.75,.064,43000,silver),(1.86,.016,7700,silverline),(2.02,.036,8000,silver),(2.27,.092,12500,silver),(2.42,.052,720,amber),(1.79,.13,1400,aqua)]):
    a=rng.uniform(0,2*pi,num)
    r=rad+width*rng.normal(size=num)
    r+=.006*np.sin(r*338.)
    z=rng.normal(0,.005 if i<5 else .034,num)
    pos=np.column_stack((r*np.cos(a),r*np.sin(a),z))
    size=.00105+.0046*rng.random(num)**4
    o=scatter(f'{rad:.2f}   /   ice belt',orbit,tilt,pos,size,mat)
    spokes.append((o,rad))
for j,(mat,num) in enumerate([(silverline,9900),(amber,1420),(aqua,2250)]):
    d=rng.uniform(6,38,num)
    pos=np.column_stack((rng.uniform(-.85,.85,num)*d,d,rng.uniform(-.55,.55,num)*d))
    size=(d+9)*(.000107+.00059*rng.random(num)**8)
    scatter(f'Lyra {j+1}   /   stellar field',sky,None,pos,size,mat)

def arcs(name,mat,num,r0,r1,width):
    cu=b.data.curves.new(name,'CURVE')
    cu.dimensions='3D'
    cu.bevel_depth=width
    cu.bevel_resolution=0
    cu.materials.append(mat)
    for i in range(num):
        radius=rng.uniform(r0,r1)
        start=rng.uniform(0,2*pi)
        arc=rng.uniform(.4,4.5)
        z0=rng.uniform(-.019,.019)
        c=cu.splines.new('POLY')
        c.points.add(191)
        for k,v in enumerate(c.points):
            f=k/191
            a=start+arc*f
            v.co=(radius*cos(a),radius*sin(a),z0+.007*sin(7*a),1)
            v.radius=.07+sin(f*pi)**2
    o=obj(name,orbit,cu,tilt)
    spokes.append((o,(r0+r1)*.5))
arcs('Orbit   /   plasma',aqua,18,1.35,1.7,.0018)
arcs('Orbit   /   dust',silverline,31,1.63,2.34,.0011)
arcs('Orbit   /   ember',amber,9,2.31,2.66,.0013)
arcs('Orbit   /   halo',aqua,8,2.6,2.8,.00087)
# Stage
def area(name,pos,watts,color,size):
    l=b.data.lights.new(name,'AREA')
    l.shape='DISK'
    l.size=size
    l.color=color
    l.energy=watts
    o=obj(name,stage,l,pos=pos)
    o.rotation_euler=(-Vector(pos)).to_track_quat('-Z','Y').to_euler()
    return l
key=area('Dawn',(-4,1.8,3.4),1380,(.63,.83,1),1.8)
rim=area('Ember',(3,3.2,.35),880,(1,.52,.24),1.15)
fill=area('Zenith',(2,-3.7,-.2),32,(.27,.53,1),4)
target=obj('Focus',stage)
cam=s.camera=obj('Surveyor',stage,b.data.cameras.new('Orbital dolly'),pos=(0,-9,.72))
cam.data.lens=54
cam.data.dof.use_dof=True
cam.data.dof.focus_object=target
cam.data.dof.aperture_fstop=4.5
con=cam.constraints.new('TRACK_TO')
con.target=target
con.track_axis='TRACK_NEGATIVE_Z'
con.up_axis='UP_Y'
t=s.compositing_node_group=b.data.node_groups.new('Azure   /   optics','CompositorNodeTree')
t.interface.new_socket(name='Image',in_out='OUTPUT',socket_type='NodeSocketColor')
layer=node(t,'CompositorNodeRLayers',-300,0)
gl=node(t,'CompositorNodeGlare',0,0,{0:layer.outputs[0],'Type':'Fog Glow','Threshold':1.12,'Strength':.47,'Size':.43})
node(t,'NodeGroupOutput',300,0,{0:gl.outputs[0]})
if '--preview' in args:
    s.cycles.samples=6
    s.render.resolution_percentage=50
    s.render.filepath=str(ROOT/'draft.png')
    b.ops.render.render(write_still=True)


def animate(o,prop,val,i):
    setattr(o,prop,val)
    o.keyframe_insert(data_path=prop,frame=i+1)
def keyframe(socket,val,i): animate(socket,'default_value',float(val),i)
if not draft:
    sc=s.sequence_editor_create()
    strip=sc.strips.new_sound('Soundtrack / 48 kHz',str(music),1,1)
    s.sync_mode='AUDIO_SYNC'
    for sec,label in json.loads(str(score['sections'])):
        s.timeline_markers.new(label,frame=round(sec*60)+1)
    # Preserve attacks at native 60 Hz; sample slow channels separately.
    def steps(n): return sorted(set(range(0,len(features),n)) | {len(features)-1})
    for i in steps(1):
        sub,bass,lo,mid,hi,air,top,energy,beat,hit,pitch,peak,*_=features[i]
        keyframe(surf.inputs['Emission Strength'],.24+.47*bass+.48*sub+.48*beat+.31*peak,i)
        keyframe(glow.inputs[1],.88+.53*energy+1.07*beat+.86*top,i)
        keyframe(ap,.72+mid*1.43+peak*1.3+1.1*hit,i)
        keyframe(wp,1.5+1.4*hi+2.7*air+1.8*beat,i)
        keyframe(sp,.35+air*.68+.39*hi,i)
    for i in steps(12):
        t=i/60
        phase=features[i,14]
        animate(planet,'rotation_euler',(0,-.32,.027*t+.015*phase),i)
        animate(clouds,'rotation_euler',(0,-.32,.042*t+.018*phase),i)
        for o,rad in spokes:
            animate(o,'rotation_euler',(0,0,(.17*t+.27*phase)/rad**1.5),i)
    for i in steps(30):
        t=i/60
        q=i/max(1,len(features)-1)
        level=features[max(0,i-72):i+73,11].mean()
        low=features[max(0,i-72):i+73,2].mean()
        animate(tilt,'rotation_euler',(.145+.092*sin(t*.17)+.08*low,-.29-.13*cos(t*.125),0),i)
        animate(key,'energy',float(1200*(.1+.9*min(1,t/6))+340*level),i)
        animate(rim,'energy',float(420+620*level),i)
        keyframe(bg.inputs[1],.36+.49*low,i)
        # Smooth approach and retreat. Maintain a safe minimum radius past the rings.
        distance=np.interp(q,np.array([0,10,25,34,37,47,55,62,70,80])/80,[11.6,9.35,8.1,5.6,9.8,7.9,6.6,9.5,9,13.7])
        az=.34*sin(t*.139-.38)
        animate(cam,'location',(distance*sin(az),-distance*cos(az),.55+.9*sin(.19*t)+.46*level),i)
    s.frame_set(min(s.frame_end,2161))
    for screen in b.data.screens:
        for area in screen.areas:
            if area.type=='VIEW_3D':
                v=area.spaces.active
                v.region_3d.view_perspective='CAMERA'
                v.overlay.show_overlays=False
                v.shading.color_type='MATERIAL'
    b.ops.object.select_all(action='DESELECT')
    b.context.view_layer.objects.active=planet
    planet.select_set(True)
    b.ops.file.pack_all()
    assert strip.sound.packed_file, "Audio not packed"
    strip.sound.filepath='//soundtrack.wav'
    b.ops.wm.save_as_mainfile(filepath=args[1],compress=True,relative_remap=False)
