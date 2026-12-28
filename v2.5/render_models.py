import bpy,json,math,sys
from pathlib import Path
from mathutils import Vector
P=Path(__file__).parent
bpy.ops.object.select_all(action='SELECT');bpy.ops.object.delete(use_global=False)
models=json.loads((P/'model_geometry.json').read_text())
# Geometry exactly matches the resource-pack cuboid positions.
colors={'rubber':(27,30,31),'rim':(173,180,185),'hub':(85,89,92),'glass':(44,79,91),'glass_hi':(123,181,190),'black':(27,38,44),'white':(230,235,230),'silver':(179,189,190),'light':(255,244,184),'tail':(213,34,32),'amber':(246,164,42),'teal':(30,143,147),'green':(72,144,72),'blue':(42,94,153),'red':(171,43,43),'cream':(230,208,163),'wood':(112,66,33),'wood_hi':(163,102,47),'horse':(137,80,43),'horse_dark':(66,41,30),'horse_light':(208,162,100),'rope':(119,87,61),'canvas':(244,227,187),'navy':(32,66,97),'orange':(231,110,43),'seat':(64,78,88),'asphalt':(66,71,73),'water':(51,114,137),'concrete':(166,165,157),'line':(228,225,199)}
colors.update({'destination':(42,43,35),'plate':(218,226,228),'bus_side':(23,107,112),'boat_side':(32,66,97)})
def mat(n):
 if n in bpy.data.materials:return bpy.data.materials[n]
 m=bpy.data.materials.new(n);m.diffuse_color=tuple((c/255)**2.2 for c in colors[n])+(1,);m.use_nodes=True
 p=m.node_tree.nodes.get('Principled BSDF');p.inputs['Base Color'].default_value=m.diffuse_color;p.inputs['Roughness'].default_value=.45 if n=='glass' else .75
 return m
def box(a,b,n,offset=(0,0,0)):
 # Minecraft x,y,z -> Blender x,z,y
 c=[(a[i]+b[i])/2+offset[i] for i in range(3)];s=[b[i]-a[i] for i in range(3)]
 bpy.ops.mesh.primitive_cube_add(size=1,location=(c[0],c[2],c[1]));o=bpy.context.object;o.scale=(s[0],s[2],s[1]);o.data.materials.append(mat(n))
for name,center in [('bus_teal',(-4.9,0,0)),('car_red',(-1.5,0,0)),('cart_0',(1.55,0,0)),('boat_orange',(5.05,.08,0))]:
 for e in models[name]:box(e['from'],e['to'],e['material'],center)
# Presentation plinth road and water share one scene; not a screenshot of the city.
box((-7.1,-.28,-4.5),(3.1,-.01,4.4),'asphalt')
box((3.1,-.28,-4.5),(7.3,-.03,4.4),'water')
box((2.9,-.05,-4.5),(3.16,.13,4.4),'concrete')
for x in (-3.15,.05):
 for z in (-3.8,-1.7,.4,2.5):box((x-.045,.001,z),(x+.045,.007,z+.9),'line')
world=bpy.context.scene.world;world.use_nodes=True;world.node_tree.nodes['Background'].inputs[0].default_value=(.22,.25,.32,1);world.node_tree.nodes['Background'].inputs[1].default_value=.55
bpy.ops.object.light_add(type='AREA',location=(-8,-8,14));bpy.context.object.data.energy=2500;bpy.context.object.data.shape='DISK';bpy.context.object.data.size=8
bpy.ops.object.light_add(type='SUN',location=(1,-4,10));bpy.context.object.rotation_euler=(math.radians(24),math.radians(-26),math.radians(-35));bpy.context.object.data.energy=2.2
bpy.ops.object.camera_add(location=(13,-19,16));cam=bpy.context.object;cam.rotation_euler=(Vector((0,0,1.05))-cam.location).to_track_quat('-Z','Y').to_euler();cam.data.type='ORTHO';cam.data.ortho_scale=18.6;bpy.context.scene.camera=cam
s=bpy.context.scene;s.render.engine='CYCLES';s.cycles.samples=48;s.cycles.use_denoising=False;s.render.resolution_x=1500;s.render.resolution_y=1000;s.render.resolution_percentage=100;s.render.image_settings.file_format='PNG';s.render.filepath=str(P/'vehicle_preview.png');bpy.ops.render.render(write_still=True)
