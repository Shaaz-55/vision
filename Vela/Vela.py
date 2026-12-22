import adsk.core as c, adsk.fusion as f, traceback, math
path='/Users/shaaz/Desktop/vision/'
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
        for key,rgb in dict(ink=(27,43,55),sea=(17,164,157),pad=(83,106,118),red=(245,45,38),eye=(7,15,23),pcb=(39,115,91)).items():
            ap=d.appearances.addByCopy(ref,key)
            prop=next((p for p in ap.appearanceProperties if p.name=='Color'),None)
            if prop:prop.value=c.Color.create(*rgb,255)
            colors[key]=ap
    def put(name,b,col='ink'):
        body=root.bRepBodies.add(b)
        body.name=name
        body.material=mat
        if col in colors:body.appearance=colors[col]
        assert body.isSolid
        log(name,round(body.volume,3),body.material.name,round(body.physicalProperties.mass*1000,4))
        return body
    # Frame centre at brow. Y points toward ears.
    b=rr(0,0,0,150,8,13,5)
    op(b,rr(0,1,0,147.6,8,10.6,3.8),True)
    for x,r in [(0,4.3),(-25,3.4),(25,4),(-67,4.3),(67,4.3),(-39,.85),(39,.85)]:
        op(b,rod((x,-6,0),(x,0,0),r),True)
    put('01   Hollow brow | 1.2 mm',b)
    put('02   Rear access cover',rr(0,4.5,0,150,1,13,5),'pad')
    put('Vision + NPU | compact board',box(0,1,0,35,2,10),'pcb')
    put('Camera barrel',rod((0,0,0),(0,-6,0),4.2))
    put('Camera optic',rod((0,-6,0),(0,-6.5,0),3.2),'sea')
    put('Entrance pupil',rod((0,-6.5,0),(0,-6.6,0),2.3),'eye')
    put('IMU + sensor MCU',box(49,1,0,18,2,8),'pcb')
    for s in (-1,1):
        L='R ' if s<0 else 'L '
        def front(x,y,z,y2,r):return rod((s*x,y,z),(s*x,y2,z),r)
        put(L+'Ultrasonic capsule',front(67,3,0,-5,4.15),'pad')
        put(L+'Acoustic face',front(67,-5,0,-5.2,3.35),'eye')
        for j in range(-2,3):
            put(L+'Grille',box(67*s+j,-5.32,0,.35,.24,2*math.sqrt(9-j*j)),'pad')
        put(L+'MEMS mic',front(39,1,0,-2.8,1.8),'eye')
        put(L+'Crossing LED diffuser',rr(51*s,-4.45,0,15,.9,3,1.45),'red')
        dz=0 if s<0 else 3
        put(L+('Forward' if not dz else 'Down 30 deg')+' ToF',rod((25*s,-2.1,0),(25*s,-7.3,-dz),3.15),'sea')
        put(L+'ToF window',rod((25*s,-7.3,-dz),(25*s,-7.82,-dz*1.1),2.35),'eye')
        put(L+'Bridge stem',rod((6*s,4.55,-3),(10*s,12,-17),1.5),'pad')
        put(L+'Soft saddle',rr(11*s,13,-17,5,8,14,2.4),'pad')
        arm=box(s*71,51,-1,5,92,10)
        op(arm,box(s*72,51,-1,5,89,7.6),True)
        points=[(s*71,95,-1),(s*71,111,-1),(s*70,119,-2),(s*69,126,-5),(s*67,134,-11),(s*65,143,-20),(s*64,151,-24)]
        for p,q in zip(points,points[1:]):
            op(arm,rod(p,q,2.35))
            op(arm,t.createSphere(P(*q),.237))
        for j in range(5):
            op(arm,rod((71*s,82+2*j,-7),(71*s,82+2*j,-4),.72),True)
        put(L+'Fixed temple + curved ear hook',arm)
        put(L+'Service lid',box(s*74,51,-1,1,92,10),'pad')
        put(L+'Haptic disc',rod((s*69.6,48,-1),(s*72.8,48,-1),3.5),'sea')
        put(L+'Open ear driver',box(s*71.6,86,-1,3.6,14,7),'pcb')

    put('Repeat / cancel',rod((74.5,28,-1),(76,28,-1),3.6),'sea')
    put('Tether relief',rod((-71,93,-5.6),(-71,95,-15),2),'pad')
    put('Breakaway plug',rod((-71,95,-15),(-71,95,-22),3),'sea')
    def save(n):
        v=a.activeViewport
        cam=v.camera
        cam.isSmoothTransition=False
        cam.cameraType=c.CameraTypes.OrthographicCameraType
        cam.eye=P(206,-365,112)
        cam.target=P(0,60,-6)
        cam.upVector=V(0,0,1)
        v.camera=cam
        v.fit();v.refresh();cam=v.camera;cam.isSmoothTransition=False;cam.viewExtents=cam.viewExtents*1.32;v.camera=cam;v.refresh()
        try: d.isGridVisible=False
        except: pass
        e=d.exportManager
        log(n,e.execute(e.createFusionArchiveExportOptions(path+n+'.f3d')))
        log(e.execute(e.createSTEPExportOptions(path+n+'.step')))
        v.saveAsImageFile(path+n+'.png',1600,1100)
    save('Vela-Frame')
    b=rr(164,33,0,86,53,156,9)
    op(b,rr(164,31,0,82,53,152,7),True)
    for x in [138,190]:
        loop=box(x,65,0,14,11,54)
        op(loop,box(x,64,0,16,9,48),True)
        op(b,loop)
    op(b,rod((164,30,74),(164,30,80),4),True)
    put('Belt case + twin loops',b)
    lid=rr(164,5.5,0,86,2,156,9)
    for z in range(-55,56,10):
        for x in [146,182]:op(lid,rr(x,5,z,28,5,3,1.4),True)
    put('Vented service cover',lid,'pad')
    put('10 Ah bank allowance',box(164,46,0,70,20,140))
    put('Pi 4B allowance',box(164,21,-25,56,22,86),'pcb')
    put('GNSS + antenna',box(144,21,43,30,14,30),'sea')
    put('Audio DSP + amplifier',box(183,21,45,36,13,43),'pcb')
    put('Disconnect buzzer',rod((145,26,68),(145,15,68),6),'red')
    put('Tether jack',rod((164,30,73),(164,30,84),3.8),'sea')
    save('Vela-System')
