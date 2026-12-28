import bpy, math, sys, json, os, numpy as np
from pathlib import Path
from mathutils import Vector, Quaternion, Matrix
name=sys.argv[sys.argv.index('--')+1]; view=sys.argv[sys.argv.index('--')+2]
P=Path(__file__).parent
bpy.ops.object.select_all(action='SELECT');bpy.ops.object.delete(use_global=False)
data=np.load(name+'.npz');V=data['v'];N=list(data['names']);origin=data['origin'];meta=json.loads(Path(name+'.json').read_text())
ref=np.array([origin[0],-1580,origin[2]],float)
def trans(p):p=np.array(p)-ref;return (float(p[0]),float(-p[2]),float(p[1]))
def col(p):return (p[0],-p[2],p[1])
texroot=(P.parent/'v24/textures/assets/minecraft/textures/block').absolute()
modeltex=P/'resource_overlay/assets/aracaju/textures/item';oldtex=P.parent/'v25/resource_overlay/assets/aracaju/textures/item'
mats={}
pal={'smooth_sandstone':(0.82,.64,.34),'sandstone':(.72,.58,.35),'smooth_quartz':(.90,.89,.83),'gold_block':(.95,.60,.06),'orange_terracotta':(.64,.22,.07),'yellow_terracotta':(.82,.61,.18),'brown_terracotta':(.32,.13,.06),'red_terracotta':(.5,.12,.08),'red_wool':(.72,.035,.025),'blue_wool':(.04,.18,.65),'lime_terracotta':(.30,.46,.10),'water':(.02,.24,.31),'grass_block':(.1,.30,.055),'lightning_rod':(.72,.32,.12),'light_gray_concrete':(.55,.55,.55),'white_concrete':(.86,.85,.82),'yellow_wool':(.95,.75,.03),'pink_wool':(.85,.13,.31),'gray_stained_glass':(.25,.25,.25),'white_stained_glass':(.88,.9,.91)}
pal.update({'dark_oak_planks':(.26,.12,.045),'spruce_planks':(.47,.25,.10),'oak_planks':(.54,.34,.15),'white_wool':(.92,.89,.82),'light_gray_wool':(.66,.65,.59),'cyan_wool':(.08,.38,.43),'brown_terracotta':(.34,.18,.09),'terracotta':(.55,.28,.16),'bricks':(.55,.24,.14),'smooth_stone':(.48,.48,.46),'quartz_block':(.88,.86,.8),'white_concrete':(.82,.83,.80),'gray_stained_glass':(.28,.29,.30),'brown_stained_glass':(.31,.18,.09),'black_concrete':(.009,.012,.014),'azalea_leaves':(.18,.37,.09),'iron_block':(.72,.74,.72),'smooth_sandstone':(.78,.67,.47)})
def mat(n):
 if n in mats:return mats[n]
 m=bpy.data.materials.new(n);m.use_nodes=True;nt=m.node_tree;bs=nt.nodes.get('Principled BSDF');base=pal.get(n,(.23,.36,.15) if 'leaves' in n else (.42,.42,.42));bs.inputs['Base Color'].default_value=(*base,1);bs.inputs['Roughness'].default_value=.82
 path=texroot/(n+'.png')
 if (modeltex/(n+'.png')).exists():path=modeltex/(n+'.png')
 elif (oldtex/(n+'.png')).exists():path=oldtex/(n+'.png')
 if not path.exists():
  for alt in [n.replace('_slab',''),n.replace('_stairs',''),n.replace('smooth_',''),n.replace('_wood','_log'),n.replace('_fence','_planks'),n.replace('_wall',''),n.replace('_pane','')]:
   pp=texroot/(alt+'.png')
   if pp.exists():path=pp;break
 if path.exists() and ('glass' not in n or n.startswith('city_') or n in ('glass','glass_hi')) and n!='water':
  tex=nt.nodes.new('ShaderNodeTexImage');tex.image=bpy.data.images.load(str(path),check_existing=True);tex.interpolation='Closest';nt.links.new(tex.outputs['Color'],bs.inputs['Base Color'])
 if 'glass' in n and not n.startswith('city_') and n not in ('glass','glass_hi'):
  out=nt.nodes.get('Material Output');tr=nt.nodes.new('ShaderNodeBsdfTransparent');tr.inputs['Color'].default_value=(.82,.88,.92,1)
  mix=nt.nodes.new('ShaderNodeMixShader');mix.inputs[0].default_value=.77;nt.links.new(bs.outputs[0],mix.inputs[1]);nt.links.new(tr.outputs[0],mix.inputs[2]);nt.links.new(mix.outputs[0],out.inputs[0]);bs.inputs['Roughness'].default_value=.13
 if n=='water':bs.inputs['Roughness'].default_value=.19;bs.inputs['Metallic'].default_value=.12;bs.inputs['Base Color'].default_value=(.018,.085,.19,1)
 mats[n]=m;return m
# Actual exposed block faces; opaque neighbors occlude, glass treated separately.
transparent=np.array([('glass' in n or n=='water') for n in N])
faces={}
# winding in original Minecraft xyz then reverse conversion since transform is rotation determinant positive
corners={
 (0,-1):[(0,0,0),(0,0,1),(0,1,1),(0,1,0)],
 (0,1):[(1,0,0),(1,1,0),(1,1,1),(1,0,1)],
 (1,-1):[(0,0,0),(1,0,0),(1,0,1),(0,0,1)],
 (1,1):[(0,1,0),(0,1,1),(1,1,1),(1,1,0)],
 (2,-1):[(0,0,0),(0,1,0),(1,1,0),(1,0,0)],
 (2,1):[(0,0,1),(1,0,1),(1,1,1),(0,1,1)]}
for ax in range(3):
 for sign in [-1,1]:
  nb=np.roll(V,-sign,axis=ax);idx=[slice(None)]*3;idx[ax]=-1 if sign==1 else 0;nb[tuple(idx)]=0
  use=(V!=0)&((nb==0)|(transparent[nb]&(V!=nb)))
  for k in np.unique(V[use]):
   loc=np.argwhere(use&(V==k));arr=np.array(corners[(ax,sign)],float);p=loc[:,None,:]+arr[None,:,:]+origin-ref
   p=p[:,:,[0,2,1]];p[:,:,1]*=-1
   faces.setdefault(N[k],[]).append(p.reshape(-1,3))
# Additional saved block-display geometry, including all curated fine detail.
cube_orig=np.asarray([v for c in corners.values() for v in c],float)
def quatmat(q):return np.array(Quaternion((q[3],q[0],q[1],q[2])).to_matrix())
for e in meta['entities']:
 p=np.array(e['p']);t=np.array(e['t']);s=np.array(e['s']);R=quatmat(e['q']);Q=quatmat(e['qr']) if e['qr'] else np.eye(3)
 a=(R@(s[:,None]*(Q@cube_orig.T))).T+t+p-ref
 a=a[:,[0,2,1]];a[:,1]*=-1;faces.setdefault(e['b'],[]).append(a)
for n,parts in faces.items():
 verts=np.concatenate(parts);count=len(verts)//4
 f=np.arange(len(verts)).reshape(count,4).tolist()
 mesh=bpy.data.meshes.new(n);mesh.from_pydata(verts.tolist(),[],f);mesh.materials.append(mat(n));mesh.update()
 uv=mesh.uv_layers.new(name='Texture');uvdata=np.tile(np.array([(0.,0.),(1.,0.),(1.,1.),(0.,1.)],np.float32),(count,1)).reshape(-1);uv.data.foreach_set('uv',uvdata)
 obj=bpy.data.objects.new(n,mesh);bpy.context.collection.objects.link(obj)
# Text displays are read from the save (offline font approximates game font).
for e in meta['texts']:
 try: txt=json.loads(e['text'])
 except:continue
 if not isinstance(txt,dict) or not txt.get('text'):continue
 curve=bpy.data.curves.new('sign','FONT');curve.body=txt['text'];curve.align_x='CENTER';curve.size=float(e['scale'][0])*.28;curve.extrude=.002
 ob=bpy.data.objects.new('sign_'+txt['text'],curve);bpy.context.collection.objects.link(ob)
 ob.location=trans(e['p']);ob.rotation_euler=(math.pi/2,0,-math.radians(e['r'][0]))
 color=txt.get('color','white');curve.materials.append(mat('blue_wool' if color=='blue' else 'black_concrete' if color=='dark_gray' else 'white_concrete'))
# Sky, direct sunshine, practical room lighting.
sc=bpy.context.scene;sc.render.engine='CYCLES';sc.cycles.samples=24;sc.cycles.max_bounces=5;sc.cycles.diffuse_bounces=3;sc.cycles.use_denoising=False
world=bpy.data.worlds.new('Tropical sky') if bpy.data.worlds.get('Tropical sky') is None else bpy.data.worlds['Tropical sky'];sc.world=world;world.use_nodes=True
nt=world.node_tree;sky=nt.nodes.new('ShaderNodeTexSky');sky.sky_type='NISHITA';sky.sun_elevation=math.radians(47);sky.sun_rotation=math.radians(138);sky.sun_disc=False;nt.links.new(sky.outputs[0],nt.nodes['Background'].inputs[0]);nt.nodes['Background'].inputs['Strength'].default_value=.38
bg=nt.nodes.new('ShaderNodeBackground');bg.inputs['Color'].default_value=(.16,.43,.83,1);bg.inputs['Strength'].default_value=.8
lp=nt.nodes.new('ShaderNodeLightPath');mx=nt.nodes.new('ShaderNodeMixShader');nt.links.new(lp.outputs['Is Camera Ray'],mx.inputs[0]);nt.links.new(nt.nodes['Background'].outputs[0],mx.inputs[1]);nt.links.new(bg.outputs[0],mx.inputs[2]);nt.links.new(mx.outputs[0],nt.nodes['World Output'].inputs[0])
def light(typ,n,loc,energy,color,size=1):
 data=bpy.data.lights.new(n,typ);data.energy=energy;data.color=color
 if typ=='POINT':data.shadow_soft_size=size
 if typ=='AREA':data.shape='DISK';data.size=size
 ob=bpy.data.objects.new(n,data);bpy.context.collection.objects.link(ob);ob.location=trans(loc);return ob
sun=light('SUN','Sun',(6000,-1500,-11550),2.1,(1.,.86,.68));sun.rotation_euler=(math.radians(24),math.radians(-38),math.radians(-26));sun.data.angle=math.radians(5)
# Camera positions and target from the actual export metadata.
p,t,lens=meta['cam'],meta['target'],meta['lens']
selected=[]
for x,y,z in sorted(meta['lights'],key=lambda a:(a[0]-p[0])**2+(a[2]-p[2])**2):
 if (x-p[0])**2+(z-p[2])**2>18**2:continue
 if not any((x-a)**2+(z-c)**2+(y-b)**2<12 for a,b,c in selected):
  selected.append((x,y,z))
 if len(selected)>=22:break
for i,xyz in enumerate(selected):light('POINT','Room light '+str(i),(xyz[0]+.5,xyz[1]+.5,xyz[2]+.5),90,(1.,.84,.66),.35)
if meta['kind']=='interior':
 ob=light('AREA','Soft camera fill',p,220,(1.,.90,.80),2.1);ob.rotation_euler=(Vector(trans(t))-ob.location).to_track_quat('-Z','Y').to_euler()
bpy.ops.object.camera_add(location=trans(p));cam=bpy.context.object;cam.rotation_euler=(Vector(trans(t))-cam.location).to_track_quat('-Z','Y').to_euler();cam.data.lens=lens;cam.data.clip_end=350;sc.camera=cam
sc.render.resolution_x=1500;sc.render.resolution_y=1000;sc.render.resolution_percentage=100
sc.view_settings.view_transform='AgX';sc.view_settings.look='AgX - Medium High Contrast';sc.view_settings.exposure=.18
sc.render.image_settings.file_format='PNG';sc.render.filepath=str(P/('Aracaju_v2.6_'+view+'.png'));bpy.ops.render.render(write_still=True)
