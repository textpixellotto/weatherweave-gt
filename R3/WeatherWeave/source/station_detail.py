"""Original station environment add-on for WeatherWeave candidate #23765.
Import-only module; call build_visual() after original base scene construction.
No external files/fonts/images, no physics model claims, no weather-node mutation.
"""
import bpy, math
from mathutils import Vector
from math import pi, sin, cos

def _collection(name):
    if bpy.data.collections.get(name): raise RuntimeError("station detail already built")
    c=bpy.data.collections.new(name);bpy.context.scene.collection.children.link(c);return c

def _mat(name,color,metal=0.,rough=.42,rough_texture=False,emission=0.):
    m=bpy.data.materials.new(name);m.diffuse_color=(*color,1);m.use_nodes=True
    t=m.node_tree;p=t.nodes.get('Principled BSDF');p.inputs['Base Color'].default_value=(*color,1)
    p.inputs['Metallic'].default_value=metal;p.inputs['Roughness'].default_value=rough
    if emission:
        p.inputs['Emission Color'].default_value=(*color,1);p.inputs['Emission Strength'].default_value=emission
    if rough_texture:
        # Mild original procedural varied finish, no bitmap input.
        n=t.nodes.new('ShaderNodeTexNoise');n.label='Micrograined ceramic finish';n.inputs['Scale'].default_value=28;n.inputs['Detail'].default_value=2.6;n.location=(-620,80)
        ramp=t.nodes.new('ShaderNodeValToRGB');ramp.label='Two subtle enamel tones';ramp.location=(-380,120)
        ramp.color_ramp.elements[0].position=.28;ramp.color_ramp.elements[0].color=(*(v*.83 for v in color),1)
        ramp.color_ramp.elements[1].position=.72;ramp.color_ramp.elements[1].color=(*(min(1,v*1.15) for v in color),1)
        b=t.nodes.new('ShaderNodeBump');b.inputs['Strength'].default_value=.13;b.inputs['Distance'].default_value=.018;b.location=(-160,-160)
        t.links.new(n.outputs['Fac'],ramp.inputs['Fac']);t.links.new(ramp.outputs['Color'],p.inputs['Base Color'])
        t.links.new(n.outputs['Fac'],b.inputs['Height']);t.links.new(b.outputs['Normal'],p.inputs['Normal'])
    return m

def build_visual(tune_camera=False, add_accent_light=True):
    s=bpy.context.scene
    core=bpy.data.objects.get('Forecast Dial')
    field=bpy.data.objects.get('Precipitation Field')
    if core is None or field is None:raise RuntimeError("Expected native WeatherWeave scene before station detailing")
    a=_collection('05 · STATION DETAIL')
    detail=_collection('06 · READOUT & FINISH')
    # Tone scheme: satin brass, sea enamel, chalk porcelain and signal persimmon.
    bronze=_mat('WW Detail / satin bronze',(.52,.29,.135),.70,.30,True)
    dark=_mat('WW Detail / charcoal enamel',(.026,.073,.095),.31,.38,True)
    deep=_mat('WW Detail / graphite ceramic',(.048,.11,.13),.26,.52,True)
    sea=_mat('WW Detail / sea-green enamel',(.047,.235,.247),.42,.32,True)
    chalk=_mat('WW Detail / milk porcelain',(.79,.90,.92),.14,.33)
    blue=_mat('WW Detail / liquid blue',(.06,.49,.69),.51,.21,False,.23)
    snow=_mat('WW Detail / frost pearl',(.85,.95,1.),.14,.36,False,.16)
    amber=_mat('WW Detail / orange indicator',(.97,.36,.11),.18,.28,False,.55)
    warm=_mat('WW Detail / pale amber ink',(.99,.70,.29),.12,.36,False,.44)
    white=_mat('WW Detail / pale mint ink',(.72,.93,.90),.10,.35,False,.32)
    all_new=[]
    def mesh(name,verts,faces,mat,collection=a,bevel=0):
        me=bpy.data.meshes.new(name+' mesh');me.from_pydata(verts,[],faces);me.update()
        o=bpy.data.objects.new(name,me);collection.objects.link(o);o.data.materials.append(mat);all_new.append(o)
        if bevel:
            mod=o.modifiers.new('Live softened edges','BEVEL');mod.width=bevel;mod.segments=3
            mod=o.modifiers.new('Live weighted surface normals','WEIGHTED_NORMAL')
        return o
    def box(name,loc,dim,mat,collection=a,b=.018):
        x,y,z=[v*.5 for v in dim]
        vs=[(-x,-y,-z),(x,-y,-z),(x,y,-z),(-x,y,-z),(-x,-y,z),(x,-y,z),(x,y,z),(-x,y,z)]
        fs=[(3,2,1,0),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7),(4,5,6,7)]
        o=mesh(name,vs,fs,mat,collection,min(b,min(dim)*.35) if b else 0);o.location=loc;return o
    def tube(name,pts,r,mat,collection=a):
        cv=bpy.data.curves.new(name+' editable centerline','CURVE');cv.dimensions='3D';cv.resolution_u=12
        cv.bevel_depth=r;cv.bevel_resolution=3;cv.use_fill_caps=True
        sp=cv.splines.new('POLY');sp.points.add(len(pts)-1)
        for p,v in zip(sp.points,pts):p.co=(*v,1)
        o=bpy.data.objects.new(name,cv);collection.objects.link(o);cv.materials.append(mat);all_new.append(o);return o
    def cyl(name,loc,r,h,mat,collection=a,segments=24,rotation=(0,0,0)):
        vs=[(r*cos(2*pi*i/segments),r*sin(2*pi*i/segments),z) for z in (-h/2,h/2) for i in range(segments)]
        fs=[tuple(reversed(range(segments))),tuple(range(segments,segments*2))]+[(i,(i+1)%segments,(i+1)%segments+segments,i+segments) for i in range(segments)]
        o=mesh(name,vs,fs,mat,collection,min(.01,h*.16,r*.16));o.location=loc;o.rotation_euler=rotation;return o
    def lettering(name,body,loc,size,mat=white,floor=False):
        v=bpy.data.curves.new(name+' builtin font','FONT');v.body=body;v.size=size;v.align_x='CENTER';v.align_y='CENTER'
        v.extrude=.0015;v.bevel_depth=.0005;v.resolution_u=5;v.materials.append(mat)
        o=bpy.data.objects.new(name,v);detail.objects.link(o);o.location=loc;o.rotation_euler.x=0 if floor else pi/2;all_new.append(o);return o
    def front_screw(name,x,y,z):
        cyl(name,(x,y,z),.025,.017,bronze,segments=12,rotation=(pi/2,0,0))
        q=box(name+' slot',(x,y-.011,z),(.022,.004,.005),dark,b=.001);q.rotation_euler.y=pi/4

    # Roof gutter and downpipe integrated with existing two-zone raised terrace.
    # The side run stays outside the weather sample and does not pretend to simulate runoff.
    box('Detail roof gutter lower trough',(-3.02,.661,2.205),(2.68,.23,.058),dark)
    for y in (.553,.767):box('Detail roof gutter lip '+str(y),(-3.02,y,2.250),(2.70,.045,.11),bronze)
    box('Detail gutter shallow liner',(-3.02,.655,2.237),(2.61,.165,.024),blue)
    for x in (-4.29,-1.74):box('Detail gutter end cap '+str(x),(x,.66,2.243),(.054,.236,.106),bronze)
    tube('Detail downpipe editable curve',[(-4.29,.66,2.225),(-4.35,.59,2.225),(-4.35,.53,2.12),(-4.35,.53,.43),(-4.34,.46,.34),(-4.17,.32,.295)],.065,bronze)
    for z in (.52,1.17,1.79):
        box('Detail downpipe bracket '+str(z),(-4.35,.53,z),(.25,.10,.045),dark)
    box('Detail runoff side race',(-4.26,-1.12,.235),(.145,2.88,.062),dark)
    box('Detail runoff visible shallow blue',(-4.26,-1.12,.273),(.078,2.83,.018),blue)
    for y in (-2.3,-1.78,-1.26,-.74,-.22,.16):
        box('Detail overflow transverse bridge '+str(y),(-4.26,y,.298),(.19,.045,.027),bronze,b=.005)
    # The forward drain connection ends next to the existing front grate.
    tube('Detail runoff terminal bend',[(-4.26,-2.49,.27),(-4.21,-2.69,.254),(-4.08,-2.83,.235)],.038,blue)
    # Subtle direction arrows in floor plane; no moving or simulated water.
    for y in (-.28,-1.1,-1.92):
        mesh('Detail runoff arrow '+str(y),[(-3.96,y,.201),(-4.02,y-.13,.201),(-4.08,y,.201),(-4.047,y,.201),(-4.047,y+.11,.201),(-3.987,y+.11,.201),(-3.987,y,.201)],[(0,1,2,3,4,5,6)],chalk)

    # Roof gauge rule: ticks communicate relative sample thickness, not real calibration.
    box('Detail snow-depth gauge spine',(-1.85,.95,2.55),(.105,.095,.63),dark,b=.012)
    box('Detail snow-depth ruler face',(-1.85,.889,2.55),(.075,.016,.59),chalk,b=.004)
    for i in range(7):
        z=2.28+.09*i;box('Detail snow-depth noncalibrated tick %d'%i,(-1.84,.876,z),(.045 if i%2 else .069,.014,.009),dark,b=.002)
    box('Detail snow-depth ruler orange cap',(-1.85,.889,2.86),(.125,.028,.055),amber)
    box('Detail snow ruler mount',(-1.85,.96,2.233),(.27,.29,.045),bronze)
    # Small front legible shelter signage, not blocking roof snow visual.
    box('Detail shelter instruction plaque',(-3.01,.596,2.125),(1.71,.043,.155),dark,b=.02)
    lettering('Detail shelter plaque text','S N O W   S A M P L E',(-3.01,.57,2.128),.105,white)

    # A low native comparative forecast panel at rear center. Keeps weather field in foreground.
    bx=.25;by=2.62;bz=1.14
    for x in (bx-1.14,bx+1.14):
        box('Detail legend foot '+str(x),(x,by,.25),(.41,.41,.13),deep)
        box('Detail legend pole '+str(x),(x,by,.73),(.085,.095,.95),bronze,b=.014)
    box('Detail legend backplate',(bx,by,bz),(2.60,.13,1.07),bronze,b=.038)
    box('Detail legend enamel',(bx,by-.083,bz),(2.47,.047,.94),dark,detail,b=.029)
    box('Detail legend header strip',(bx,by-.119,bz+.374),(2.33,.024,.135),sea,detail,b=.012)
    lettering('Detail legend title','P R E C I P I T A T I O N', (bx,by-.139,bz+.38),.093)
    # The rain and snow icons are editable original mesh/curves, not images.
    rx=bx-.87; sx=bx+.87; cy=by-.14; cz=bz+.10
    droplet_pts=[(rx,cy,cz+.154),(rx+.075,cy,cz+.049),(rx+.078,cy,cz-.025),(rx+.04,cy,cz-.086),(rx,cy,cz-.103),(rx-.04,cy,cz-.086),(rx-.078,cy,cz-.025),(rx-.075,cy,cz+.049),(rx,cy,cz+.154)]
    tube('Detail rain outline pictogram',droplet_pts,.017,blue,detail)
    for ang in (0,pi/3,2*pi/3):
        tube('Detail snow crystal spoke %.2f'%ang,[(sx-.13*cos(ang),cy,cz-.13*sin(ang)),(sx+.13*cos(ang),cy,cz+.13*sin(ang))],.014,snow,detail)
    for i in range(6):
        angle=i*pi/3;px=sx+.097*cos(angle);pz=cz+.097*sin(angle)
        for sign in (-1,1):
            aa=angle+pi+sign*pi/4
            tube('Detail snow crystal barb %d %d'%(i,sign),[(px,cy,pz),(px+.043*cos(aa),cy,pz+.043*sin(aa))],.010,snow,detail)
    lettering('Detail liquid legend','RAIN',(bx-.52,cy-.004,bz+.124),.122,blue)
    lettering('Detail frozen legend','SNOW',(bx+.51,cy-.004,bz+.124),.122,snow)
    # A single readout pointer consumes the already-existing native Snow Mix property.
    # It visualizes the primary engine state; no particle behavior is introduced.
    box('Detail weather mix track',(bx,by-.126,bz-.17),(1.90,.043,.085),deep,detail,b=.02)
    box('Detail weather mix gradient rain half',(bx-.46,by-.155,bz-.17),(.9,.014,.030),blue,detail,b=.004)
    box('Detail weather mix gradient snow half',(bx+.46,by-.155,bz-.17),(.9,.014,.030),snow,detail,b=.004)
    cursor=box('Detail native Forecast pointer',(bx-.88,by-.175,bz-.17),(.062,.045,.142),amber,detail,b=.01)
    d=cursor.driver_add('location',0);v=d.driver.variables.new();v.name='mix';v.type='SINGLE_PROP';v.targets[0].id=core;v.targets[0].data_path='["Snow Mix"]';d.driver.expression=f'{bx-.88:.6f}+1.76*mix'
    cursor['detail_role']='display-only direct native Snow Mix readout; source engine unchanged'
    for x,t in ((bx-.90,'0'),(bx,'0.5'),(bx+.90,'1')):
        lettering('Detail mix tick '+t,t,(x,by-.169,bz-.304),.092,warm)
    # Mark values as normalized parameter, not real weather concentration or measurement.
    lettering('Detail illustrative mix units','S N O W   M I X',(bx,by-.16,bz-.414),.077,white)
    for x in (bx-1.18,bx+1.18):
        for z in (bz-.45,bz+.45):front_screw('Detail legend screw '+str(x)+' '+str(z),x,by-.125,z)

    # Existing right-hand instrument case: small engraved plate, signal strip, vents retained.
    box('Detail instrument service bezel',(3.57,1.44,1.81),(.73,.045,.175),dark,detail,b=.018)
    lettering('Detail instrument ID','W X  /  0 7',(3.57,1.409,1.81),.107,white)
    for i,m in enumerate((blue,amber,snow)):
        cyl('Detail status lamp %d'%i,(3.34+.23*i,1.405,1.12),.047,.035,m,detail,segments=18,rotation=(pi/2,0,0))
    for x in (3.25,3.89):
        front_screw('Detail instrument top screw '+str(x),x,1.408,1.72)
    # Lower gauge station foot and horizontal labels in front of existing ring collectors.
    for i,x in enumerate((-.64,.55,1.74)):
        box('Detail collector tag base %d'%i,(x,-2.49,.203),(.52,.18,.036),dark,b=.012)
        lettering('Detail collector tag %d'%i,'R%02d'%(i+1),(x,-2.49,.223),.109,white,True)
    box('Detail measurement post base',(3.09,-1.5,.227),(.45,.44,.082),bronze,b=.03)
    # Low field directions imprinted into the surface; independent meshes, no decal/texture.
    for x,y,body in ((-2.79,-.98,'DRAIN'),(.26,.72,'FIELD'),(2.63,.03,'READOUT')):
        box('Detail painted floor plate '+body,(x,y,.202),(.91,.22,.021),deep,b=.007)
        lettering('Detail painted floor text '+body,body,(x,y,.215),.118,white,True)

    # Expose a tiny authored calibration key at front wall, separate from user data.
    # Camera and original light system remain intact unless the caller asks for optional tune.
    if add_accent_light:
        ld=bpy.data.lights.new('Detail neutral panel wash','AREA');ld.energy=85;ld.color=(.76,.90,1.);ld.shape='RECTANGLE';ld.size=3.;ld.size_y=1.5
        o=bpy.data.objects.new('Detail neutral panel wash',ld);detail.objects.link(o);all_new.append(o);o.location=(.3,-2.2,4.7)
        o.rotation_euler=(Vector((.25,2.6,1.15))-o.location).to_track_quat('-Z','Y').to_euler()
    if tune_camera:
        cam=s.camera
        if cam is None:raise RuntimeError('original camera missing')
        cam.location=(6.35,-13.7,8.75);cam.rotation_euler=(Vector((0,0,1.25))-cam.location).to_track_quat('-Z','Y').to_euler()
        if cam.data.type=='ORTHO':cam.data.ortho_scale=13.9
    for ob in all_new:
        if 'detail_role' not in ob:ob['detail_role']='original editable station exhibit detail, illustrative not physical weather simulation'
    before=s.frame_current;s.frame_set(before)
    return {"detail_collections":[a.name,detail.name],"objects":len(all_new),"meshes":sum(x.type=='MESH' for x in all_new),"curves":sum(x.type=='CURVE' for x in all_new),"font_objects":sum(x.type=='FONT' for x in all_new),"lights":sum(x.type=='LIGHT' for x in all_new),"materials":[m.name for m in (bronze,dark,deep,sea,chalk,blue,snow,amber,warm,white)],"native_display_driver":cursor.name,"camera_tuned":bool(tune_camera)}

if __name__=='__main__':
    print(build_visual())


