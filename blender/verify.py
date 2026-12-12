"""Run after loading a saved scene with Blender --background."""
import bpy as b
from pathlib import Path
s=b.context.scene
assert s.sequence_editor.strips[0].sound.packed_file
print(s.frame_end, len(b.data.actions), s.sequence_editor.strips[0].frame_final_duration)
assert abs(s.sequence_editor.strips[0].frame_final_duration-s.frame_end)<=1
assert s.render.fps==60
p=b.context.preferences.addons['cycles'].preferences
p.compute_device_type='OPTIX'
for d in p.get_devices_for_type('OPTIX'):
    d.use=d.type=='OPTIX'
    if d.use: print('GPU',d.name)
s.cycles.samples=12
s.render.resolution_percentage=50
for i in (301,2041,2161):
    s.frame_set(i)
    s.render.filepath=str(Path(__file__).resolve().parent/f'frame_{i}.png')
    print(i,tuple(s.camera.location),s.world.node_tree.nodes.get('Background').inputs[1].default_value)
    b.ops.render.render(write_still=True)
