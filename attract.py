"""ATTR9 native attract controller. Uses live World objects, never video playback."""
from inhabitants import World, Actor, relative
from flight import Terrain
from combat import populate
from spoilers import spawn
from render import Frame
from stargate_graphics import PALETTE, picture
from messages import paint, GLYPHS
from bonus_font import text
from stargate_render import draw

# ATTR9 PHSTAB: duration, input mask; checkpoints are LNDCNT, MANCTR.
SCRIPT=bytes.fromhex('30 02 0C A2 FF 13 00 05 82 18 00 FF 13 01 20 01 0C A2 FF 12 01 18 02 FF 12 02 1A 01 0D A2 FF 11 02 1C 02 FF 11 03 1A 01 07 22 FF 10 03 19 02 2C 92 28 02 1C 12 FF 10 04 09 01 98 02 00 00')
FIGHTS=((0xb000,8,'firebomber',0x3227),(0x8000,20,'yllabian',0x3627),(0x8000,10,'dynamo',0x3327),(0,0,'munchie',0x2d27))
# EMTAB original packed coordinates, frame count and delay.
CATALOG=((('PRBP1',),1,0x6696),(tuple('YLPL'+str(i) for i in range(5)),8,0x1d4a),(tuple('LNDP'+str(i) for i in range(1,5)),3,0x6848),(tuple('TIEP'+str(i) for i in range(1,5)),8,0x1372),(('BMSP0','BMSP1','BMSP2'),8,0x47ba),(('SCZP1',),1,0x7d70),(tuple('FBMR'+str(i) for i in range(4)),1,0x3c3c),(tuple('DYN'+str(i) for i in range(4)),2,0x1294),(tuple('UFNP'+str(i) for i in range(1,8)),2,0x7e4a),(tuple('FBALL'+str(i) for i in range(8)),2,0x563c),(('MIS0','MIS1'),4,0x2c98),(('SWPIC1',),1,0x7c9a),(('BMRP0','BMRP1','BMRP2'),8,0x36ba),(('MCHGP0','MCHGP1','MCHGP2'),8,0x5dbc))
LABELS=((0x0c58,'YLLABIAN SPACE GUPPY-200',15),(0x6058,'LANDER-150',4),(0x0c7e,'BOMBER-250',13),(0x2dc8,'PHRED-200 BIG RED-200 MUNCHIES-50',3),(0x767e,'MUTANT-150',12),(0x3030,'FIREBOMBER-250   FIREBALL-100',13),(0x60a2,'POD-1000   SWARMER-150',2),(0x0ca2,'DYNAMO-200   SPACE HUM-100',9),(0x7858,'BAITER-200',3))
class DemoWorld(World):
    def check_wave_clear(self):pass
    def integrate(self):
        for a in self.humans+self.enemies:
            if getattr(a,"phantom",False):a.active=True
        super().integrate()
    def points(self,*args,**kwargs):pass
    def lander(self,e):
        if getattr(e,'phantom',False):
            if e.state=='lift':return
            if e.py>=0xd0:
                e.y=0xd400;e.vy=-128;e.state='lift';e.target.vy=-128;e.target.state='abducted'
            e.wake=self.tick+1
        else:super().lander(e)

def scene(bgl, wave=1, rng=None):
    w=DemoWorld()
    if rng is not None:w.rng=rng
    w.step();w.bonus_humans=10;w.start_wave(wave)
    w.humans.clear();w.enemies.clear();w.shots.clear();w.lasers.clear();w.popups.clear();w.enemy_explosions.clear()
    w.reserve=0;w.spawn_timer=999999;w.spoiler_timer=999999;w.bozo=False
    w.bgl=bgl;w.terrain=Terrain(bgl);w.plabx=(bgl+0x800)&65535;w.lives=1;w.bombs=0;w.inviso_energy=0;w.attract=True
    w.gate_lock=999999;w.planet_pending=False
    # Keep the initialized gate visible in every live attract scene.
    # Demo transitions remain script-controlled; the gate lock stays active.
    w.demo_gate=True
    return w

class Attract:
    def __init__(self):
        self.phase='gate';self.age=0;self.index=-1;self.checkpoints=[];self.thrust=False
        self.world=scene(0);self.world.gate_x=0x3000;self.world.gate_y=128;self.world.gate_lock=0;self.world.demo_gate=True;self.world.test_invulnerable=True
        self._phantoms()
    def _phantoms(self):
        w=self.world
        for i in range(4):
            x=(0xa000+i*0x1800)&65535
            h=Actor('human',x,0xe000,state='walk');h.phantom=True;e=Actor('lander',x,(0xc0-i*0x28)<<8,vy=512,state='seek',target=h,wake=w.tick+1);e.phantom=True
            w.humans.append(h);w.enemies.append(e)
    def rescue(self):
        old=self.world;self.phase='rescue';self.age=0;self.world=scene(0x8000);self.world.test_invulnerable=True;self.world.enemies=old.enemies;self.world.humans=old.humans
        # PH1 clears the playfield, not the original SGSTV object.
        # Preserve its fixed world position; the attract script owns transitions.
        self.world.gate_x=old.gate_x;self.world.gate_y=old.gate_y;self.world.demo_gate=True
        for e in self.world.enemies:e.wake=self.world.tick+1
        self.pc=0;self.left=0;self.mask=0
    def fight(self):
        self.index+=1;self.age=0;self.thrust=False
        if self.index>=len(FIGHTS):
            from copy import copy
            self.catalog_rng=copy(self.world.rng);self.catalog_color=self.catalog_rng.seed&31
            self.phase='catalog';return
        self.phase='fight';bgl,n,kind,_=FIGHTS[self.index];w=self.world=scene(bgl,2,rng=self.world.rng)
        w.play16+=(w.rng.rand()&63)*256-0x2000;w.plax16=(0x50+(w.rng.lo&63)-32)<<8;w.plabx=(bgl+((w.plax16>>2)&0xffe0))&65535
        if not w.rng.hi&128:w.direction=-1
        populate(w,{kind:n});label={'firebomber':LABELS[5],'yllabian':LABELS[0],'dynamo':LABELS[7],'munchie':LABELS[3]}[kind];w.demo_label=(FIGHTS[self.index][3],label[1],label[2]);self.vertical=0;self.vtimer=1;self.atimer=1;self.rtimer=w.rng.seed>>1;self.dead=0
    def step(self):
        self.age+=1;w=self.world
        if self.phase=='gate':
            self.thrust=True;w.step(thrust=True)
            if self.age>=96:self.phase='gate_fade';self.age=0
        elif self.phase=='gate_fade':
            # PH1: NITRV 28 suspends process callbacks; existing velocities
            # still advance while the DIM sequence runs.
            for a in w.humans+w.enemies:a.y+=a.vy;a.x=(a.x+a.vx)&65535
            if self.age>=28:self.rescue()
        elif self.phase=='rescue':
            fire=reverse=False
            if not self.left:
                while SCRIPT[self.pc]==255:
                    expected=tuple(SCRIPT[self.pc+1:self.pc+3]);actual=(16+sum(e.kind=='lander' for e in w.enemies),sum(h.state=='carry' for h in w.humans));self.checkpoints.append((expected,actual));self.pc+=3
                    if actual!=expected:self.fight();return
                self.left,self.mask=SCRIPT[self.pc:self.pc+2];self.pc+=2
                if not self.left:self.fight();return
                fire=bool(self.mask&32);reverse=bool(self.mask&16)
            self.thrust=bool(self.mask&2);w.last_fire=False if fire else w.last_fire
            if reverse:w.reverse_lock=0
            w.step(thrust=self.thrust,up=bool(self.mask&1),down=bool(self.mask&128),fire=fire,reverse=reverse);self.left-=1
        elif self.phase=='fight':
            if self.dead:
                w.step();self.dead-=1
                if not self.dead:self.fight()
                return
            if self.age>=768:self.fight();return
            if self.index==3 and (self.age-1)%50==0:
                e=spawn(w,'baiter_master');e.shot=w.rng.rmax(24)
            r=w.rng;self.vtimer=(self.vtimer-1)&255
            changed=True
            if w.screen_y<=0x48:self.vertical=128
            elif w.screen_y>=0xc0:self.vertical=1
            elif not self.vtimer:self.vertical=0
            elif r.rand()>=0xfc:self.vertical=128 if r.rand()&1 else 1
            else:changed=False
            if changed:self.vtimer=r.rand()>>2
            self.atimer=(self.atimer-1)&255
            if not self.atimer:self.thrust=r.rand()<=128;self.atimer=r.seed>>2
            fire=r.rand()<=12;self.rtimer=(self.rtimer-1)&255;rev=not self.rtimer
            if rev:self.rtimer=r.seed|16;w.reverse_lock=0
            if fire:w.last_fire=False
            w.step(thrust=self.thrust,up=self.vertical==1,down=self.vertical==128,fire=fire,reverse=rev)
            if w.death_timer:self.dead=108
        elif self.phase=='catalog':
            if hasattr(self,'catalog_rng'):
                self.catalog_rng.rand()
                if self.age%9==3:self.catalog_color=self.catalog_rng.seed&31
            if self.age>=14*8+1+10*4+30*9*6:self.phase='done'
    def draw(self):
        if self.phase=='catalog':return self.catalog()
        rgb=draw(self.world,self.thrust)
        if self.phase=='gate_fade':
            level=max(0,28-self.age);return bytes(v*level//28 for v in rgb)
        return rgb
    def catalog(self):
        f=Frame();p=list(PALETTE)
        from stargate_render import COLTAB,TCTAB
        # ONCOL -> CBOMB: white title / blank mutant for 3 ticks,
        # then both share the SEED-selected colour for 6 ticks.
        c=COLTAB[getattr(self,'catalog_color',0)]
        p[10],p[12]=(255,0) if self.age%9<3 else (c,c)
        if self.age>=6:p[13:16]=TCTAB[(self.age//6-1)%3]
        for i,(frames,rate,addr) in enumerate(CATALOG):
            if self.age<i*8:break
            name=frames[((self.age-i*8)//rate)%len(frames)];ww,hh,data=picture(name);f.packed(2*(addr>>8),addr&255,ww,hh,data)
        for i,(addr,label,c) in enumerate(LABELS):
            if self.age<113+i*4:continue
            x,y=2*(addr>>8),addr&255
            # TEXT31 MCHAP changes TEXCOL twice within the same message.
            if i==3:
                for segment,col in (('PHRED-200',8),(' BIG RED-200',15),(' MUNCHIES-50',3)):
                    paint(f,x,y,segment,col)
                    x+=sum(2*len(GLYPHS[ch]) for ch in segment)
            else:paint(f,x,y,label,c)
        if self.age>=149:text(f,0x2f*2,0x76,'STARGATE   ENEMIES',10)
        return f.rgb(p)
