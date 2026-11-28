import bpy, sys, os
names=['SM_Casa_Pequena','SM_Casa_Grande','SM_Casa_Roda_Dagua','SM_Casa_Pequena_Destruida','SM_Casa_Grande_Destruida','SM_Casa_Roda_Dagua_Destruida','SM_Floreira','SM_Moinho_Vento']
for folder in sys.argv[sys.argv.index('--')+1:]:
 for name in names:
  bpy.ops.object.select_all(action='SELECT'); bpy.ops.object.delete(use_global=False)
  bpy.ops.import_scene.fbx(filepath=os.path.join(folder,name+'.fbx'))
  n=sum(sum(len(p.vertices)-2 for p in o.data.polygons) for o in bpy.context.scene.objects if o.type=='MESH')
  print('TRIS',os.path.basename(folder),name,n,flush=True)
