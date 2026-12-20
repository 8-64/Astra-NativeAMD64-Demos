"""CPU HEATER. A molten landscape, a plasma torus and its inhabitants.

All drawing happens in groups of 16 adjacent pixels. 0/1 = camera plane,
2/3/4 = linear ink in RGB order. 15..31 are scratch for the noise octaves.
Coordinates run up from the horizon. One unit is half the display height.
"""
from struct import pack
from .lanes import Lanes


def heat(v,d):
    # Coal, cinnabar, amber, white. Keep the red penumbra desaturated.
    v.high(d,d,0.)
    v.square(20,d)
    v.square(21,20)
    v.tint(d,(324,27,6))
    v.tint(20,(0,109,3))
    v.tint(21,(0,11,45))


def polar(v,x,y,r,a):
    # atan2 in turns. Reflect into an octant, evaluate the minimax polynomial,
    # then undo the reflections. Clamp the central singularity.
    v.dot2(r,x,y); v.root(r,r); v.high(r,r,.0001)
    v.absolute(18,x); v.absolute(19,y)
    v.low(20,18,19); v.high(21,18,19); v.high(21,21,.00001)
    v.inv(22,21); v.mul(20,20,22); v.square(22,20)
    v.scale(23,22,.0208351,-.085133)
    for c in (.180141,-.3302995,.999866):
        v.scale(23,23,22,c)
    v.mul(23,23,20); v.mul(23,23,.15915494)
    v.sub(18,19,18)
    for d,span in ((18,.25),(x,.5),(y,0.)):
        v.scale(24,23,-2.,span)
        v.mul(25,d,1e7 if d==18 else -1e7)
        v.limit(25,25); v.mad(23,24,25)
    v.put(a,23)


def fumes(v):
    # Turbulence feeds the second field upstream of sampling. For the flame
    # front, advect short wavelengths faster than the underlying column.
    v.scale(5,0,2.4,8.15); v.mul(6,1,1.52)
    v.put(7,'sec'); v.msub(6,7,1.75)
    v.clouds(8,5,6,4,.55)
    v.mul(5,0,4.2); v.mad(5,8,2.85)
    v.mul(6,1,2.25); v.msub(6,7,2.86); v.mad(6,8,2.12)
    v.clouds(9,5,6,6,.58)
    v.scale(10,9,2.85,-1.62); v.mad(10,8,1.32)
    v.msub(10,1,1.07); v.sub(10,10,.89)
    v.mul(11,8,9)
    v.tint(11,(62,23,34))
    v.add(10,10,'pulse')
    heat(v,10)


def sparks(v):
    # Two lifts of windborne cinders. Each cell has its own streak length,
    # transverse offset and tilt. The second layer passes close to camera.
    for i,(density,speed,cut) in enumerate(((17.,.49,.78),(6.7,1.14,.86))):
        v.mul(6,1,density*.5)
        v.put(5,'sec'); v.msub(6,5,density*.5*speed)
        v.scale(7,1,.22,'breeze'); v.wave(8,7)
        v.mul(7,0,density); v.mad(7,8,.52)
        v.msub(7,5,density*.16)
        v.hash(9,7,6)
        for xy,k in ((7,149.17),(6,271.23)):
            v.nearest(10,xy); v.sub(xy,xy,10)
            v.mul(10,9,k); v.nearest(11,10); v.sub(10,10,11)
            v.mad(xy,10,.67)
        v.scale(13,9,5.,-4.1)
        v.msub(7,6,13)
        v.scale(12,9,-.88,1.31); v.mul(6,6,12)
        v.dot2(11,7,6)
        v.scale(11,11,(230.,480.)[i],1.)
        v.inv(11,11); v.square(12,11); v.mad(11,12,4.)
        v.sub(9,9,cut); v.high(9,9,0.); v.mul(9,9,11)
        v.tint(9,(693,369,82))


def caldera(v,finale=False):
    # Blood-red solar eclipse over four ridgelines and a lava delta.
    v.add(6,1,'sun_y'); v.dot2(7,0,6); v.root(7,7)
    v.sub(9,7,'sun_size')
    v.scale(10,0,2.,'drift'); v.scale(11,1,3.8,11.)
    v.clouds(12,10,11,6,.61)
    v.mul(10,0,8.); v.mad(10,12,4.)
    v.scale(11,1,10.,'up'); v.mad(11,12,2.)
    v.clouds(13,10,11,4,.59)
    v.mul(14,12,13)
    v.glow(5,9,3.4); v.mul(5,5,14); v.tint(5,(370,63,38))
    v.glow(5,9,22.); v.tint(5,(140,54,9))
    v.mul(5,9,6.); v.absolute(5,5); v.sub(5,14,5)
    v.glow(6,9,186.); v.mad(5,6,.75)
    heat(v,5)
    if finale:
        # The black sun splits open on the final downbeat.
        v.scale(5,9,-7.,.15); v.limit(5,5)
        v.scale(6,14,4.2,-.54); v.mad(6,12,.84)
        v.mul(6,6,5); heat(v,6)
        v.sub(5,9,'blast'); v.glow(5,5,320.)
        v.tint(5,(353,174,42))
    else:
        v.inside(6,9,420.); v.blend(6,(12,6,17))
    v.glow(6,9,22000.); v.tint(6,(430,301,117))
    v.glow(6,9,520.); v.mul(6,6,14); v.tint(6,(393,170,47))
    # Wind streaks and a long tangential glint.
    v.sub(6,12,.54); v.high(6,6,0.); v.mul(6,6,13)
    v.tint(6,(368,104,75))
    v.add(6,1,'sun_y'); v.add(6,6,'sun_size')
    v.glow(6,6,7000.); v.glow(5,0,2.); v.mul(6,6,5)
    v.tint(6,(370,183,68))
    for i,col in enumerate(((146,43,35),(86,22,32),(43,12,22),(12,6,15))):
        v.mul(7,0,2.4+i*.44)
        v.put(6,'progress'); v.mad(7,6,.11+.13*i)
        v.put(8,3.71+i*9.24)
        v.clouds(9,7,8,7,.55)
        v.absolute(10,0)
        v.scale(11,9,-.68,.56+i*.13)
        v.msub(11,10,.16+i*.045)
        v.add(11,11,1)
        v.inside(12,11,412.); v.blend(12,col)
        v.glow(14,11,600.); v.mul(14,14,13)
        v.tint(14,(65,24,10))
    # Perspective map. The channel narrows into a vanishing point.
    v.scale(5,1,-1.,-.24); v.high(5,5,.02); v.inv(6,5)
    v.mul(7,0,6); v.mul(8,6,.47); v.add(8,8,'drift')
    v.clouds(9,7,8,5,.52)
    v.mul(10,7,5.); v.mad(10,9,3.1)
    v.mul(11,8,5.); v.clouds(12,10,11,5,.63)
    v.mul(10,7,.63); v.mad(10,9,1.65); v.sub(10,10,.82)
    v.absolute(10,10); v.scale(11,12,1.84,-.35); v.sub(11,11,10)
    v.mul(11,11,2.1); v.limit(11,11)
    v.scale(13,1,-13.,-4.9); v.limit(13,13)
    v.blend(13,(16,6,14))
    v.mul(11,11,13); v.scale(12,12,2.6,-.26); v.mul(12,12,11)
    heat(v,12)


def daybreak(v):
    caldera(v,True)


def torus(v):
    fumes(v)
    # Oblique orbit, with the apparent tube thickness conserved at the ends
    # of the ellipse. 8 is the angle and 9 the signed radial offset.
    v.put(5,0); v.put(6,1); v.turn(5,6,'lean_c','lean_s')
    v.mul(6,6,'tilt'); polar(v,5,6,7,8)
    v.sub(9,7,'orbit'); v.inv(11,7); v.mul(10,6,11)
    v.square(10,10)
    v.scale(10,10,'ecc',1.); v.rsq(10,10); v.mul(9,9,10)
    v.add(8,8,'spin')
    v.wave(10,8,3.,'breeze'); v.mad(9,10,.038)
    v.wave(10,8,7.,'spin'); v.mad(9,10,.013)
    # Curl billows around a vein of brilliant gas.
    v.mul(5,9,3.8); v.add(5,5,'up')
    v.wave(10,8,1.); v.wave(11,8,1.,.25)
    v.scale(6,9,4.3,3.7)
    v.mul(12,6,10); v.mul(13,6,11)
    v.add(13,13,5)
    v.clouds(14,12,13,5,.59)
    v.sub(5,14,.5); v.mad(9,5,.167)
    v.scale(6,9,8.,'up'); v.mad(6,8,2.)
    v.wave(12,6,.5); v.mad(5,12,.134)
    v.scale(12,9,16.,8.); v.mul(13,12,11); v.mul(12,12,10)
    v.mad(12,5,3.1); v.mad(13,5,2.2); v.add(13,13,'up')
    v.clouds(10,12,13,5,.56)
    v.absolute(6,9); v.glow(5,9,9.); v.tint(5,(120,24,0))
    v.scale(5,6,-5.7,.21); v.mad(5,14,1.14); v.mad(5,10,1.22)
    v.add(5,5,'pulse')
    # Black basalt plates divide the incandescent filaments.
    v.sub(7,6,.128); v.mad(7,10,.048)
    v.inside(11,7,160.); v.blend(11,(11,4,9))
    v.sub(7,10,.49); v.absolute(7,7); v.glow(12,7,1050.)
    v.scale(13,11,-.94,1.); v.mul(13,13,5)
    v.scale(7,6,6.,.12); v.mad(7,12,1.26); v.mad(7,14,.45)
    v.mul(7,7,11); v.add(13,13,7)
    heat(v,13)
    v.glow(5,9,40.); v.mul(5,5,12); v.tint(5,(162,66,23))


def inferno(v):
    # A dive through a braided, fragmenting magma tube.
    v.add(5,0,'yaw'); v.add(6,1,'pitch'); polar(v,5,6,7,8)
    v.add(9,7,.13); v.inv(9,9)
    v.wave(10,9,.21,'breeze')
    v.mad(8,10,.041); v.add(8,8,'spin')
    v.wave(11,8,1.); v.wave(12,8,1.,.25)
    v.scale(13,9,1.85,'rush')
    v.mul(6,12,4.); v.add(6,6,13)
    v.mul(5,11,4.); v.add(5,5,13)
    v.clouds(14,5,6,5,.57)
    v.scale(6,12,8.,13); v.mad(6,14,3.8)
    v.scale(5,11,8.,13); v.mad(5,14,3.)
    v.clouds(10,5,6,5,.56)
    v.scale(5,8,6.,13); v.mad(5,10,.44); v.mad(5,14,.32)
    v.fold(5,5); v.glow(6,5,455.); v.tint(6,(97,28,12))
    v.mad(6,10,2.1); v.mad(6,14,2.33)
    v.add(6,6,'pulse'); v.sub(6,6,2.08)
    v.glow(5,7,28.); v.mad(6,5,1.72)
    heat(v,6)
    v.scale(5,9,1.9,'rush'); v.mad(5,14,.18); v.fold(5,5)
    v.glow(6,5,1820.); v.mul(6,6,10)
    v.tint(6,(302,233,128))


def wyrm(v):
    # A slit pupil opens inside a vortex of radial iris fibres.
    v.add(5,0,'gaze'); v.mul(6,1,1.16)
    polar(v,5,6,7,8)
    v.mul(9,0,3.1); v.scale(10,1,3.1,'drift')
    v.clouds(11,9,10,5,.61)
    v.mad(8,11,.038)
    v.wave(12,8); v.wave(13,8,1.,.25)
    v.scale(10,7,2.8,'up'); v.scale(9,12,18.,10); v.mad(10,13,18.)
    v.clouds(14,9,10,5,.63)
    v.mul(9,12,79.); v.mad(9,7,3.); v.add(9,9,'up')
    v.mul(10,13,79.); v.mad(10,7,3.)
    v.clouds(12,9,10,3,.54)
    v.scale(10,7,-.87,-.247)
    v.mad(10,14,1.89); v.mad(10,12,1.05); v.add(10,10,'pulse')
    v.mul(13,11,12); v.tint(13,(63,15,32))
    v.sub(9,7,.644); v.glow(8,9,800.); v.mad(10,8,.35)
    heat(v,10)
    v.absolute(5,5); v.mul(5,5,'pupil')
    v.square(6,6); v.mad(5,6,3.7)
    v.sub(5,5,1.); v.inside(6,5,55.); v.blend(6,(7,2,9))
    v.glow(6,5,58.); v.tint(6,(385,169,6))
    v.absolute(5,0); v.mad(5,5,.21)
    v.absolute(6,1); v.mad(6,5,.249)
    v.sub(6,6,'lid'); v.mad(6,11,.13)
    v.inside(7,6,-224.); v.blend(7,(18,4,10))
    v.glow(8,6,127.); v.tint(8,(105,21,6))
    v.glow(8,6,5370.); v.tint(8,(311,171,47))
    # Layered basalt scales, edged with hot cracks.
    v.mul(8,0,7.8); v.mul(9,1,8.3); v.mad(9,11,1.64)
    v.nearest(10,9); v.mad(8,10,.5); v.fold(8,8)
    v.sub(9,9,10); v.mad(9,8,.56)
    v.fold(9,9); v.high(8,8,9); v.sub(8,8,.48)
    v.glow(10,8,156.); v.mul(10,10,7); v.mul(10,10,11)
    v.tint(10,(138,31,16))
    v.mul(14,14,7); v.mul(14,14,11); v.tint(14,(85,39,63))
    for x,y,r in ((-.29,.2,.043),(-.37,.138,.016)):
        v.disc(8,0,1,x,y,r); v.inside(9,8,80.); v.tint(9,(202,221,214))


def imp(v):
    # A horned mask cut from obsidian. Smooth unions on the brow, hard
    # subtractions in the sockets, nested crescents for the swept horns.
    fumes(v)
    # The rotating seal of the furnace.
    polar(v,0,1,7,8)
    v.add(9,8,'spin'); v.mul(9,9,12.); v.fold(9,9)
    v.mul(10,7,'mask_size')
    v.sub(11,10,.89); v.glow(12,11,46000.); v.tint(12,(280,143,36))
    v.sub(11,10,.756); v.glow(12,11,44000.); v.tint(12,(201,67,13))
    v.mad(11,9,.22); v.glow(12,11,59000.); v.tint(12,(216,107,19))
    v.sub(9,8,'spin'); v.mul(9,9,96.); v.fold(9,9)
    v.glow(11,9,60.); v.sub(12,10,.829); v.glow(12,12,680.)
    v.mul(11,11,12); v.tint(11,(282,126,37))
    v.mul(5,0,'mask_size'); v.mul(6,1,'mask_size')
    v.add(6,6,'nod'); v.turn(5,6,'rock_c','rock_s')
    v.absolute(5,5)
    v.disc(7,5,6,0.,.04,.446)
    v.oval(8,5,6,.22,-.11,.185,.21); v.low(7,7,8)
    v.box(8,5,6,0.,-.285,.26,.263,.114); v.low(7,7,8)
    v.disc(8,5,6,.36,.606,.441)
    v.disc(9,5,6,.299,.731,.446); v.mul(9,9,-1.); v.high(8,8,9)
    v.sub(9,5,.18); v.mul(9,9,-1.); v.high(8,8,9)
    v.scale(9,6,.24,-.05); v.sub(9,5,9)
    v.sub(9,9,.613); v.high(8,8,9)
    v.scale(9,6,.58,-1.084); v.add(9,9,5); v.high(8,8,9)
    v.low(7,7,8)
    # Sockets cant up towards the temples.
    v.scale(9,5,-.51,6)
    v.oval(10,5,9,.211,-.157,.143,.092)
    v.mul(11,10,-1.); v.high(7,7,11)
    v.scale(11,5,2.15,6)
    v.scale(12,6,-1.,-.24); v.high(11,11,12)
    v.mul(11,11,-1.); v.high(7,7,11)
    # Chevrons and teeth engraved in the ceramic.
    v.mul(11,5,13.); v.fold(11,11); v.sub(11,11,.392)
    v.scale(12,6,-14.,-5.01); v.low(11,11,12)
    v.mul(11,11,.06); v.high(7,7,11)
    v.scale(11,5,-.64,6); v.sub(11,11,.21); v.absolute(11,11)
    v.sub(11,11,.012); v.sub(12,5,.23); v.high(11,11,12)
    v.mul(11,11,-1.); v.high(7,7,11)
    v.mul(12,5,6.2); v.mul(13,6,6.2); v.clouds(14,12,13,6,.59)
    v.scale(9,14,.011,-.0055); v.add(7,7,9)
    v.inside(11,7,370.)
    v.glow(12,7,124.); v.tint(12,(303,52,5))
    v.glow(12,7,9200.); v.tint(12,(480,332,147))
    v.blend(11,(12,6,16))
    v.glow(12,7,1840.); v.mul(12,12,11); v.tint(12,(156,48,29))
    v.glow(12,7,14600.); v.mul(12,12,11); v.tint(12,(221,117,43))
    v.mul(12,11,14); v.tint(12,(41,24,44))
    v.scale(9,14,2.,-.79); v.high(9,9,0.); v.mul(9,9,11)
    v.glow(12,7,414.); v.mul(12,12,9); v.tint(12,(143,64,17))
    v.inside(11,10,138.); v.tint(11,(314,168,21))
    v.glow(11,10,130.); v.tint(11,(130,34,8))
    v.scale(9,5,-.51,6)
    v.disc(12,5,9,.186,-.15,.011); v.glow(12,12,700.)
    v.tint(12,(207,219,251))
    v.add(9,6,.056); v.glow(9,9,9880.); v.glow(12,5,6.)
    v.mul(9,9,12); v.tint(9,(303,70,17))


def draw(p):
    v = Lanes(p)
    h,u,at,ptr,rel = p.hex,p.u32,p.label,p.ptr,p.rel
    p.bss('row',4)
    p.bss('shot',4)
    p.align(16); at('draw')
    h('c7 05');rel('row',-4);u(0)
    h('89 f8 31 d2 b9');u(360000);h('f7 f1')
    # Hold the magma tunnel without changing the progress or music clock.
    h('83 3d');rel('locked',-1);h('00');p.short('74','shot_ready')
    h('b8');u(2)
    at('shot_ready');h('89 05');rel('shot')
    h('62 f2 7d 48 7c ff 62 f2 7d 48 7c f2')
    v.real(7,7); v.real(6,6)
    v.mul(7,7,1./48000); v.mul(6,6,1./360000)

    def store(name,reg=0):
        p.bss(name,4,4)
        if reg: v.put(0,reg)
        h('c5 fa 11 05');rel(name)

    store('sec',7); store('progress',6)
    for name,f in (('drift',.124),('up',-1.23),('spin',.142),('breeze',-.22),('rush',-2.61)):
        v.mul(0,7,f); store(name)
    v.scale(5,6,16.,-.5); v.nearest(4,5); v.sub(5,5,4)
    v.scale(5,5,-1.,.5); v.quart(5,5); v.mul(5,5,.12); store('pulse',5)
    v.scale(0,6,-.19,-.008); store('sun_y')
    v.scale(0,6,2.28,-1.71); v.high(0,0,0.); v.square(0,0)
    v.mul(0,0,6.1); store('blast')
    v.scale(0,6,.193,.199); v.mad(0,5,.043); store('sun_size')
    v.wave(4,7,.096); v.scale(0,4,.63,1.68); store('tilt')
    v.square(0,0); v.sub(0,0,1.); store('ecc')
    v.scale(0,4,.106,.735); v.mad(0,5,.29); store('orbit')
    for cs,sn,f,a in [('lean_c','lean_s',.119,.102),('rock_c','rock_s',.269,.018)]:
        v.wave(4,7,f); v.wave(0,4,a,.25); store(cs)
        v.wave(0,4,a); store(sn)
    for name,f,a,b in (('gaze',.282,.124,0.),('lid',.149,.104,.475),
                       ('pupil',.327,2.4,8.5),('yaw',.21,.47,0.),('pitch',.37,.19,0.),
                       ('nod',.533,.043,.039),('mask_size',.129,.158,1.08)):
        v.wave(0,7,f); v.scale(0,0,a,b)
        if name=='mask_size': v.msub(0,5,.58)
        store(name)
    v.scale(0,7,-.85,51.); v.limit(0,0)
    v.scale(1,7,2.5,0.); v.limit(1,1); v.mul(0,0,1); store('fade')
    # Parallel teams draw four scan lines at a time.
    h('c5 f8 77 53 bf');ptr('fire_worker');h('31 f6 ba');u(8)
    # Leave more scheduling time to the burn kernels during live playback.
    h('83 3d');rel('stress',-1);h('00');p.short('74','render_team')
    h('ba');u(4)
    at('render_team')
    h('31 c9');p.lib('GOMP_parallel');h('5b c3')
    at('fire_worker')
    at('fetch')
    h('b9');u(4);h('f0 0f c1 0d');rel('row')
    h('81 f9');u(720); p.jump('0f 83','fire_done')
    h('69 f1');u(5120);h('81 c6');ptr('pixels')
    h('81 e9');u(360);h('44 8d 51 04')
    h('8b 15');rel('shot');h('8b 14 95');ptr('shots')
    at('row_loop')
    h('b8');u(-640)
    at('packet')
    h('62 f2 7d 48 7c c0 62 f2 7d 48 7c c9')
    v.real(0,0);v.real(1,1);v.z(0x58,0,0,'offsets',full=True)
    v.mul(0,0,1./360);v.scale(1,1,-1./360,-.5/360)
    for i,k in enumerate((7.,3.,11.)): v.put(i+2,k)
    h('ff e2')
    for fn in (caldera,torus,inferno,wyrm,imp,daybreak):
        p.align(64); at(fn.__name__); fn(v)
        p.jump('e9','composite')
    at('composite')
    # A blue flame takes over for the breakdown and the next rise.
    h('83 3d');rel('shot',-1);h('04'); p.jump('0f 82','warm')
    h('83 3d');rel('shot',-1);h('05'); p.jump('0f 87','warm')
    v.mul(5,2,.98); v.mad(5,4,.34)
    v.mul(6,2,.46); v.mad(6,3,.54)
    v.mul(2,2,.225); v.mad(2,4,1.13)
    v.put(3,6); v.put(4,5)
    at('warm')
    sparks(v)
    # Lens falloff and low-amplitude grain. No clipping before this step.
    v.dot2(5,0,1); v.scale(5,5,-.172,1.04); v.mul(5,5,'fade')
    v.mul(6,0,360.); v.mul(7,1,360.); v.add(7,7,'rush'); v.hash(8,6,7)
    v.scale(8,8,7.,-3.5)
    for i in [2,3,4]:
        v.add(i,i,8);v.mul(i,i,5)
        v.high(i,i,0.);v.low(i,i,255.);v.integer(i,i)
    h('62 f1 65 48 72 f3 08 62 f1 6d 48 72 f2 10')
    v.z(0xeb,4,4,3,1,1);v.z(0xeb,4,4,2,1,1)
    h('62 f1 7d 48 7f 26 48 83 c6 40 83 c0 10 3d');u(640)
    p.jump('0f 85','packet')
    h('ff c1 44 39 d1');p.jump('0f 85','row_loop');p.jump('e9','fetch')
    at('fire_done');h('c5 f8 77 c3')
    at('shots')
    for fn in (caldera,torus,inferno,wyrm,imp,torus,imp,daybreak):
        ptr(fn.__name__)
    p.align(64);at('offsets')
    p.raw(pack('<16f', *(i+.5 for i in range(16))))
    v.tail()
