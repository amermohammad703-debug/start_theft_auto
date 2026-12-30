extends "./export_driver.gd"
## Stage both doorway paths on the existing Peter skeleton; steering wrists follow one rim rotation.
const MOTION_HUB:=Vector3(-.372,1.006,.284)
const WHEEL_TILT:=.14
var body: Node3D
var peter: Node3D
var factor: float
var neutral_hip: Vector3
var to_car: Transform3D
func export_pose(label: String, grip: float) -> void:
    batches.clear()
    grip_mix=grip
    rig.force_update_all_bone_transforms()
    collect(body,3,to_car,peter)
    save_payload(label)
func hips(p: Vector3, yaw: float, crouch: float) -> void:
    rig.reset_bone_poses()
    rig.set_bone_pose_position(rig.find_bone("root"),p/factor)
    rotate_local("root",Vector3(0.,yaw,0.))
    rotate_local("spine05",Vector3(crouch*.45,0.,0.))
    rotate_local("spine03",Vector3(crouch*.34,0.,0.))
    rotate_local("spine01",Vector3(crouch*.21,0.,0.))
    rotate_local("neck01",Vector3(-crouch*.23,0.,0.))
    rotate_local("head",Vector3(-crouch*.21,0.,0.))
    rig.force_update_all_bone_transforms()
func seated_pose(angle: float) -> void:
    rig.reset_bone_poses()
    rig.set_bone_pose_position(rig.find_bone("root"),HIP/factor)
    rotate_local("root",Vector3(.025,0.,0.))
    rotate_local("spine05",Vector3(.02,0.,0.));rotate_local("spine03",Vector3(.09,0.,0.));rotate_local("spine01",Vector3(.055,0.,0.))
    rotate_local("neck01",Vector3(-.10,0.,0.));rotate_local("head",Vector3(-.10,0.,0.))
    rig.force_update_all_bone_transforms()
    var tilt:=Basis(Vector3.RIGHT,WHEEL_TILT)
    var spin:=tilt*Basis(Vector3.BACK,angle)
    for side in ["L","R"]:
        var k:=1. if side=="L" else -1.
        var foot:=Vector3(HIP.x+k*.116,.276,.502 if k>0. else .540)
        var wrist:=MOTION_HUB+spin*Vector3(k*.138,-.021,-.068)
        solve_chain("upperleg01."+side,"lowerleg01."+side,"foot."+side,foot/factor,Vector3(k*.24,.45,1.),Basis(Vector3.RIGHT,-.04))
        solve_chain("upperarm01."+side,"lowerarm01."+side,"wrist."+side,wrist/factor,Vector3(k*.63,-1.15,-.14),spin*grip_basis(k))
        assert((point("wrist."+side)*factor-wrist).length()<.024)
func doorway(s: float, phase: int) -> void:
    var h: Vector3=[Vector3(s*1.46,neutral_hip.y,0.),Vector3(s*1.39,neutral_hip.y-.058,-.015),Vector3(s*1.15,.668,-.10),Vector3(s*.68,.513,-.176),Vector3(s*.28,.491,-.194),Vector3(-.15,.483,-.171)][phase]
    var yaw: float=[-s*PI*.50,-s*PI*.48,-s*PI*.22,-s*PI*.10,0.,0.][phase]
    var crouch: float=[0.,.10,.48,.43,.28,.18][phase]
    hips(h,yaw,crouch)
    var axis:=Basis(Vector3.UP,yaw)
    for side in ["L","R"]:
        var k:=1. if side=="L" else -1.
        var inner:=k==-s
        var foot: Vector3
        if phase<2: foot=h+axis*Vector3(k*.112,.080-h.y,0.019+k*.068)
        elif phase==2: foot=Vector3(s*(.85 if inner else 1.48),.29 if inner else .082,.27 if inner else -.13)
        elif phase==3: foot=Vector3(s*(.49 if inner else .99),.266 if inner else .20,.40 if inner else .13)
        elif phase==4: foot=Vector3(h.x+k*.123,.275,.46)
        else: foot=Vector3(h.x+k*.123,.275,.48)
        solve_chain("upperleg01."+side,"lowerleg01."+side,"foot."+side,foot/factor,Vector3(k*.2,.48,1.),axis)
        var wrist:=h+axis*Vector3(k*.27,.060,.015)
        if phase==1: wrist=Vector3(s*1.20,.994,.11) if inner else h+axis*Vector3(k*.26,.055,.11)
        if phase==2: wrist=Vector3(s*.80,.918,.439) if inner else Vector3(s*1.24,.795,.18)
        if phase==3: wrist=Vector3(s*.55,.855,.335) if inner else Vector3(s*.94,.791,.16)
        if phase>=4: wrist=h+Vector3(k*.23,.34,.29)
        solve_chain("upperarm01."+side,"lowerarm01."+side,"wrist."+side,wrist/factor,Vector3(k*.44,-1.,-.38),axis*grip_basis(k))
func run() -> void:
    RenderingServer.render_loop_enabled=false
    path=OS.get_cmdline_user_args()[0];DirAccess.make_dir_recursive_absolute(path)
    change_scene_to_file("res://street_review/street.tscn");await scene_changed
    world=current_scene;await wait(24)
    peter=world.peter;peter.set_physics_process(false)
    body=peter.body_art;rig=peter.skeleton
    body.rotation=Vector3.ZERO;body.position=Vector3.ZERO
    factor=body.scale.y
    to_car=Transform3D(body.global_basis.orthonormalized().inverse(),Vector3.ZERO)*Transform3D(Basis.IDENTITY,-body.global_position)
    rig.reset_bone_poses();rig.force_update_all_bone_transforms()
    neutral_hip=point("root")*factor
    print("MOTION rest root ",neutral_hip," face checking ",point("head")*factor)
    for tick in [-2,-1,0,1,2]:
        seated_pose(tick*.2825);export_pose("steer_%d"%(tick+2),.98)
    for s in [-1.,1.]:
        for phase in range(6 if s>0 else 5):
            doorway(s,phase);export_pose("board_%s_%d"%["R" if s>0 else "L",phase],.11 if phase<2 else .42)
    unload_current_scene();await process_frame;quit()
