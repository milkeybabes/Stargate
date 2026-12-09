"""TREK5.SRC ROCK0 / ROKSUB / UPDATE: native packed framebuffer warp.
16-bit fixed-point coordinates, acceleration and swap-delete traversal.
Private RNG starting state and scheduler phase are not MAME-synchronised.
"""
from render import BW,BH
from functools import lru_cache

PCTAB=(0xff,0x3f,0xf8,0x07,0xff,0x38,0xc7,0xc0)
RADIUS=0x140
DELTA=0x14
RINDEL=9
NRINGS=7
CENTER=0x5080

def s16(n):
    n &= 65535
    return n-65536 if n&32768 else n

class WarpEffect:
    def __init__(self, seed):
        self.seed=(seed+0x3456)&65535
        self.parts=[]
        self.ram=bytearray(65536)
        self.rings=NRINGS
        self.color=1
        self.interval=7
        self.color_timer=1
        self.ring_timer=RINDEL
        self.frames=[]
        self.spawn()

    def rand(self):
        # RANDM: RORA/RORB, then ASLA/EORA/ASLA/RORB/RORA.
        h,l=self.seed>>8,self.seed&255
        b=(l>>1)|((h&1)<<7)
        a=((h<<1)&255)^h
        a=(a<<1)&255
        a=(a>>1)|((l&1)<<7)
        self.seed=(b<<8)|a
        return a

    def displacement(self, y):
        b=self.rand()
        b=(b|0xc0) if b&128 else (b&0x3f)
        if b&128:b-=256
        return (b-y+RADIUS)//2

    def spawn(self):
        # ROKSUB emits four independent quadrants per Y step.
        for y in range(0,RADIUS,DELTA):
            for sy,sx in ((1,1),(1,-1),(-1,1),(-1,-1)):
                self.parts.append([sx*self.displacement(y),sy*y,0,0,0x5000,0x8000,CENTER,self.color*17])

    def snapshot(self, bg):
        # Keep packed RAM state: overlapping particles erase each other's old
        # addresses in traversal order, exactly as STY [OLD,X] does.
        self.frames.append((bytes(self.ram[:0x9c00]),bg))

    def generate(self):
        self.snapshot(0)
        while self.parts:
            self.color_timer-=1
            bg=0
            if self.color_timer==0:
                self.color_timer=self.interval
                bg=PCTAB[self.interval-2]
            self.ring_timer-=1
            if self.ring_timer==0:
                self.interval=max(5,self.interval-1)
                self.ring_timer=RINDEL
                if self.rings:
                    self.rings-=1;self.color+=1;self.spawn()
            else:
                # NAP 2: two display ticks before the particle update.
                self.snapshot(bg);self.snapshot(bg)
            i=0
            while i<len(self.parts):
                a=self.parts[i]
                old=a[6]
                self.ram[old:old+2]=b'\0\0'
                a[3]=s16(a[3]+a[1]);a[5]=(a[5]+a[3])&65535
                y=a[5]>>8
                if 10<=y<246:
                    a[2]=s16(a[2]+a[0]);a[4]=(a[4]+a[2])&65535
                    x=a[4]>>8
                    if x<156:
                        a[6]=(x<<8)|y
                        self.ram[a[6]:a[6]+2]=bytes((a[7],a[7]));i+=1;continue
                self.parts[i]=self.parts[-1];self.parts.pop()
            if len(self.frames)>1000:raise RuntimeError('warp failed to terminate')
        self.snapshot(0)
        return tuple(self.frames)

@lru_cache(maxsize=3)
def frames(seed):
    return WarpEffect(seed).generate()

def draw_warp(f,p,age,seed=0):
    ram,bg=frames(seed)[min(age,len(frames(seed))-1)]
    p[1:9]=PCTAB;p[0]=bg
    # SCRCLR precedes WARPV: no HUD, terrain or starfield survives.
    f.data[:]=bytes(BW*BH)
    for col in range(156):
        for y in range(256):
            v=ram[col*256+y]
            if v:f.pair(col*2,y,v)
