"""TREKC5 ROCK0/ROKSUB: native packed-coordinate particle effect.
Private RNG and raster IRQ scheduling are approximated, not cycle matched.
"""
from random import Random
from flight import signed
DIST=(0x07,0x01,0x03,0,3,3,1,7)
COL=(0x38,0x39,0x3a,0x3b,0x3c,0x3d,0x3e,0x3f,0x37,0x2f,0x27,0x1f,0x17,0x47,0x47,0x87,0x87,0xc7,0xc7,0xc6,0xc5,0xcc,0xcb,0xca,0xda,0xe8,0xf8,0xf9,0xfa,0xfb,0xfd,0xff)
class PlanetExplosion:
    def __init__(self,w):
        self.rng=Random(w.rng.word());self.sound_rng=Random(w.rng.word());self.sound_events=[];self.age=0;self.rings=16;self.delay=48;self.flash=0;self.parts=[]
        heights=w.terrain.columns(w.bgl);remaining=0
        for x,(y,_) in enumerate(heights):
            if not remaining:
                remaining=self.rng.randrange(2,10);vx=self.rng.randrange(-128,128)*2;vy=self.rng.randrange(-256,0)
            remaining-=1;self.parts.append([x*256,y*256,vx,vy,7])
    def step(self):
        self.sound_events.clear();self.age+=1;self.delay-=1
        if self.rings==16 and (self.age-1)%3==0:self.sound_events.append("planet_timing")
        if self.age in (16,32,47):
            for p in self.parts:p[2]*=2;p[3]*=2
        if self.rings==16 and self.age%3==0:self.flash=self.rng.choice(COL)
        if self.delay<=0:
            self.delay=4 if 16-self.rings>10 else self.rng.randrange(2,10)
            if self.rings:
                self.rings-=1;self.sound_events.append(self.sound_rng.choice(("planet_cannon","planet_lightning","planet_hit","planet_laser","planet_timing","planet_lightning")));self.flash=self.rng.choice(COL);c=(16-self.rings)%8+1
                x=self.rng.randrange(156)*256;y=self.rng.randrange(11,246)*256;mask=self.rng.choice(DIST)
                for dy in range(0,0x800,0x60):
                    for sy,sx in ((1,1),(1,-1),(-1,1),(-1,-1)):
                        if len(self.parts)>=398:break
                        jitter=self.rng.randrange(-mask,mask+1)*256
                        self.parts.append([x,y,sx*((0x800-dy+jitter)//2),sy*dy,c])
        self.flash=max(0,self.flash-1)
        for p in self.parts:p[0]+=p[2];p[1]+=p[3]
        self.parts=[p for p in self.parts if 0<=p[0]<156*256 and 10*256<=p[1]<246*256]
        return bool(self.rings or len(self.parts)>=10) and self.age<2048
    def draw(self,f,palette):
        palette[0]=self.flash;palette[7]=255
        for x,y,_,__,c in self.parts:
            f.pair(2*(x>>8),y>>8,c*17);f.pair(2*(x>>8),(y>>8)+1,c*17)
