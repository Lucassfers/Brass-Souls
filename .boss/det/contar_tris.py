import bpy, sys, os
files=sys.argv[sys.argv.index("--")+1:]
for path in files:
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.fbx(filepath=path, use_anim=False)
    total=0
    for obj in bpy.context.scene.objects:
        if obj.type == "MESH":
            mesh=obj.data
            mesh.calc_loop_triangles()
            total += len(mesh.loop_triangles)
    print("TRIS", os.path.basename(path), total)
