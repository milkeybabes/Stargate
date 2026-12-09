"""First-wave combat additions, based on YF14 FBPROC and DN11 DYNPRC.
Native scheduler approximation; not cycle-parity validated.
"""
from flight import signed
from difficulty import value
from inhabitants import Actor, Shot, altitude, visible, MASK

def fb_velocity(w,e):
    n=signed(w.rng.lo,8)>>4
    e.vx=n+(10 if n>=0 else -10)
    n=signed(w.rng.lo,8);e.vy=n+(-80 if n<0 else 80)

def populate(w,counts=None):
    for kind,count in [('firebomber',3),('dynamo',2)]:
        if counts is not None:count=counts.get(kind,0)
        for _ in range(count):
            a=w.rng.rand();b=w.rng.lo
            if kind=='firebomber':
                x=(a*0x50+0x8000)&MASK;y=((x+((44+128)<<8))&MASK)
            else:
                x=((a//2+0x40)<<8)|b;y=(x+((44+0xd0)<<8))&MASK
            e=Actor(kind,x,y,state='fly',wake=w.tick+1,shot=(255-value(w,"dyn_freq",255-(0xd7 if w.wave==1 else 0xc7 if w.wave==2 else 0x07 if w.wave==5 else 0xaf))) if kind=='dynamo' else 0)
            e.coast=1
            if kind=='firebomber':fb_velocity(w,e);e.coast=(w.rng.seed&15)+8
            w.enemies.append(e)

    if counts:
        n=counts.get('yllabian',0)
        while n:
            size=min(n,2+(w.rng.rand()&1));n-=size
            x=(w.plabx+0x8000+(signed(w.rng.word())>>2))&MASK
            vx=w.rng.rmax((value(w,"yl_xv",0x58 if w.wave>=4 else 0x48 if w.wave==3 else 0x38))-((value(w,"yl_xv",0x58 if w.wave>=4 else 0x48 if w.wave==3 else 0x38))>>2));vx=-vx if vx&1 else vx
            offset=w.rng.lo>>1
            for _ in range(size):
                w.rng.rand();xx=(x+(w.rng.word()&0x3ff))&MASK
                e=Actor('yllabian',xx,((altitude(xx)-offset)&255)<<8,vx=vx,state='formation',wake=w.tick+1,shot=value(w,"yl_shot",4 if w.wave==5 else 5 if w.wave>=4 else 6 if w.wave==3 else 12))
                offset+=4;e.alt_offset=offset;w.enemies.append(e)

    if counts:
        n=counts.get('tie',0)
        while n:
            size=min(4,n);n-=size
            w.tie_direction=-getattr(w,'tie_direction',-1)
            squad=[None]*4
            for i in range(size,0,-1):
                e=Actor('tie',(w.plabx+0x8000+i*384)&MASK,0x5000,vx=value(w,"tie_xv",0x30)*w.tie_direction,state='fly',wake=w.tick+1)
                e.squad=squad;squad[i-1]=e;w.enemies.append(e)
            squad[0].cruise=0x50
    if counts:
        n=counts.get('probe',0)
        if n:
            target=w.rng.word();duration=((w.rng.seed&1)<<8)+w.rng.hi+128
            w.probe_deadline=w.tick+duration
            for i in range(n,0,-1):
                w.rng.rand();vx=(w.rng.seed&63)*(-1 if i&1 else 1)
                x=(target+16*signed(w.rng.hi,8)-vx*duration)&MASK
                vy=signed((w.rng.lo&127)-64,8);vy=vy|32 if vy>=0 else vy&~32
                w.enemies.append(Actor('probe',x,(44+(w.rng.lo>>1))<<8,vx=vx,vy=vy,state='fly',wake=w.tick+1))
        n=counts.get('swarmer',0)
        while n:
            w.rng.rand();y=44+(w.rng.seed>>1);w.rng.rand();x=(w.bgl+0x8000+((w.rng.seed&63)<<8)+w.rng.lo)&MASK
            k=min(n,6);spawn_swarmers(w,Actor('swarmer',x,y<<8),k);n-=k

def spawn_swarmers(w,parent,n):
    for _ in range(min(n,20-sum(e.kind=='swarmer' for e in w.enemies))):
        w.rng.rand();e=Actor('swarmer',parent.x,parent.y,vx=value(w,"sw_xv",0x24 if w.wave==5 else 32)*(1 if w.plabx>=parent.x else -1),state='fly',wake=w.tick+(w.rng.hi&31),shot=w.rng.rmax(value(w,"sw_shot",23 if w.wave==5 else 24 if w.wave>=4 else 25)));e.accel=w.rng.lo&value(w,"sw_accel",63);w.enemies.append(e)

def fireball(w,e,dy):
    # YF14 FIREFB: wave 2 permits random values through $80 only.
    if w.wave==1 or not visible(e.x,w.bgl):return
    if getattr(e,'fire_delay',0):return
    if w.wave<4 and w.rng.rand()>(0xdf if w.wave==3 else 0x80):
        e.fire_delay=255-value(w,"fb_freq",255-(0x2b if w.wave>=4 else 0x2c if w.wave==3 else 0x37));return
    right=signed(w.plabx-e.x)>0
    top=dy<0
    e.vx=(32 if right else -32) if top else (-32 if right else 32)
    e.vy=((~0x40)-16 if top else 0x40+10)*(1 if w.inviso_active else 2)
    a=Actor('fireball',(e.x+64)&MASK,e.y+(0 if top else 1024),vx=(128 if top else 96)*(1 if right else -1),state='fly',wake=w.tick+3)
    a.accel=(w.rng.seed&7)+18 if top else signed(w.rng.seed|0xf8,8)+18
    a.coast=32;w.enemies.append(a);w.events.append("enemy_fire:fireball");e.fire_delay=255-value(w,"fb_freq",255-(0x2b if w.wave>=4 else 0x2c if w.wave==3 else 0x37))

def update(w,e):
    near=((e.x-w.bgl+75*32)&MASK)<=450*32
    if e.kind=='tie':
        # RB37 TIE selects one of four squad slots per process tick.
        e.wake=w.tick+1
        if e.squad[(w.rng.seed&6)//2] is not e:return
        dv=(w.rng.seed&63)-32
        e.frame=max(0,min(3,e.frame+(1 if dv<0 else -1)))
        e.vy=signed(e.vy+dv);e.vy=signed(e.vy-(e.vy>>5))
        if not visible(e.x,w.bgl):
            if w.rng.seed<=0x40:e.squad[0].cruise=max(0x40,min(0x68,e.squad[0].cruise+(w.rng.seed&3)-2))
            d=e.squad[0].cruise-e.py
            if abs(d)>16:e.vy+=16 if d>0 else -16
            return
        d=e.py-w.screen_y
        if d>=32 or -16<=d<0:e.vy-=16
        elif d<=-32 or 0<=d<=16:e.vy+=16
        if not (w.rng.lo&7) and len(w.shots)<10:
            # BOMBST: GETSHL zeroes velocity; lifetime = (SEED & $1f)+1.
            w.shots.append(Shot(e.x,e.y,0,0,(w.rng.seed&31)+1,'tie_bomb'))
    elif e.kind=='probe':
        e.wake=w.tick+1
    elif e.kind=='swarmer':
        e.vy=max(-512,min(512,e.vy+(e.accel if w.screen_y>e.py else -e.accel)))
        e.vy+=((~e.vy)*4)>>8;e.vy+=(w.rng.seed&31)-16
        if abs(signed(w.plabx-e.x))>150*32:e.vx=value(w,"sw_xv",32)*(1 if w.plabx>=e.x else -1)
        e.shot-=1
        if e.shot<=0:
            if (signed(w.plabx-e.x)^e.vx)>=0 and len(w.shots)<20 and visible(e.x,w.bgl):w.shots.append(Shot(e.x,e.y,e.vx*8,(w.screen_y-e.py)*8));w.events.append("enemy_fire:swarmer")
            e.shot=w.rng.rmax(value(w,"sw_shot",23 if w.wave==5 else 24 if w.wave>=4 else 25))
        e.wake=w.tick+3
    elif e.kind=='firebomber':
        e.coast-=1
        dy=e.py-w.screen_y
        e.fire_delay=max(0,getattr(e,"fire_delay",0)-1)
        if near and -12<=dy<=9:fireball(w,e,dy)
        if near and -15<=dy<12:
            e.vy=((value(w,"fb_dodge",0x30 if w.wave==1 else 0x40 if w.wave==2 else 0x50 if w.wave==3 else 0xa0)) if dy>=0 else ~(value(w,"fb_dodge",0x30 if w.wave==1 else 0x40 if w.wave==2 else 0x50 if w.wave==3 else 0xa0)))*(1 if w.inviso_active else 2)
            e.coast=(w.rng.seed&127)+30
        elif e.coast<0:
            fb_velocity(w,e);e.coast=(w.rng.seed&127)+30 if near else (w.rng.seed&15)+8
        if visible(e.x,w.bgl):e.frame=(e.frame+(1 if e.vx>=0 else -1))%4
        e.wake=w.tick+(1 if near else 10)
        # FIREFB returns immediately on wave 1.
    elif e.kind=='fireball':
        e.coast-=1
        if not near or e.coast<=0:w.enemies.remove(e);return
        e.frame=(e.frame+(w.rng.seed&7))%8;e.vy+=e.accel;e.wake=w.tick+3
    elif e.kind=='yllabian':
        if e.state=='formation':
            if not visible(e.x,w.bgl):
                d=altitude(e.x)-e.py-e.alt_offset;e.vy=256 if d>=10 else -256 if d<=-10 else 0;e.wake=w.tick+10;return
            e.state='dive';e.coast=0;e.wake=w.tick+w.rng.rmax(15);return
        if e.coast<=0:
            e.dive_offset=(w.rng.seed&31)-15;e.coast=(w.rng.lo&15)+2;e.shot=value(w,"yl_shot",4 if w.wave==5 else 5 if w.wave>=4 else 6 if w.wave==3 else 12);e.accel=w.rng.rmax(value(w,"yl_accel",31));e.vx=w.rng.rmax(value(w,"yl_xv",0x58 if w.wave>=4 else 0x48 if w.wave==3 else 0x38))*(1 if signed(w.plabx-e.x)>=0 else -1)
        e.vy+=e.accel if w.screen_y+e.dive_offset>e.py else -e.accel;e.vy+=(~e.vy)>>3;e.coast-=1;e.shot-=1
        if e.shot==0:
            e.shot=w.rng.rmax(value(w,"yl_shot",4 if w.wave==5 else 5 if w.wave>=4 else 6 if w.wave==3 else 12))
            dx=signed(w.plabx-e.x);dy=w.screen_y-e.py
            if (dx^e.vx)>=0 and (dy^e.vy)>=0 and len(w.shots)<16 and visible(e.x,w.bgl):
                vx=signed((dx>>6)+(w.rng.seed&31)-16,8)+e.vx
                vy=(signed(dy+(w.rng.lo&31)-16,8)*4+w.playv)//2
                w.shots.append(Shot(e.x,e.y,vx,vy,kind='yllabian'));w.events.append('enemy_fire:yllabian')
        e.wake=w.tick+4
    elif e.kind=='dynamo':
        near=((e.x-w.bgl+50*32)&MASK)<400*32
        if near:
            e.frame=(e.frame+(-1 if e.vx>=0 else 1))%4
            e.shot=max(0,e.shot-1) if visible(e.x,w.bgl) else 19
        else:e.shot=19
        e.coast-=1
        if e.coast<=0:
            e.coast=(w.rng.hi&31)+16
            positive=e.vy<-128 or (-128<e.vy<128 and e.py<(256-44)//2)
            e.vy+= (w.rng.seed&63) if positive else signed(w.rng.seed|192,8)
            if abs(e.vx)>40:e.vx//=2
            e.vx+=signed(w.rng.lo,8)>>4
        if not e.shot and visible(e.x,w.bgl) and abs(signed(w.plabx-e.x))>1600:
            e.shot=min(255,(255-value(w,"dyn_freq",255-(0xd7 if w.wave==1 else 0xc7 if w.wave==2 else 0x07 if w.wave==5 else 0xaf)))+w.rng.rmax(0x18))
            if sum(a.kind=='missile' for a in w.enemies)<6:
                right=signed(e.x-w.plabx)<0
                m=Actor('missile',(e.x+(224 if right else -96))&MASK,e.y+512,state='fly',wake=w.tick+1);m.coast=1;w.enemies.append(m);w.events.append("enemy_fire:dynamo")
                if (e.vx>=0)==right:e.vx=~e.vx
        e.wake=w.tick+(2 if near else 16)
    elif e.kind=='missile':
        if not visible(e.x,w.bgl):e.wake=w.tick+12;return
        e.frame^=1;e.coast-=1
        if e.coast<=0:
            e.coast=4;dx=signed(w.plabx+160-e.x);dy=w.screen_y-e.py
            speed=value(w,"missile_speed",1 if w.wave==1 else 0x20 if w.wave==2 else 0x24 if w.wave==3 else 0x2c if w.wave==5 else 0x28)
            e.vx=0 if abs(dx)<=288 else (speed if dx>=0 else ~speed)
            e.vy=0 if abs(dx)>288 and abs(dy)<=10 else (2*speed if dy>=0 else 2*(~speed))
        e.wake=w.tick+3
