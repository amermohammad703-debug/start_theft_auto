extends "./export_street.gd"
## Bake one original Salt Harbor wardrobe and a complete cycle on its existing rig.
func knit_cap(sample: HarborWalker, lantern:=false, foundry:=false, freight:=false) -> void:
    var idx:=sample.skeleton.find_bone("head")
    var sk:=sample.skeleton.global_transform
    var head:=sk*sample.skeleton.get_bone_global_pose(idx)*sample.skeleton.get_bone_global_rest(idx).affine_inverse()*sk.affine_inverse()
    var cap:=SphereMesh.new()
    cap.is_hemisphere=true;cap.radius=.117 if foundry else .105;cap.height=.147 if foundry else .119;cap.radial_segments=28;cap.rings=8
    var brim:=CylinderMesh.new()
    brim.top_radius=.117 if foundry else .106;brim.bottom_radius=.108 if foundry else .100;brim.height=.044;brim.radial_segments=28;brim.rings=0
    for part in [cap,brim]:
        var piece:=MeshInstance3D.new();piece.mesh=part
        var fabric:=StandardMaterial3D.new()
        fabric.albedo_color=Color(("9a6045" if part==cap else "7e4c37") if freight else ("485971" if part==cap else "3a485a") if foundry else ("4b3b53" if part==cap else "3c303e") if lantern else ("c9a05a" if part==cap else "ad8040"))
        piece.material_override=fabric
        var fit:=Transform3D(Basis.from_scale(Vector3(1.,1.,1.15)),Vector3(-.005,(.100 if foundry else .035 if lantern else 0.)+(1.604 if part==cap else 1.617),-.029))
        add_mesh(part,piece,head*fit,6)
        piece.free()

func shoulder_bag(sample: HarborWalker) -> void:
    var idx:=sample.skeleton.find_bone("spine05")
    var sk:=sample.skeleton.global_transform
    var sway:=sk*sample.skeleton.get_bone_global_pose(idx)*sample.skeleton.get_bone_global_rest(idx).affine_inverse()*sk.affine_inverse()
    var item:=MeshInstance3D.new()
    var h:=sample.high
    for piece in [
            [Vector3(.175,.182,.086),Vector3(.151,.98*h,.118),-.12,"594839"],
            [Vector3(.172,.080,.027),Vector3(.153,1.032*h,.166),-.12,"957554"],
            [Vector3(.044,.018,.014),Vector3(.153,1.020*h,.182),-.12,"b59155"],
            [Vector3(.024,.405,.021),Vector3(.022,1.235*h,.114),.57,"63503a"],
            [Vector3(.024,.365,.021),Vector3(.011,1.234*h,-.133),.54,"63503a"],
            [Vector3(.028,.024,.176),Vector3(-.078,1.405*h,-.014),.09,"63503a"]]:
        var shape:=BoxMesh.new();shape.size=piece[0]
        var material:=StandardMaterial3D.new();material.albedo_color=Color(piece[3]);item.material_override=material
        add_mesh(shape,item,sway*Transform3D(Basis(Vector3(0,0,1),piece[2]),piece[1]),7)
    item.free()

func guard_arm(sample: HarborWalker, side: String, high: bool, brace: bool) -> void:
    var rig:=sample.skeleton
    var a_id:=rig.find_bone("upperarm01."+side)
    var b_id:=rig.find_bone("lowerarm01."+side)
    var c_id:=rig.find_bone("wrist."+side)
    if mini(a_id,mini(b_id,c_id))<0:
        push_error("Wardrobe missing guard arm chain "+side)
        quit(2)
        return
    rig.force_update_all_bone_transforms()
    var parent:=rig.get_bone_global_pose(rig.get_bone_parent(a_id))
    var shoulder:=rig.global_transform*(parent*rig.get_bone_pose_position(a_id))
    var sign_x:=signf(shoulder.x-sample.global_position.x)
    var offset:=Vector3(sign_x*(.105 if high else .13),(.18 if brace else .085) if high else -.085,-.29 if high else -.31)
    var target:=parent.affine_inverse()*(rig.global_transform.affine_inverse()*(shoulder+offset))
    var delta:=target-rig.get_bone_pose_position(a_id)
    var a_rest:=rig.get_bone_pose_position(b_id)
    var b_rest:=rig.get_bone_pose_position(c_id)
    var a:=a_rest.length()
    var b:=b_rest.length()
    var direction:=delta.normalized()
    var span:=clampf(delta.length(),absf(a-b)+.015,(a+b)*.985)
    var pole: Vector3=(rig.global_transform.basis*parent.basis).inverse()*Vector3(sign_x*.57,-1.,.36)
    var bend: Vector3=(pole-direction*direction.dot(pole)).normalized()
    var along: float=(span*span+a*a-b*b)/(2.*span)
    var elbow: Vector3=along*direction+sqrt(maxf(0.,a*a-along*along))*bend
    var a_rotation:=Quaternion(a_rest.normalized(),elbow.normalized())
    var b_rotation:=Quaternion(b_rest.normalized(),(direction*span-elbow).normalized())
    rig.set_bone_pose_rotation(a_id,a_rotation)
    rig.set_bone_pose_rotation(b_id,a_rotation.inverse()*b_rotation)
    rig.force_update_all_bone_transforms()
    var hand:=rig.global_transform*rig.get_bone_global_pose(c_id).origin
    if high: print("GUARD wrist rise %.3f m; reach %.3f m" % [hand.y-shoulder.y,shoulder.z-hand.z])
    assert((not high or hand.y-shoulder.y>(.08 if brace else .02)) and shoulder.z-hand.z>.12)

func run() -> void:
    RenderingServer.render_loop_enabled=false
    path=OS.get_cmdline_user_args()[0];DirAccess.make_dir_recursive_absolute(path)
    var kind:=OS.get_cmdline_user_args()[1] if OS.get_cmdline_user_args().size()>1 else "first"
    var second:=kind=="second"
    var west:=kind=="west"
    var north:=kind=="north"
    var lantern:=kind=="lantern"
    var foundry:=kind=="foundry"
    var freight:=kind=="freight"
    var model: PackedScene=load("res://art/crowd/pedestrian.glb" if second or west or north or lantern or foundry or freight else "res://art/crowd/layan.glb")
    var sample: HarborWalker=HarborWalker.new()
    root.add_child(sample)
    sample.setup(model,Color.WHITE,8 if freight else 3 if foundry else 6 if lantern else 0 if west else 7 if north else 4 if second else 2)
    # Godot's NPC model faces its +Z; the desktop person renderer uses local -Z.
    sample.visual.rotation.y=PI
    var guard:=OS.get_cmdline_user_args().has("guard")
    for i in (2 if guard else 13):
        sample.phase=i/12.
        sample.stance=1. if i<12 else 0.
        sample.animate_walk(.015 if i<12 else 0., .015/1.28)
        if west:
            # Shorter swing, outside arms and a more relaxed carriage on the shared rig.
            var gait:=sin(sample.phase*TAU)*sample.stance
            sample.bend("upperarm01.L",gait*.18,-.02,-.63)
            sample.bend("upperarm01.R",-gait*.18,.02,.63)
            sample.bend("spine05",-.055*sample.stance,gait*-.068,0.)
        if north:
            var step:=sin(sample.phase*TAU)*sample.stance
            sample.bend("upperarm01.L",step*.14,.04,-.50)
            sample.bend("upperarm01.R",-step*.24,-.02,.58)
            sample.bend("head",.012,step*.038,.013)
        if lantern:
            var step:=sin(sample.phase*TAU)*sample.stance
            sample.bend("upperarm01.L",step*.25,.04,-.58)
            sample.bend("upperarm01.R",-step*.13,-.02,.51)
            sample.bend("spine05",-.032*sample.stance,step*.061,-.019)
            sample.bend("head",-.009,step*-.022,-.013)
        if foundry:
            var step:=sin(sample.phase*TAU)*sample.stance
            sample.bend("upperarm01.L",step*.21,.06,-.54)
            sample.bend("upperarm01.R",-step*.28,-.03,.60)
            sample.bend("spine05",-.018*sample.stance,-step*.050,.02)
        if freight:
            var step:=sin(sample.phase*TAU)*sample.stance
            sample.bend("upperarm01.L",step*.13,.025,-.51)
            sample.bend("upperarm01.R",-step*.18,-.018,.59)
            sample.bend("spine05",-.035*sample.stance,step*.048,-.012)
        if guard:
            # Two original silhouettes: bent knees/hand up; planted recovery step.
            var full:=i==0
            sample.bend("spine03",.12 if full else .065,-.12,.08)
            sample.bend("spine05",.08 if full else .025,-.17,.06)
            sample.bend("head",.12,.25,-.10)
            guard_arm(sample,"L",true,full)
            guard_arm(sample,"R",false,full)
            sample.bend("upperleg01.L",.26 if full else .37,.13,-.14)
            sample.bend("lowerleg01.L",.44 if full else .67,0.,0.)
            sample.bend("foot.L",-.20 if full else -.31,0.,0.)
            sample.bend("upperleg01.R",-.24 if full else -.38,-.17,.20)
            sample.bend("lowerleg01.R",.34 if full else .26,0.,0.)
            sample.bend("foot.R",-.14 if full else -.08,0.,0.)
        sample.skeleton.force_update_all_bone_transforms()
        collect(sample.visual,10 if freight else 9 if foundry else 8 if lantern else 7 if north else 6 if west else 5 if second else 4,Transform3D.IDENTITY,sample)
        if west or lantern: knit_cap(sample,lantern)
        if foundry: knit_cap(sample,false,true)
        if north or foundry: shoulder_bag(sample)
        if freight: knit_cap(sample,false,true,true)
        save_payload("walker_%02d"%i)
    sample.queue_free();await process_frame;quit()
