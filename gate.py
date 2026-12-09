"""SGSTRT/SGTRAN and ONSG: fixed world gate, normal transport first pass."""
from flight import signed

def init(w):
    w.gate_x=0x5500*((w.rng.seed&3) or 1)&65535
    w.gate_y=(w.rng.rand()&31)+0x5c
    w.gate_timer=0;w.gate_lock=0

def tick(w):
    if w.gate_lock:w.gate_lock-=1
    if w.gate_timer:
        w.gate_timer-=1
        if w.gate_timer==14:
            w.shots.clear(); w.lasers.clear()
            candidates=[h for h in w.humans if h.state=='abducted']
            if candidates:
                h=min(candidates,key=lambda h:h.py);w.play16=max(49,min(104,h.py-20-(w.rng.seed&7)))<<8
                w.plax16=0x2011 if w.direction>0 else 0x7015
                w.bgl=(h.x-(w.plax16>>2))&65535;w.plaxv=w.playv=0
            else:w.bgl=(w.bgl+0x8000)&65535
            w.plabx=(w.bgl+((w.plax16>>2)&0xffe0))&65535
        if not w.gate_timer:w.gate_lock=40
        return True
    if not w.gate_lock and abs(signed(w.plabx-w.gate_x))<16*32 and abs(w.screen_y-w.gate_y)<12:
        n=sum(h.state=='carry' for h in w.humans)
        needed,last=getattr(w,"adjustments",[0]*18+[4,10])[18:20]
        if n>=needed and w.wave<=last and ((w.direction>0 and w.plaxv>=0) or (w.direction<0 and w.plaxv<0)):
            from warp_effect import frames
            w.warp_seed=getattr(w,"warp_seed",0)
            w.warp_duration=len(frames(w.warp_seed));w.warp_timer=w.warp_duration
            w.warp_target=w.wave+3
            w.bonus_humans=sum(h.state!='dead' for h in w.humans)
            w.warp_restore=any(i%5==1 for i in range(w.wave+1,w.warp_target+1))
            w.enemies.clear();w.shots.clear();w.lasers.clear();w.popups.clear();w.events.append('warp');return True
        if 0<n<needed and w.wave<=last:w.messages.send('warp',needed-n)
        w.gate_timer=29;return True
    return False

# RB37 GOFFTB: left-to-left offsets, in physical pixels.
GOFFTB=((8,5),(8,5),(7,5),(6,4),(5,3),(4,3),(3,2),(2,1),
        (1,1),(0,1),(0,1),(0,1),(0,1),(0,1),(0,1),(0,1))
# SD51 CTERR/GATCTB: low byte of the selected word is replicated.
GATCTB=(0xb,0xb,0xb,8,8,8,2,2)

def draw(f,w):
    if not hasattr(w,'gate_x'):return
    x=signed(w.gate_x-w.bgl)//32;y=w.gate_y
    if not -16<=x<312:return
    off1,off2=GOFFTB[max(0,min(15,x//32))]
    c=GATCTB[(w.bgl>>13)&7];cs=[c,c,c];cs[(1+w.tick//4)%3]=10
    # ONSG outer sides are 12 raster rows and 14 pixels apart;
    # inner sides are six rows and six pixels apart. ONSG30 writes
    # two successive raster bytes with the selected nibble masked.
    for a,b,ww,hh,col in ((x,y-4,15,12,cs[0]),(x+off1,y-1,7,6,cs[1]),(x+off1+off2,y+1,1,2,cs[2])):
        f.hline(a,a+ww,b,col);f.hline(a,a+ww,b+hh-1,col)
        f.vline(a,b,b+hh,col);f.vline(a+ww-1,b,b+hh,col)

def scanner(f,w,left):
    """RB37 SCNR2A: four packed-word writes, clipped at right limit."""
    if not hasattr(w,'gate_x'):return
    col=44+(((w.gate_x-left)&65535)>>10)
    col=min(col,106)
    y=3+(w.gate_y>>3)
    for dx,dy,word in ((0,0,0xfff0),(0,1,0xf0ff),(1,1,0xf0f0),(1,0,0xf0f0)):
        f.pair(2*(col+dx),y+dy,word>>8)
        f.pair(2*(col+dx),y+dy+1,word&255)
