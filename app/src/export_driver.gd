extends "./export_street.gd"
## Bake the original street-model rig in its sedan-local seated pose, in a disposable project copy.
const HIP:=Vector3(-.376,.481,-.146)
const WHEEL:=Vector3(-.372,1.056,.270)
var rig: Skeleton3D

func point(bone: String) -> Vector3:
    return rig.get_bone_global_pose(rig.find_bone(bone)).origin

func rotate_local(bone: String,angles: Vector3) -> void:
    rig.set_bone_pose_rotation(rig.find_bone(bone),Quaternion.from_euler(angles))

func solve_chain(upper: String,middle: String,tip: String,target_in_rig: Vector3,pole: Vector3,tip_basis: Basis) -> void:
    var a_id:=rig.find_bone(upper)
    var b_id:=rig.find_bone(middle)
    var c_id:=rig.find_bone(tip)
    var parent_pose:=rig.get_bone_global_pose(rig.get_bone_parent(a_id))
    var start:=rig.get_bone_pose_position(a_id)
    var delta: Vector3=parent_pose.affine_inverse()*target_in_rig-start
    var a_rest:=rig.get_bone_pose_position(b_id)
    var b_rest:=rig.get_bone_pose_position(c_id)
    var a:=a_rest.length()
    var b:=b_rest.length()
    var direction:=delta.normalized()
    var span:=clampf(delta.length(),absf(a-b)+.015,(a+b)*.995)
    var bend: Vector3=(pole-direction*direction.dot(pole)).normalized()
    var along: float=(span*span+a*a-b*b)/(2.*span)
    var elbow: Vector3=along*direction+sqrt(maxf(0.,a*a-along*along))*bend
    var a_rotation:=Quaternion(a_rest.normalized(),elbow.normalized())
    var b_rotation:=Quaternion(b_rest.normalized(),(direction*span-elbow).normalized())
    rig.set_bone_pose_rotation(a_id,a_rotation)
    rig.set_bone_pose_rotation(b_id,a_rotation.inverse()*b_rotation)
    rig.set_bone_pose_rotation(c_id,(Basis(b_rotation).inverse()*parent_pose.basis.inverse()*tip_basis).orthonormalized().get_rotation_quaternion())
    rig.force_update_all_bone_transforms()
    assert((rig.get_bone_global_pose(c_id).origin-target_in_rig).length()<.16,"Driver limb missed its car-local target")

func hand_frame(fingers: Vector3,palm_hint: Vector3) -> Basis:
    var f:=fingers.normalized()
    var p:Vector3=(palm_hint-f*f.dot(palm_hint)).normalized()
    return Basis(p,f.cross(p),f)

func grip_basis(side: float) -> Basis:
    var native:=hand_frame(Vector3(side*.414,-.715,.562),Vector3(-side,0.,0.))
    var seated:=hand_frame(Vector3(-side*.22,-.33,.92),Vector3(-side*.35,-.86,-.05))
    return seated*native.inverse()

func run() -> void:
    RenderingServer.render_loop_enabled=false
    path=OS.get_cmdline_user_args()[0];DirAccess.make_dir_recursive_absolute(path)
    change_scene_to_file("res://street_review/street.tscn");await scene_changed
    world=current_scene;await wait(24)
    var peter:Node3D=world.peter
    peter.set_physics_process(false)
    var body:Node3D=peter.body_art
    rig=peter.skeleton
    rig.reset_bone_poses();rig.force_update_all_bone_transforms()
    body.rotation=Vector3.ZERO;body.position=Vector3.ZERO
    var factor:float=body.scale.y
    rig.set_bone_pose_position(rig.find_bone("root"),HIP/factor)
    rotate_local("root",Vector3(.025,0.,0.))
    rotate_local("spine05",Vector3(.02,0.,0.))
    rotate_local("spine03",Vector3(.09,0.,0.))
    rotate_local("spine01",Vector3(.055,0.,0.))
    rotate_local("neck01",Vector3(-.10,0.,0.))
    rotate_local("head",Vector3(-.10,0.,0.))
    rig.force_update_all_bone_transforms()
    for side in ["L","R"]:
        var k:=1. if side=="L" else -1.
        var foot:=Vector3(HIP.x+k*.116,.276,.502 if k>0. else .540)
        var wrist:=WHEEL+Vector3(k*.117,.042,-.111)
        var fingers:=grip_basis(k)
        solve_chain("upperleg01."+side,"lowerleg01."+side,"foot."+side,foot/factor,Vector3(k*.24,.45,1.),Basis(Vector3.RIGHT,-.04))
        solve_chain("upperarm01."+side,"lowerarm01."+side,"wrist."+side,wrist/factor,Vector3(k*.48,-1.0,-.42),fingers)
        print("DRIVER ",side," heel ", point("foot."+side)*factor," knee ",point("lowerleg01."+side)*factor," wrist ",point("wrist."+side)*factor)
    await process_frame
    print("DRIVER head center ",point("head")*factor)
    collect(body,3,Transform3D(body.global_basis.orthonormalized().inverse(),Vector3.ZERO)*Transform3D(Basis.IDENTITY,-body.global_position),peter)
    save_payload("peter_driver")
    unload_current_scene();await process_frame;quit()
