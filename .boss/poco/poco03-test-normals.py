import bpy,bmesh,math
v=[(math.cos(i*math.tau/16),math.sin(i*math.tau/16),z) for z in (0,1) for i in range(16)]
f=[(i,i+16,(i+1)%16+16,(i+1)%16) for i in range(16)]
me=bpy.data.meshes.new('t'); me.from_pydata(v,[],f)
bm=bmesh.new(); bm.from_mesh(me)
bmesh.ops.recalc_face_normals(bm,faces=bm.faces)
bm.to_mesh(me);me.update()
print('INNER_DOT',[p.normal.x*p.center.x+p.normal.y*p.center.y for p in me.polygons])
