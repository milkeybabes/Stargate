"""BPS15 UFO/BM/MCH native processes; SD51 GEXEC dispatch."""
from flight import signed
from difficulty import value
from inhabitants import Actor, MASK, visible
TIM=(240,212,196,164,148,144,140,138,137,136,135,134)
SK=(250,240,220,200,200,192,184,176,168,162,154,146)
SHOT=(15,15,13,12,10,9,8,7,6,5,4,3)
BMSK=(240,240,224,208,192,176,168,160,152,144,136,128)
BMST=(96,96,80,64,48,44,40,36,32,28,28,28)
MCHSLP=(16,16,16,15,14,13,12,11,10,9,8,8)
TRANSIENT=('missile','fireball','baiter','baiter_master','munchie')
def idx(w):return 0 if w.bozo else min(w.wave,11)
def dispatch(w):
    i=idx(w);n=w.reserve+sum(e.kind not in TRANSIENT for e in w.enemies)
    if not n:return
    timer=getattr(w,'spoiler_timer',value(w,"ufo_time",TIM[i]));limit=value(w,"ufo_time",TIM[i])//(4 if n<=3 else 2)+1
    if n<=8:timer=min(timer,limit)
    w.spoiler_timer=timer-1
    if w.spoiler_timer>0:return
    w.spoiler_timer=w.rng.rmax(value(w,"ufo_time",TIM[i])//4) if n<4 else value(w,"ufo_time",TIM[i])
    if sum(e.kind=='baiter' for e in w.enemies)<12:spawn(w,'baiter' if w.rng.seed>192 else 'baiter_master')
def spawn(w,kind):
    i=idx(w);x=(w.bgl+((w.rng.seed&31)<<8)+w.rng.hi)&MASK;y=(44+(w.rng.hi>>1))<<8
    e=Actor(kind,x,y,state='fly',wake=w.tick+6,shot=8 if kind=='baiter' else w.rng.rmax(value(w,"bm_shot",BMST[i])),appear=47)
    e.variant='BMSP' if w.rng.seed&3==0 else 'BMRP';e.divider=3;e.next_image=w.tick+1
    seek(w,e,True);w.enemies.append(e);return e
def seek(w,e,force=False):
    master=e.kind=='baiter_master';i=idx(w)
    if not force and w.rng.seed<=(value(w,"bm_seek",BMSK[i]) if master else value(w,"ufo_seek",SK[i])):return
    dx=signed(e.x-w.plabx);dy=e.py-w.screen_y-(4 if master else 0)
    if abs(dx)>640:e.vx=(32 if master else 64)*(1 if dx<0 else -1)+signed(w.plaxv>>8)
    if abs(dy)>10:e.vy=((256 if dy<0 else -256)+w.playv)//2
def launch(w,e):
    if not visible(e.x,w.bgl) or sum(a.kind=='munchie' for a in w.enemies)>=12:return
    i=idx(w);k=max(0,(w.rng.seed&3)-1);v=w.rng.rmax(64)
    a=Actor('munchie',e.x,e.y,vx=(v if signed(e.x-w.plabx)<0 else -v)+signed(w.plaxv>>8),state='fly',wake=w.tick+6)
    a.variant=('MCHGP','MCHRP','MCHYP')[k];a.coast=w.rng.rmax(value(w,"mch_sleep",MCHSLP[i])//2);w.rng.rand();a.vy=signed(w.rng.hi,8);w.enemies.append(a);w.events.append("enemy_fire:baiter_master");return a
def animate(e):
    f=e.frame+1;e.frame=(f if f<=2 else 0) if e.vx>=0 else (f if 3<=f<=5 else 3)
def update(w,e):
    i=idx(w)
    if e.kind=='baiter':
        e.frame=(e.frame+1)%7 if visible(e.x,w.bgl) else e.frame
        e.wake=w.tick+1
        if e.appear or w.tick<e.next_image:return
        e.next_image=w.tick+6;e.divider-=1
        if e.divider==0:e.divider=3;seek(w,e)
        e.shot-=1
        if e.shot<=0:e.shot=1;w.baiter_shot=value(w,"ufo_shot",SHOT[i]);w.fire_enemy(e)
    elif e.kind=='baiter_master':
        e.wake=w.tick+6
        if e.appear:return
        e.shot-=4 if -20<=w.screen_y-e.py<-10 else 1
        if e.shot<=0:launch(w,e);e.shot=w.rng.rmax(value(w,"bm_shot",BMST[i])//(2 if e.variant=='BMSP' else 1))
        seek(w,e);animate(e)
    else:
        e.wake=w.tick+6;e.coast-=1
        if e.coast<=0:
            dx=signed(w.plabx+(w.rng.word()&511)-e.x);dy=signed(w.play16+((w.rng.seed&7)<<8)+w.rng.hi-e.y)
            dx>>=1;dy>>=1
            while abs(dx)>64 or abs(dy)>256:dx>>=1;dy>>=1
            e.vx=dx+signed(w.plaxv>>8);e.vy=dy;e.coast=w.rng.rmax(value(w,"mch_sleep",MCHSLP[i]))
        animate(e)
