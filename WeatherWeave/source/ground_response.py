"""WX ground-response teaching module. Blender 4.5.3 LTS.
Original authored geometry/nodes/shaders; no external dependencies/assets.
install(scene) adds an editable deterministic snow / liquid / drain study to a built station.
It does NOT save or replace the supplied scene. All quantities use illustration units only.
"""
import bpy, math

def install(scene=None):
    scene=scene or bpy.context.scene
    ctrl=bpy.data.objects.get("Forecast Dial")
    if ctrl is None or any(p not in ctrl for p in ("Snow Mix","Wind Drift","Density")):
        raise RuntimeError("Build the Forecast Dial before this module.")
    if bpy.data.objects.get("WX Catchment State") or bpy.data.collections.get("WX Advanced Surface"):
        raise RuntimeError("Ground module already installed: refusing duplicates.")
    collection=bpy.data.collections.new("WX Advanced Surface"); scene.collection.children.link(collection)
    def mesh_object(name,v,f):
        m=bpy.data.meshes.new(name+" / editable mesh"); m.from_pydata(v,[],f); m.update()
        ob=bpy.data.objects.new(name,m); collection.objects.link(ob); return ob
    def attr(m,name,typ,vals):
        a=m.attributes.new(name,typ,"POINT")
        for it,val in zip(a.data,vals): it.value=val
    def gm(name,params=()):
        g=bpy.data.node_groups.new(name,"GeometryNodeTree"); g.interface.new_socket(name="Geometry",in_out="INPUT",socket_type="NodeSocketGeometry")
        for nam,default,lo,hi in params:
            s=g.interface.new_socket(name=nam,in_out="INPUT",socket_type="NodeSocketFloat"); s.default_value=default; s.min_value=lo; s.max_value=hi
        g.interface.new_socket(name="Geometry",in_out="OUTPUT",socket_type="NodeSocketGeometry")
        return g
    def api(tree):
        def new(typ,label,x,y):
            n=tree.nodes.new(typ); n.label=label; n.location=(x,y); n.width=177; return n
        def link(dst,value):
            if isinstance(value,bpy.types.NodeSocket): tree.links.new(value,dst)
            else: dst.default_value=value
        def op(kind,a,b,lab,x,y):
            n=new("ShaderNodeMath",lab,x,y); n.operation=kind; link(n.inputs[0],a)
            if b is not None: link(n.inputs[1],b)
            return n.outputs[0]
        def read(key,typ,x,y):
            n=new("GeometryNodeInputNamedAttribute",key,x,y); n.data_type=typ; n.inputs["Name"].default_value=key; return n.outputs["Attribute"]
        def store(geom,key,value,typ,x,y):
            n=new("GeometryNodeStoreNamedAttribute",key,x,y); n.domain="POINT"; n.data_type=typ; n.inputs["Name"].default_value=key
            link(n.inputs["Geometry"],geom); link(n.inputs["Value"],value); return n.outputs["Geometry"]
        return new,link,op,read,store
    def material(name,c,metal=.0,rough=.38,emission=.0):
        m=bpy.data.materials.new(name); m.diffuse_color=(*c,1); m.use_nodes=True; p=m.node_tree.nodes.get("Principled BSDF")
        p.inputs["Base Color"].default_value=(*c,1);p.inputs["Metallic"].default_value=metal;p.inputs["Roughness"].default_value=rough
        p.inputs["Emission Color"].default_value=(*c,1);p.inputs["Emission Strength"].default_value=emission;return m
    soil=material("WX porcelain / wet slate to frost",(.065,.26,.24),.1,.39)
    st=soil.node_tree; new,link,op,_,_=api(st); bs=st.nodes.get("Principled BSDF"); bs.location=(460,240)
    st.nodes.get("Material Output").location=(780,240)
    sattr=new("ShaderNodeAttribute","Live snowpack", -660,230); sattr.attribute_name="wx_snowpack"
    ct=new("ShaderNodeValToRGB","Patina → glaze → pearly frost", -360,240);ct.width=280
    cr=ct.color_ramp; cr.elements[0].color=(.026,.105,.11,1);cr.elements[1].color=(.9,.97,1,1)
    for a,c in ((.07,(.069,.26,.27,1)),(.23,(.27,.52,.49,1)),(.47,(.74,.88,.86,1))):
        e=cr.elements.new(a);e.color=c
    link(ct.inputs[0],sattr.outputs["Fac"]); link(bs.inputs["Base Color"],ct.outputs[0])
    r=op("ADD",.22,op("MULTIPLY",.34,sattr.outputs["Fac"],"Fresh snow is matte",-390,-35),"Surface roughness",-110,-60)
    link(bs.inputs["Roughness"],r)
    enamel=material("WX basin edge / petrol enamel",(.035,.11,.14),.4,.32)
    trim=material("WX catchment trim / satin ochre",(.52,.29,.104),.66,.3)
    stream=material("WX laminar study / glacier cyan",(.038,.51,.64),.46,.19,.18)
    ivory=material("WX basin print / linen",(.83,.87,.69),.02,.47)
    def bevel_box(name,cen,dims,mat):
        vx=[(cen[0]+a*dims[0]/2,cen[1]+b*dims[1]/2,cen[2]+c*dims[2]/2) for a,b,c in ((-1,-1,-1),(1,-1,-1),(1,1,-1),(-1,1,-1),(-1,-1,1),(1,-1,1),(1,1,1),(-1,1,1))]
        o=mesh_object(name,vx,[(0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)])
        o.data.materials.append(mat);m=o.modifiers.new("Machined enamel edge","BEVEL");m.width=min(dims)*.19;m.segments=3;return o
    # Three observation beds, no heads-up overlay. Sloped editable topology forms shallow trays.
    centres=(-1.78,0.,1.78); y0=-.13; rx=.768; ry=.48; nx=13; ny=9; verts=[];faces=[];basins=[]
    for b,cx in enumerate(centres):
        ix=len(verts)
        for j in range(ny):
            v=j/(ny-1)
            for i in range(nx):
                u=2*i/(nx-1)-1; x=cx+rx*u; y=y0+ry*(-1+2*v)
                z=.255+.077*v+.029*u*u+.012*math.sin(2*math.pi*(u+.16*b))*math.sin(math.pi*v)
                verts.append((x,y,z));basins.append(b)
        for j in range(ny-1):
            for i in range(nx-1):
                a=ix+i+nx*j;faces.append((a,a+1,a+1+nx,a+nx))
        bevel_box("WX Basin %d • aluminum sole"%(b+1),(cx,y0,.22),(1.62,1.05,.054),enamel)
        for dx in (-.802,.802): bevel_box("WX Basin %d • edge guard"%(b+1),(cx+dx,y0,.291),(.036,1.045,.101),trim)
        bevel_box("WX Basin %d • back dam"%(b+1),(cx,y0+.519,.31),(1.63,.043,.12),enamel)
        for sign in (-1,1): bevel_box("WX Basin %d • spillway cheek"%(b+1),(cx+sign*.477,y0-.517,.262),(.665,.037,.076),enamel)
        # Open spillway with two thin guide rails and a standing floor under the animated flow.
        bevel_box("WX Basin %d • spillway floor"%(b+1),(cx,-.997,.215),(.294,.714,.031),enamel)
        for dx in (-.16,.16):bevel_box("WX Basin %d • drain rail"%(b+1),(cx+dx,-.997,.239),(.018,.716,.056),trim)
    ground=mesh_object("WX Catchment State",verts,faces);ground.data.materials.append(soil)
    for poly in ground.data.polygons:poly.use_smooth=True
    attr(ground.data,"wx_basin","INT",basins)
    attr(ground.data,"wx_side","FLOAT",[float(b-1) for b in basins])
    attr(ground.data,"wx_capture","FLOAT",[(.74,1.,.86)[b] for b in basins])
    attr(ground.data,"wx_release","FLOAT",[(.11,.19,.26)[b] for b in basins])
    g=gm("WX / 03 • Surface water balance replay",(("Snow Mix",0,0,1),("Wind Drift",.65,-2,2),("Density",1,0,1)))
    new,link,op,read,store=api(g); gi=new("NodeGroupInput","Controller & bare beds",-2450,600)
    scene_time=new("GeometryNodeInputSceneTime","Current frame",-2450,205).outputs["Frame"]
    last=op("MINIMUM",181,op("MAXIMUM",1,scene_time,"First tick = 1",-2210,260),"Replay to current frame",-1980,275)
    side=read("wx_side","FLOAT",-2480,-200); cap=read("wx_capture","FLOAT",-2480,-465)
    expose=op("ADD",1,op("MULTIPLY",.22,op("MULTIPLY",side,gi.outputs["Wind Drift"],"Windward / leeward",-2200,-145),"Contrasting exposure",-1980,-180),"Exposure factor",-1750,-150)
    p=op("MULTIPLY",op("MULTIPLY",.018,gi.outputs["Density"],"Event dose",-2190,-590),op("MULTIPLY",cap,expose,"Effective capture",-1490,-260),"Input / unit tick",-1240,-245)
    ini=store(gi.outputs["Geometry"],"wx_memory",(0,0,0),"FLOAT_VECTOR",-1750,690)
    begin=new("GeometryNodeRepeatInput","Rebuild without simulation cache",-1050,690);end=new("GeometryNodeRepeatOutput","Conserved stores + drain",1770,670);begin.pair_with_output(end)
    link(begin.inputs["Iterations"],last);link(begin.inputs["Geometry"],ini)
    t=op("ADD",begin.outputs["Iteration"],1,"Time tick (1-based)",-850,405)
    a=op("DIVIDE",op("SUBTRACT",t,31,"Start transition",-640,370),60,"Ramp up",-425,365)
    b=op("DIVIDE",op("SUBTRACT",181,t,"End event",-650,140),60,"Ramp down",-425,100)
    hist=op("MAXIMUM",0,op("MINIMUM",1,op("MINIMUM",a,b,"Prior history",-190,295),"Ceiling",30,285),"Clamp",258,288)
    choose=new("GeometryNodeSwitch","Live control for current step",490,365);choose.input_type="FLOAT"
    is_last=op("GREATER_THAN",t,op("SUBTRACT",last,.5,"Boundary",-635,-86),"Last tick?",-390,-130)
    link(choose.inputs["Switch"],is_last);link(choose.inputs["False"],hist);link(choose.inputs["True"],gi.outputs["Snow Mix"])
    snow=choose.outputs[0]; rain=op("SUBTRACT",1,snow,"Liquid fraction",725,180)
    prev=read("wx_memory","FLOAT_VECTOR",-775,-385); sep=new("ShaderNodeSeparateXYZ","Previous S, W, E",-580,-380);link(sep.inputs[0],prev)
    snow_in=op("MULTIPLY",p,snow,"Snowfall",750,575)
    stock=op("ADD",sep.outputs["X"],snow_in,"Snow before thaw",980,615)
    mf=op("SUBTRACT",1,op("MULTIPLY",.18,side,"Thermal contrast",-190,-425),"Thaw factor",42,-422)
    meltcap=op("MULTIPLY",mf,op("ADD",.002,op("MULTIPLY",.006,rain,"Rain warmth",970,-80),"Base thaw",1200,-80),"Thaw capacity",1430,-100)
    melt=op("MINIMUM",stock,meltcap,"Thaw (no negative ice)",1650,175)
    s1=op("SUBTRACT",stock,melt,"New snow store",1880,410)
    wet=op("ADD",sep.outputs["Y"],op("ADD",op("MULTIPLY",p,rain,"Rainfall",970,150),melt,"Liquid supply",1880,140),"Water before outlet",2110,135)
    k=read("wx_release","FLOAT",1890,-180)
    q=op("MULTIPLY",wet,k,"Outlet flux Q",2345,70); w1=op("SUBTRACT",wet,q,"Retained liquid W",2570,160); e1=op("ADD",sep.outputs["Z"],q,"Cumulative drain E",2570,-115)
    comb=new("ShaderNodeCombineXYZ","S, W, E — atomic update",2800,380)
    for dest,value in zip(comb.inputs,(s1,w1,e1)):link(dest,value)
    nex=store(begin.outputs["Geometry"],"wx_memory",comb.outputs[0],"FLOAT_VECTOR",3040,660)
    end.location=(3300,670);link(end.inputs["Geometry"],nex)
    cur=read("wx_memory","FLOAT_VECTOR",3320,120);ss=new("ShaderNodeSeparateXYZ","Final water balance",3545,163);link(ss.inputs[0],cur)
    ins=last; first=end.outputs["Geometry"]; finalfx=op("MULTIPLY",ss.outputs["Y"],op("DIVIDE",k,op("SUBTRACT",1,k,"Retention",3360,-305),"Release ratio",3565,-330),"Last flux",3785,-280)
    vals=(("wx_snowpack",ss.outputs["X"]),("wx_runoff",ss.outputs["Y"]),("wx_discharge",ss.outputs["Z"]),("wx_outflow",finalfx),("wx_precip",op("MULTIPLY",p,last,"Total input",3790,-540)))
    geo=first
    for i,(nam,val) in enumerate(vals):geo=store(geo,nam,val,"FLOAT",3560+i*215,710)
    pos=new("ShaderNodeCombineXYZ","Snow depth + thin liquid film",4570,255)
    h=op("ADD",op("MULTIPLY",ss.outputs["X"],.155,"Illustrative snow depth",4050,222),op("MULTIPLY",ss.outputs["Y"],.085,"Wet surface depth",4050,-65),"Total displacement",4320,175);link(pos.inputs["Z"],h)
    move=new("GeometryNodeSetPosition","Keep the base terrain editable",4750,705);link(move.inputs["Geometry"],geo);link(move.inputs["Offset"],pos.outputs[0])
    go=new("NodeGroupOutput","Surface & attribute inspection",4980,720);link(go.inputs[0],move.outputs[0])
    mm=ground.modifiers.new("03 • Accumulation, melt and runoff","NODES");mm.node_group=g
    for it in g.interface.items_tree:
        if it.item_type=='SOCKET' and it.in_out=='INPUT' and it.name in ("Snow Mix","Wind Drift","Density"):
            mm[it.identifier]=ctrl[it.name]; path='modifiers["'+mm.name+'"]["'+it.identifier+'"]'
            fc=ground.driver_add(path); driver=fc.driver; driver.type="AVERAGE";v=driver.variables.new();v.name="v";v.type="SINGLE_PROP";v.targets[0].id=ctrl;v.targets[0].data_path='["'+it.name+'"]'
    # Narrow outflow ribbons sample the simulated bed. No water is generated at Q=0.
    rv=[];rf=[];ri=[];ru=[];rt=[];rxs=[]
    for b,cx in enumerate(centres):
        base=len(rv)
        for j in range(17):
            for i in range(5):
                u=(i-2)/2; phase=j/16
                rv.append((cx+.115*u,-.65-.70*phase,.248-.009*phase));ri.append(b*117+58);ru.append(u);rt.append(phase);rxs.append(cx)
        for j in range(16):
            for i in range(4):
                a=base+j*5+i;rf.append((a,a+5,a+6,a+1))
    ribbon=mesh_object("WX Runoff Ribbons",rv,rf);ribbon.data.materials.append(stream)
    for n,ty,vs in (("wx_probe","INT",ri),("wx_unit_x","FLOAT",ru),("wx_length","FLOAT",rt)):attr(ribbon.data,n,ty,vs)
    htree=gm("WX / 04 • Read outflow at three spillways");new,link,op,read,store=api(htree);gi=new("NodeGroupInput","Spillway meshes",-850,400);go=new("NodeGroupOutput","Visible runoff",1430,480)
    obs=new("GeometryNodeObjectInfo","Catchment output (local coordinates)",-860,30);obs.inputs["Object"].default_value=ground
    samp=new("GeometryNodeSampleIndex","Read each basin's center sensor",-365,164);samp.data_type="FLOAT";samp.domain="POINT";link(samp.inputs["Geometry"],obs.outputs["Geometry"]);link(samp.inputs["Value"],read("wx_outflow","FLOAT",-830,-220));link(samp.inputs["Index"],read("wx_probe","INT",-820,-450))
    val=samp.outputs["Value"]; t1=new("GeometryNodeInputSceneTime","Illustration time",-430,-225).outputs["Frame"]; pv=read("wx_length","FLOAT",-420,-405)
    width=op("MINIMUM",1,op("MULTIPLY",44,val,"Q to visual width",-152,250),"Capped width",78,240)
    dx=op("MULTIPLY",op("SUBTRACT",width,1,"Width correction",305,225),op("MULTIPLY",.115,read("wx_unit_x","FLOAT",-125,-127),"Width baseline",96,-90),"Narrow to flux",534,204)
    phi=op("SUBTRACT",op("MULTIPLY",pv,17,"Capillary crest",-120,-410),op("MULTIPLY",.34,t1,"Wave phase",-123,-620),"Travel",91,-405)
    dz=op("MULTIPLY",op("SINE",phi,None,"Ripple (illustrative)",305,-395),op("MULTIPLY",.009,width,"Water crest amplitude",307,-170),"Flow ripple",535,-120)
    vec=new("ShaderNodeCombineXYZ","Width and ripple",740,112);link(vec.inputs["X"],dx);link(vec.inputs["Z"],dz)
    moved=new("GeometryNodeSetPosition","Subject to measured outlet",949,468);link(moved.inputs["Geometry"],gi.outputs[0]);link(moved.inputs["Offset"],vec.outputs[0])
    dead=op("LESS_THAN",val,1e-6,"No input = no ribbon",741,-196)
    delete=new("GeometryNodeDeleteGeometry","Suppress dry spillway",1173,468);delete.domain="POINT";link(delete.inputs["Geometry"],moved.outputs[0]);link(delete.inputs["Selection"],dead);link(go.inputs[0],delete.outputs[0])
    mod=ribbon.modifiers.new("04 • Sample drainage and ripple","NODES");mod.node_group=htree
    ground["WX model"]="Dimensionless teaching water balance; editable native GN Repeat, no cache / no CFD."
    ground["WX state"]="POINT attrs: wx_snowpack S, wx_runoff W, wx_discharge cumulative E, wx_outflow instantaneous Q, wx_precip total P. S+W+E=P."
    ground["WX controls"]="Current Snow Mix drives final tick; earlier ticks use editable default five-knot historical forecast. Wind and Density apply to whole historical replay."
    return ground,ribbon
