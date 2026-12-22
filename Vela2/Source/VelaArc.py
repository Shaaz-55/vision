import adsk.core as c, adsk.fusion as f, traceback, math
path='/Users/shaaz/Desktop/vision/Vela2/'
def run(context):
    with open(path+'build.log','w') as out:
        try: build(lambda *x:print(*x,file=out,flush=True))
        except: out.write(traceback.format_exc())

def build(log):
    a=c.Application.get()
    a.documents.add(c.DocumentTypes.FusionDesignDocumentType)
    d=f.Design.cast(a.activeProduct)
    d.designType=f.DesignTypes.DirectDesignType
    root=d.rootComponent
    t=f.TemporaryBRepManager.get()
    V=c.Vector3D.create
    def P(x,y,z):return c.Point3D.create(x/10,y/10,z/10)
    def box(x,y,z,w,h,k):
        return t.createBox(c.OrientedBoundingBox3D.create(P(x,y,z),V(1,0,0),V(0,1,0),w/10,h/10,k/10))
    def rod(p,q,r):return t.createCylinderOrCone(P(*p),r/10,P(*q),r/10)
    def op(b,u,cut=False):
        assert t.booleanOperation(b,u,f.BooleanTypes.DifferenceBooleanType if cut else f.BooleanTypes.UnionBooleanType)
        return b
    def rr(x,y,z,w,h,k,r):
        b=box(x,y,z,w-2*r,h,k)
        op(b,box(x,y,z,w,h,k-2*r))
        for i in [-1,1]:
            for j in [-1,1]:
                X=x+i*(w/2-r);Z=z+j*(k/2-r)
                op(b,rod((X,y-h/2,Z),(X,y+h/2,Z),r))
        return b
    mats=[m for l in a.materialLibraries for m in l.materials if 'nylon' in m.name.lower() or m.name=='ABS Plastic']
    log([m.name for m in mats])
    mat=next((m for m in mats if 'nylon' in m.name.lower() and 'glass' not in m.name.lower()),mats[0])
    colors={}
    for l in a.materialLibraries:
        ref=next((p for p in l.appearances if 'Plastic - Matte' in p.name),None)
        if ref:break
    if ref:
        for key,rgb in dict(ink=(29,45,56),sea=(28,167,165),pad=(56,79,91),red=(245,45,38),eye=(7,15,23),pcb=(39,115,91),lens=(90,125,131),amber=(255,160,58),ivory=(226,235,219)).items():
            ap=d.appearances.addByCopy(ref,key)
            prop=next((p for p in ap.appearanceProperties if p.name=='Color'),None)
            if prop:prop.value=c.Color.create(*rgb,255)
            colors[key]=ap
    parts=[]
    group='Frame'
    def put(name,b,col='ink'):
        body=root.bRepBodies.add(b)
        body.name=group+'  |  '+name
        body.material=mat
        if col in colors:body.appearance=colors[col]
        assert body.isSolid
        parts.append((group,name,col,body))
        return body
    def rotate(b,axis,deg,p):
        m=c.Matrix3D.create()
        m.setToRotation(math.radians(deg),V(*axis),P(*p))
        assert t.transform(b,m)
        return b
    def side(x,y,z,w,h,k,r):
        return rotate(rr(x,y,z,h,w,k,r),(0,0,1),90,(x,y,z))
    def post(x,y,z,z2,r):return rod((x,y,z),(x,y,z2),r)
    def peg(x,y,z,y2,r):return rod((x,y,z),(x,y2,z),r)
    def cut(b,u):return op(b,u,True)
    def place(name,b,col='ink'):
        return put(hand+name,b,col)
    # 150 x 12 x 9 brow. Face -4, cover +4 to +5.
    brow=rr(0,0,2,150,8,12,5.8)
    cut(brow,rr(0,1,2,147.6,8,9.6,4.6))
    cover=rr(0,4.5,2,150,1,12,5.8)
    cut(brow,peg(0,-6,2,0,4.25))
    for s in (-1,1):
        for x,r in [(66,4.1),(40,.85)]:
            cut(brow,peg(s*x,-6,2,0,r))
        cut(brow,rr(52*s,-3.5,2,15,3,2.5,1.2))
        # Vertical pin sockets for detachable rims
        for x in (26,49):
            cut(brow,post(s*x,1,-5,-2,1.1))
        cut(cover,peg(70.8*s,3,2,6,1.3))
        cut(cover,peg(6.5*s,3,0,6,1.15))
        angle=0 if s<0 else 30
        def depth(y,y2,r):
            return rotate(peg(s*25,y,2,y2,r),(1,0,0),angle,(s*25,-4,2))
        cut(brow,depth(-9,0,3.35))
        hand='R ' if s<0 else 'L '
        group='Sensors'
        place('ToF '+str(angle)+' deg',depth(-5.3,-1.6,3.18),'eye')
        place('Range bezel',depth(-5.6,-5.3,3.12),'pad')
        place('Range window',depth(-5.85,-5.6,2.32),'eye')
        place('Emitter',depth(-5.9,-5.85,.71),'sea')
        place('Ultrasonic transceiver',peg(s*66,-4.2,2,2.8,3.9),'pad')
        place('Acoustic membrane',peg(s*66,-4.34,2,-4.2,3.45),'eye')
        for j in range(-2,3):
            place('Acoustic guard',rr(s*66+j*1.14,-4.49,2,.46,.3,2*math.sqrt(3.3**2-(j*1.14)**2),.22),'pad')
        place('MEMS',peg(s*40,-2.8,2,0,1.5),'eye')
        place('Timed red beacon',rr(s*52,-3.44,2,14.7,1.4,2.3,1.12),'red')
        group='Frame'
        # Nose stem and pad share a flat interface
        stem=peg(6.5*s,4,0,8,1)
        op(stem,rod((6.5*s,7,0),(10*s,12,-14),1.24))
        op(stem,t.createSphere(P(6.5*s,7,0),.125))
        pad=rr(10*s,13,-17,5.6,7.6,14,2.79)
        cut(pad,t.copy(stem))
        place('Push-in bridge support',stem,'pad')
        place('Nose cushion envelope',pad,'pad')
    put('Hollow brow',brow)
    put('Rear plate with ports',cover,'pad')
    group='Sensors'
    put('Vision SoC and imager',box(0,1.5,2,34,2,9),'pcb')
    put('IMU and MCU',box(49,1.5,2,18,2,7),'pcb')
    put('Camera surround',peg(0,-4,2,.5,4.12),'eye')
    put('Camera ring',peg(0,-4.23,2,-4,3.55),'sea')
    put('Lens',peg(0,-4.33,2,-4.23,3),'eye')
    put('Objective',peg(0,-4.4,2,-4.33,1.8),'pad')
    # Opaque plate moves by 10 mm. Shown parked to the right.
    group='Shutter'
    for sign in [-1,1]:
        put('Channel '+str(sign),box(5,-5,2+sign*5,21.6,2,1))
        put('Keeper '+str(sign),box(5,-5.85,2+sign*4.25,21.6,.6,.5),'pad')
        put('End stop '+str(sign),box(5+10.4*sign,-4.96,2,.8,1.92,8))
    slide=rr(10,-4.99,2,9.8,.92,8.8,1.3)
    for j in [-1,0,1]:
        op(slide,rr(10+1.65*j,-5.99,2,.9,1.08,5,.44))
    put('Slide 10 mm toward centre to block camera',slide,'sea')
    # Rounded temple shells with rear flex tails
    for s in (-1,1):
        hand='R ' if s<0 else 'L '
        group='Frame'
        arm=side(71*s,52,1,5,94,10.8,3)
        cut(arm,side(72*s,52,1,5,91.6,8.4,2.2))
        cut(arm,peg(70.8*s,4,2,8,1.3))
        lid=side(74*s,52,1,1,94,10.8,3)
        for j in range(6):
            cut(arm,post(71*s,80+j*2,-5,-2,.65))
        if s<0:cut(arm,post(s*71,94,-6,-2,1.45))
        # single smooth descending profile behind ear
        tail=side(s*71,106,1,4.7,16,6,2.95)
        op(arm,tail)
        pts=[(71*s,111,1)]
        for j in range(1,10):
            u=j/9
            pts.append((s*(71-7*u*u),111+39*u,1-24*(3*u*u-2*u*u*u)))
        for p,q in zip(pts,pts[1:]):
            op(arm,rod(p,q,2.25))
            op(arm,t.createSphere(P(*q),.226))
        place('Vented temple and hook',arm)
        if s>0:
            cut(lid,rod((73*s,31,1),(75*s,31,1),3.55))
        else:
            cut(lid,side(74*s,31,1,2,15.4,5.4,2.65))
        place('Access panel',lid,'pad')
        group='Feedback'
        place('Haptic motor',rod((s*69.6,54,1),(s*72.8,54,1),3.85),'sea')
        place('Open ear speaker',box(s*71.6,85,1,3.6,14,7),'pcb')
        for j,h in enumerate([3,5,7]):
            place('Identity inlay',side(74.61*s,12+j*2.3,1,.22,1.1,h,.5),'sea')
        if s>0:
            place('Repeat or cancel',rod((73,31,1),(76,31,1),3.37),'sea')
            place('Raised centre dot',rod((76,31,1),(76.65,31,1),1.25),'ivory')
        else:
            place('Volume rocker',side(-74.4,31,1,2.8,15,5,2.45),'sea')
            for j in [27,35]:place('Volume ridge',side(-76.15,j,1,.7,1.1,3,.53),'ivory')
    put('Cable relief',post(-71,94,-4.4,-11,2),'pad')
    put('Breakaway collar',post(-71,94,-11,-14,3),'sea')
    put('Removable tether end',post(-71,94,-14,-21,2.8),'ink')
    def save(n):
        log('Saving',n,len(parts))
        v=a.activeViewport
        cam=v.camera
        cam.isSmoothTransition=False
        cam.cameraType=c.CameraTypes.OrthographicCameraType
        cam.eye=P(210,-396,108)
        cam.target=P(0,60,-9)
        cam.upVector=V(0,0,1)
        v.camera=cam
        v.fit();v.refresh()
        cam=v.camera;cam.isSmoothTransition=False;cam.viewExtents*=.86;v.camera=cam;v.refresh()
        e=d.exportManager
        log(n,e.execute(e.createFusionArchiveExportOptions(path+n+'.f3d')))
        log(n,e.execute(e.createSTEPExportOptions(path+n+'.step')))
    # Evaluate the slide envelope at 0.5 mm intervals including both stops.
    for step in range(21):
        test=t.copy(slide)
        m=c.Matrix3D.create()
        m.translation=V(-step*.05,0,0)
        t.transform(test,m)
        for groupname,n,_,b in parts:
            if n.startswith("Slide") or not b.boundingBox.intersects(test.boundingBox): continue
            common=t.copy(test)
            if not t.booleanOperation(common,t.copy(b),f.BooleanTypes.IntersectionBooleanType):log("unresolved shutter check",step,n)
            elif common.isValid and common.volume>1e-7:log("slide clash",step,n,common.volume*1000)
    log("Shutter sampled at 21 positions")
    save('Arc-Open')
    for s in [-1,1]:
        hand='R ' if s<0 else 'L '
        group='Rims'
        x=37.5*s
        rim=rr(x,1,-27.8,57,3.6,47.6,16.2)
        cut(rim,rr(x,1,-27.8,53,6,43.6,14.2))
        cut(rim,rr(x,2.4,-27.8,54.6,2.4,45.2,15))
        for n in (26,49):
            op(rim,post(n*s,1,-4.5,-2.45,.98))
            op(rim,post(n*s,1,-2.69,-2.21,1.22))
            cut(rim,box(n*s,1,-2.93,.56,3,2.4))
        place('Removable rim 53',rim)
        group='Inserts'
        place('Tint blank 1 mm',rr(x,1.7,-27.8,54.2,1,44.8,14.8),'lens')
    save('Arc-Shade')
    group='Pack'
    b=rr(171,33,0,86,53,156,11)
    cut(b,rr(171,31.6,0,83.2,53,153.2,9.6))
    for x in [145,197]:
        loop=side(x,64,0,14,13,56,2.6)
        cut(loop,box(x,63,0,16,10,48))
        op(b,loop)
    cut(b,post(171,30,74,80,4.25))
    cut(b,side(214,20,-33,6,14,7,3.4))
    # Internal prototyping bosses with blind pilots, polymer fastener allowance
    for x in (133,209):
        for z in (-56,56):
            op(b,peg(x,6.5,z,17,4.2))
            cut(b,peg(x,5,z,15,1.05))
    assert b.lumps.count==1
    put('Twin loop case',b)
    lid=rr(171,5.8,0,86,1.4,156,11)
    for x in (133,209):
        for z in (-56,56):cut(lid,peg(x,4,z,8,1.45))
    for z in range(-60,10,5):
        for x in [153,189]:cut(lid,rr(x,5,z,29,5,2.5,1.2))
    cut(lid,peg(153,3,38,8,7))
    cut(lid,rr(188,5,38,23,5,10,4.9))
    put('Removable vent panel',lid,'pad')
    guard=peg(153,1,38,5.1,10)
    cut(guard,peg(153,0,38,6,7))
    put('Recess guard',guard)
    group='Pack controls'
    put('SOS hold',peg(153,2.5,38,9,6.6),'amber')
    for j in [-1,0,1]:put('SOS dots',peg(153+j*3.4,1.7,38,2.5,1.05),'ivory')
    put('Remote assist permission switch bed',rr(188,5.7,38,22.6,2.4,9.6,4.7),'eye')
    sw=rr(182,3.1,38,10,2.8,9,4.4)
    for j in [-1,0,1]:op(sw,rr(182+j*2,1.35,38,.9,.7,5,.44))
    put('Offline default - slide to enable sharing',sw,'sea')
    put('Sharing status lamp',peg(195,4,38,4.5,2),'ivory')
    put('USB C recess',side(212,20,-33,3.6,13,6,2.95),'eye')
    put('10 Ah removable battery envelope',box(171,46,0,70,20,140),'ink')
    put('Pi 4B envelope',box(171,21,-25,56,22,86),'pcb')
    put('Satellite receiver',box(151,26,43,30,14,30),'sea')
    put('Audio and stereo amp',box(190,26,45,36,13,43),'pcb')
    put('Tether alarm',peg(152,15,68,26,6),'red')
    put('Cable jack',post(171,30,73,84,3.8),'sea')
    save('Arc-System')
    import csv,struct
    with open(path+'parts.csv','w') as stream,open(path+'Source/Arc.mesh','wb') as mesh:
        csvout=csv.writer(stream)
        csvout.writerow(['group','part','finish','volume cm3','PA12 proxy g'])
        for i,(g,n,col,b) in enumerate(parts):
            csvout.writerow([g,n,col,round(b.volume,5),round(b.physicalProperties.mass*1000,5)])
            calc=b.meshManager.createMeshCalculator()
            calc.surfaceTolerance=.002
            m=calc.calculate()
            xyz=m.nodeCoordinatesAsDouble
            indices=m.nodeIndices
            mesh.write(struct.pack('<iii',i,len(xyz),len(indices)))
            mesh.write(struct.pack('<%sd'%len(xyz),*xyz))
            mesh.write(struct.pack('<%si'%len(indices),*indices))
    log('Mesh completed')
    # Detect nonzero intersections. Touching faces are permitted.
    for i,(g,n,col,b) in enumerate(parts):
        for g2,n2,_,b2 in parts[:i]:
            if not b.boundingBox.intersects(b2.boundingBox):continue
            common=t.copy(b)
            if t.booleanOperation(common,t.copy(b2),f.BooleanTypes.IntersectionBooleanType):
                if common.isValid and common.volume>1e-7:log('Overlap mm3',n,n2,common.volume*1000)
            else:log('check',n,n2)
    log('Done')
