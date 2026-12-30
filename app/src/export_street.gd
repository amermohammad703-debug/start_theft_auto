extends SceneTree
## Read-only export of instantiated street meshes to independent renderer.
var world: Node3D
var path: String
var images: Dictionary={}
var batches: Dictionary={}
var boxes: Array[Vector3]=[]
var missing:=0
var grip_mix:=.98

func _initialize() -> void: run.call_deferred()
func texture_id(tex: Texture2D) -> int:
    if tex==null: return 0
    var id:=tex.get_instance_id()
    if images.has(id): return images[id]
    var pixels:=tex.get_image()
    if pixels==null: return 0
    if pixels.is_compressed() and pixels.decompress()!=OK: return 0
    if maxi(pixels.get_width(),pixels.get_height())>512:
        var q:=512./maxi(pixels.get_width(),pixels.get_height())
        pixels.resize(maxi(1,roundi(q*pixels.get_width())),maxi(1,roundi(q*pixels.get_height())),Image.INTERPOLATE_LANCZOS)
    var num:=images.size()+1
    if pixels.save_png(path+"/tex_%d.png"%num)!=OK: return 0
    images[id]=num
    return num

func collect(root3: Node,mode: int,local: Transform3D,mesh_root: Node3D) -> void:
    if root3 is Node3D and not root3.visible: return
    if mode==0 and (root3==world.sedan or root3==world.peter or root3 is Camera3D or root3 is GPUParticles3D or root3 is CPUParticles3D): return
    if root3 is MeshInstance3D:
        var m:=root3 as MeshInstance3D
        if m.mesh!=null and (m.layers & 0xFFFFF)!=0:
            var mesh: Mesh=m.mesh
            add_mesh(mesh,m,local*m.global_transform,mode)
    if root3 is MultiMeshInstance3D:
        var mm:=root3 as MultiMeshInstance3D
        if mm.multimesh!=null and not (mode==0 and mm.multimesh.mesh is BoxMesh and world.has_meta("port_box_batches")):
            var n:=mm.multimesh.visible_instance_count if mm.multimesh.visible_instance_count>=0 else mm.multimesh.instance_count
            for i in n: add_mesh(mm.multimesh.mesh,mm,local*mm.global_transform*mm.multimesh.get_instance_transform(i),mode)
    if mode==0 and root3 is CollisionShape3D and root3.shape is BoxShape3D and not root3.disabled:
        var h: Vector3=root3.shape.size*.5
        if h.y>.28 and h.x<20 and h.z<50:
            boxes.append(root3.global_position-h);boxes.append(root3.global_position+h)
    for n in root3.get_children(): collect(n,mode,local,mesh_root)

func add_mesh(mesh: Mesh,owner3: GeometryInstance3D, pose: Transform3D,mode: int) -> void:
    if mesh==null: return
    for i in mesh.get_surface_count():
        if mesh is ArrayMesh and mesh.surface_get_primitive_type(i)!=Mesh.PRIMITIVE_TRIANGLES: continue
        var a:=mesh.surface_get_arrays(i)
        if a.is_empty() or a[Mesh.ARRAY_VERTEX]==null: continue
        var vertices: PackedVector3Array=a[Mesh.ARRAY_VERTEX]
        var indices: PackedInt32Array=a[Mesh.ARRAY_INDEX] if a[Mesh.ARRAY_INDEX]!=null else PackedInt32Array()
        var normals: PackedVector3Array=a[Mesh.ARRAY_NORMAL] if a[Mesh.ARRAY_NORMAL]!=null else PackedVector3Array()
        var uv: PackedVector2Array=a[Mesh.ARRAY_TEX_UV] if a[Mesh.ARRAY_TEX_UV]!=null else PackedVector2Array()
        var bone_weights: PackedFloat32Array=a[Mesh.ARRAY_WEIGHTS] if a[Mesh.ARRAY_WEIGHTS]!=null else PackedFloat32Array()
        var bone_indices: PackedInt32Array=a[Mesh.ARRAY_BONES] if a[Mesh.ARRAY_BONES]!=null else PackedInt32Array()
        var skin_mats: Array[Transform3D]=[]
        var grip_target: Array=[]
        var grip_weight:=0.
        var grip_relative:=false
        if mode==3 and mesh is ArrayMesh and owner3 is MeshInstance3D:
            var morphs:=mesh.surface_get_blend_shape_arrays(i)
            for j in mesh.get_blend_shape_count():
                if mesh.get_blend_shape_name(j)=="RelaxedGrip" and j<morphs.size():
                    grip_target=morphs[j]
                    grip_relative=mesh.blend_shape_mode==Mesh.BLEND_SHAPE_MODE_RELATIVE
                    grip_weight=grip_mix
                    break
        if mode>=2 and owner3 is MeshInstance3D and owner3.skin!=null and not bone_indices.is_empty():
            var sk:=owner3.get_node_or_null(owner3.skeleton) as Skeleton3D
            if sk!=null:
                sk.force_update_all_bone_transforms()
                for bind in owner3.skin.get_bind_count():
                    var bone: int=owner3.skin.get_bind_bone(bind)
                    if bone<0: bone=sk.find_bone(owner3.skin.get_bind_name(bind))
                    skin_mats.append(sk.get_bone_global_pose(bone)*owner3.skin.get_bind_pose(bind) if bone>=0 else Transform3D.IDENTITY)
        var material: Material=owner3.material_override
        if material==null and owner3 is MeshInstance3D: material=owner3.get_surface_override_material(i)
        if material==null: material=mesh.surface_get_material(i)
        var colors: PackedColorArray=a[Mesh.ARRAY_COLOR] if a[Mesh.ARRAY_COLOR]!=null else PackedColorArray()
        var vehicle_shader:=false
        var color:=Color("8e806b");var tex:=0;var uv_scale:=Vector2.ONE; var uv_offset:=Vector2.ZERO
        if material is BaseMaterial3D:
            color=material.albedo_color
            tex=texture_id(material.albedo_texture)
            uv_scale=Vector2(material.uv1_scale.x,material.uv1_scale.y)
            uv_offset=Vector2(material.uv1_offset.x,material.uv1_offset.y)
        elif material is ShaderMaterial:
            var c: Variant=material.get_shader_parameter("factory_color")
            if c is Color: color=c;vehicle_shader=true
            elif owner3.name=="SeparatedCabinGlazing": color=Color("414952")
            else: missing+=1
        if not batches.has(tex): batches[tex]=PackedFloat32Array()
        var dst: PackedFloat32Array=batches[tex]
        var normal_matrix:=pose.basis.inverse().transposed()
        var mat_class:=0.
        var tag:=material.resource_name.to_lower() if material!=null else ""
        if mode==4 and "utility jacket" in tag: color*=Color(.79,.98,1.19)
        if mode==5 and ("jacket" in tag or "outfit" in tag): color*=Color(.92,.88,.88)
        if mode==6 and ("jacket" in tag or "outfit" in tag): color*=Color(1.65,.80,.59)
        if mode==7 and "jacket" in tag: color*=Color(.81,1.15,1.36)
        if mode==10 and "jacket" in tag: color*=Color(.75,1.40,1.72)
        if mode==10 and ("trousers" in tag or "pants" in tag): color*=Color(.69,.88,1.12)
        if mode==9 and "jacket" in tag: color*=Color(1.62,1.09,.80)
        if mode==9 and "skin" in tag: color*=Color(.92,.79,.73)
        if mode==8 and "jacket" in tag: color*=Color(1.12,1.24,.78)
        if mode==8 and "skin" in tag: color*=Color(.89,.82,.77)
        if mode==7 and "skin" in tag: color*=Color(1.02,.91,.84)
        if mode==6 and "skin" in tag: color*=Color(.84,.76,.64)
        if "asphalt" in tag: mat_class=1.
        elif "inspection lid" in tag or "curb drainage" in tag: mat_class=11.
        elif "brick perimeter" in tag: mat_class=9.
        elif "warm lane paint" in tag: mat_class=10.
        elif "sidewalk" in tag or "trim" in tag or "plaster" in tag or "wall" in tag or "perimeter" in tag: mat_class=2.
        elif "front" in tag: mat_class=3.
        elif mode>=2: mat_class=8.
        elif tex==0 and mode==0: mat_class=2.
        for k in (indices.size() if not indices.is_empty() else vertices.size()):
            var j:=indices[k] if not indices.is_empty() else k
            var vp:=vertices[j]
            var normal:=normals[j] if j<normals.size() else Vector3.UP
            if not grip_target.is_empty():
                var gp: PackedVector3Array=grip_target[Mesh.ARRAY_VERTEX]
                var gn: PackedVector3Array=grip_target[Mesh.ARRAY_NORMAL]
                if gp.size()>j: vp=vp+gp[j]*grip_weight if grip_relative else vp.lerp(gp[j],grip_weight)
                if gn.size()>j: normal=(normal+gn[j]*grip_weight if grip_relative else normal.lerp(gn[j],grip_weight)).normalized()
            if not skin_mats.is_empty():
                var influences:=bone_indices.size()/vertices.size()
                var base_idx:=j*influences
                var sum_p:=Vector3.ZERO;var sum_n:=Vector3.ZERO;var total:=0.
                for k2 in influences:
                    var weight:=bone_weights[base_idx+k2]
                    var index:=bone_indices[base_idx+k2]
                    if weight>0. and index<skin_mats.size():
                        var skin_transform:=skin_mats[index]
                        sum_p+=(skin_transform*vp)*weight
                        sum_n+=(skin_transform.basis*normal)*weight
                        total+=weight
                if total>.01: vp=sum_p/total;normal=sum_n.normalized()
            var pos:=pose*vp
            var t: Vector2=uv[j]*uv_scale+uv_offset if j<uv.size() else Vector2.ZERO
            normal=(normal_matrix*normal).normalized()
            var tint:=color
            if mode==6 and "jacket" in tag:
                var leg:=1.-smoothstep(5.5,6.8,vertices[j].y)
                tint=tint.lerp(Color(.53,.68,.63),leg)
            if mode==7 and "jacket" in tag:
                var leg2:=1.-smoothstep(5.5,6.8,vertices[j].y)
                tint=tint.lerp(Color(.81,.70,.50),leg2)
            var cls:=mat_class
            if vehicle_shader and j<colors.size():
                var vcolor:=colors[j]
                if vcolor.a<.14: tint=color*lerpf(.92,1.14,vcolor.r);cls=4.
                elif vcolor.a<.30: tint=Color(.049,.053,.060);cls=6.
                elif vcolor.a<.41: tint=Color(.14,.19,.23);cls=5.
                elif vcolor.a<.50: tint=vcolor.lightened(.13);cls=7.
                else: tint=vcolor;cls=7.
            elif owner3.name=="SeparatedCabinGlazing": cls=5.
            dst.append_array([pos.x,pos.y,pos.z,t.x,t.y,tint.r,tint.g,tint.b,normal.x,normal.y,normal.z,cls])
        batches[tex]=dst

func market_surface_details() -> void:
    var flat:=MeshInstance3D.new()
    var iron:=StandardMaterial3D.new();iron.albedo_color=Color("53524e");iron.resource_name="Iron inspection lid"
    var dark:=StandardMaterial3D.new();dark.albedo_color=Color("343538");dark.resource_name="Curb drainage"
    var trim:=StandardMaterial3D.new();trim.albedo_color=Color("716b5d");trim.resource_name="Curb drainage fittings"
    var ring:=CylinderMesh.new();ring.height=.008;ring.top_radius=.39;ring.bottom_radius=.39;ring.radial_segments=18;ring.rings=0
    var lid:=CylinderMesh.new();lid.height=.007;lid.top_radius=.337;lid.bottom_radius=.341;lid.radial_segments=18;lid.rings=0
    var cap:=BoxMesh.new();cap.size=Vector3(.035,.003,.132)
    for spec in [Vector2(14.2,-5.),Vector2(19.1,-16.),Vector2(14.2,-40.8),Vector2(16.92,-51.2),Vector2(18.6,-58.1)]:
        var x: float=spec.x;var z: float=spec.y
        flat.material_override=trim;add_mesh(ring,flat,Transform3D(Basis.IDENTITY,Vector3(x,.015,z)),0)
        flat.material_override=iron;add_mesh(lid,flat,Transform3D(Basis.IDENTITY,Vector3(x,.020,z)),0)
        flat.material_override=dark
        for j in 5: add_mesh(cap,flat,Transform3D(Basis(Vector3.UP,.31),Vector3(x+(j-2)*.086,.023,z+(j-2)*.026)),0)
    var drain:=BoxMesh.new();drain.size=Vector3(.38,.013,.60)
    var slot:=BoxMesh.new();slot.size=Vector3(.25,.004,.032)
    for x in [11.57,20.84]:
        for z in [-9.36,-18.9,-41.5,-55.4]:
            flat.material_override=iron;add_mesh(drain,flat,Transform3D(Basis.IDENTITY,Vector3(x,.012,z)),0)
            flat.material_override=dark
            for i in 7: add_mesh(slot,flat,Transform3D(Basis.IDENTITY,Vector3(x,.021,z+(i-3)*.071)),0)
    flat.free()

func save_payload(name3: String) -> void:
    var f:=FileAccess.open(path+"/"+name3+".rwg",FileAccess.WRITE)
    f.store_32(0x32574752);f.store_32(batches.size());var verts:=0
    for id in batches:
        var list: PackedFloat32Array=batches[id]
        var count:=floori(float(list.size())/12.)
        f.store_32(id);f.store_32(count);f.store_buffer(list.to_byte_array());verts+=count
    f.close();print("PORT ",name3," ",verts/3.," triangles in ",batches.size()," material batches");batches.clear()

func wait(n: int) -> void:
    for _i in n: await physics_frame
func run() -> void:
    RenderingServer.render_loop_enabled=false
    path=OS.get_cmdline_user_args()[0]; DirAccess.make_dir_recursive_absolute(path)
    change_scene_to_file("res://street_review/street.tscn");await scene_changed
    world=current_scene;await wait(24)
    collect(world,0,Transform3D.IDENTITY,world)
    if world.has_meta("port_box_batches"):
        var unit:=BoxMesh.new()
        for desc: Dictionary in world.get_meta("port_box_batches").values():
            var proxy:=MeshInstance3D.new();proxy.material_override=desc.mat
            for pose: Transform3D in desc.poses: add_mesh(unit,proxy,pose,0)
            proxy.free()
    market_surface_details()
    save_payload("market")
    collect(world.sedan,1,world.sedan.global_transform.affine_inverse(),world.sedan);save_payload("sedan")
    collect(world.peter.body_art,2,world.peter.global_transform.affine_inverse(),world.peter);save_payload("peter_idle")
    var meta:=FileAccess.open(path+"/spawn.txt",FileAccess.WRITE)
    var p: Vector3=world.peter.global_position;var s: Vector3=world.sedan.global_position
    meta.store_line("%f %f %f %f %f %f %f"%[p.x,p.y,p.z,s.x,s.y,s.z,world.sedan.rotation.y])
    for j in range(0,boxes.size(),2):
        var lo:=boxes[j];var hi:=boxes[j+1];meta.store_line("%f %f %f %f %f %f"%[lo.x,lo.y,lo.z,hi.x,hi.y,hi.z])
    meta.close()
    Input.action_press("peter_forward");Input.action_press("peter_walk");await wait(28)
    for j in 8:
        await wait(5)
        var inv: Transform3D=world.peter.rig_root.global_transform.affine_inverse()
        collect(world.peter.body_art,2,inv,world.peter);save_payload("peter_walk_%d"%j)
    Input.action_release("peter_forward");Input.action_release("peter_walk")
    print("PORT ",images.size()," textures, ",boxes.size()/2.," solid boxes; ",missing," shader surfaces without an export color")
    unload_current_scene();await process_frame;quit()
