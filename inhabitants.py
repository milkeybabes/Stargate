from dataclasses import dataclass
from flight import Flight, signed, ALTITUDE
from effects import EnemyExplosion
from stargate_graphics import picture

MASK=65535

def altitude(x):return ALTITUDE[(x&MASK)>>6]
def relative(x,bgl):return signed(x-bgl)/32
def visible(x,bgl):return 0<=((x-bgl)&MASK)<9600
def in_active(x,bgl):return ((x-bgl+3200)&MASK)<16000

from rng import RandomSource

@dataclass(eq=False)
class Actor:
    kind:str
    x:int
    y:int
    vx:int=0
    vy:int=0
    state:str='walk'
    frame:int=0
    direction:int=-1
    target:object=None
    wake:int=0
    shot:int=1
    appear:int=0
    active:bool=True
    @property
    def py(self):return self.y>>8

@dataclass
class Shot:
    x:int;y:int;vx:int;vy:int;life:int=130;kind:str="normal"


@dataclass
class RescueAward:
    x:int;y:int;vx:int;vy:int;value:int;life:int=100

    def step(self):
        self.x=(self.x+self.vx)&MASK;self.y=(self.y+self.vy)&MASK;self.life-=1
        return self.life>0

def sprite(a,odd=0):
    name = ('ASTP'+str((1 if a.direction<0 else 3)+a.frame%2)) if a.kind=='human' else ('LNDP'+str(1+a.frame%4)) if a.kind=='lander' else {'firebomber':'FBMR'+str(a.frame%4),'dynamo':'DYN'+str(a.frame%4),'missile':'MIS'+str(a.frame%2),'tie':'TIEP'+str(1+a.frame%4),'probe':'PRBP1','swarmer':'SWPIC1','fireball':'FBALL'+str(a.frame%8),'yllabian':('YLPR' if a.vx<0 else 'YLPL')+str(max(0,min(4,(a.vy*2>>8)+2)))}.get(a.kind,'SCZP1')
    if a.kind=='baiter':name="UFNP"+str(1+a.frame%7)
    elif a.kind in ('baiter_master','munchie'):name=a.variant+str((0,1,2,0,3,4)[a.frame%6])
    return picture(name,odd)
def pixels(a,odd=0):
    w,h,d=sprite(a,odd)
    return {(2*c+n,r) for c in range(w) for r in range(h) for n in (0,1) if d[c*h+r] & (0xf0 if n==0 else 15)}

def planet_unstable(world):
    """GEX60 warning plus MAME-observed single survivor on ground."""
    if not getattr(world, 'planet', False):
        return False
    alive = [h for h in getattr(world, 'humans', ()) if h.state != 'dead']
    if not alive or any(h.state == 'carry' for h in alive):
        return False
    return len(alive) == 1 or not any(h.state == 'walk' for h in alive)

class World(Flight):
    """Isolated first-wave Lander/humanoid development lab; SD51 and LMA12."""
    def __init__(self):
        super().__init__();self.rng=RandomSource();self.humans=[];self.enemies=[];self.shots=[];self.enemy_explosions=[];self.events=[];self.score=0;self.lives=3;self.bombs=3;self.next_bonus=10000;self.bonus_interval=10000;self.popups=[];self.target_cursor=0;self.walk_cursor=0;self.wave=1;self.wave_timer=0;self.wave_clear=False;self.reserve=11;self.spawn_timer=1;self.wave_time=30;self.wave_size=4;self.lander_xmax=0x16;self.lander_yv=0x50;self.lander_shot=0xff;self.mutant_xv=8;self.mutant_yv=0x40;self.mutant_ry=1;self.mutant_shot=0xff;self.planet=True;self.bozo=True;self.planet_pending=False;self.planet_effect=None
        from messages import Messages
        self.messages=Messages()
        for q in range(4):
            for _ in range(2):self.add_human(q*0x4000)
        for _ in range(2):self.add_human(self.rng.hi<<8)
    def kill_human(self,h,hit=None):
        if h.state=='dead':return
        w,hh,d=picture('ASXP1');e=EnemyExplosion.start((h.x-64)&MASK,h.py,w,hh,d,self.bgl,hit)
        if e:self.enemy_explosions.append(e)
        h.state='dead';self.events.append('human_lost')
        n=sum(a.state!='dead' for a in self.humans)
        if 0<n<=3:self.messages.send('few',n)
        if n==0 and self.planet:self.planet_pending=True
    def kill_enemy(self,e,hit=None,smart=False):
        if e not in self.enemies:return
        if e.state in ('lift','absorb') and e.target and e.target.state=='abducted':
            h=e.target;h.state='fall';h.vx=h.vy=0;h.wake=self.tick;self.events.append('fall')
        w,h,d=picture('PHPOD' if e.kind=='probe' else 'SWXP1') if e.kind in ('probe','swarmer') else sprite(e);eff=EnemyExplosion.start(e.x,e.py,w,h,d,self.bgl,hit)
        if eff:self.enemy_explosions.append(eff)
        self.enemies.remove(e);self.points({'firebomber':125,'dynamo':120,'missile':110,'yllabian':120,'fireball':100,'tie':125,'probe':210,'swarmer':115,'baiter':120,'baiter_master':120,'munchie':50}.get(e.kind,150));self.events.append('enemy_hit');self.events.append('enemy_hit:'+e.kind)
        if e.kind=='lander':self.check_lander_message()
        if e.kind=='probe':
            from combat import spawn_swarmers
            n=self.rng.rmax(6)
            if smart:self.points(600 if self.rng.rand()&1==0 else 450)
            else:spawn_swarmers(self,e,n)
    def check_lander_message(self):
        if self.planet and not self.reserve and not any(e.kind=='lander' for e in self.enemies) and any(h.state!='dead' for h in self.humans):self.messages.send('landers')

    def hit_test(self):
        for a in self.enemies[:]+self.humans:
            if a.state in ('dead','carry') or a.appear:continue
            x=int(relative(a.x,self.bgl));y=a.py
            if not 0<=x<300:continue
            sx=x&~1
            for l in self.lasers[:]:
                hit=next(((sx+px,y+py) for px,py in pixels(a,x&1) if y+py==l.y and l.cells.get((sx+px)&~1,0)&(0xf0 if (sx+px)%2==0 else 15)),None)
                if hit is not None:
                    self.lasers.remove(l)
                    if a.kind=='human':self.kill_human(a,hit)
                    else:self.kill_enemy(a,hit)
                    break
        for sh in self.shots[:]:
            if sh.kind!='tie_bomb':continue
            x=int(relative(sh.x,self.bgl));y=sh.y>>8
            w,h,d=picture('BMBP1',x&1)
            for l in self.lasers[:]:
                if 0<=l.y-y<h and any(d[c*h+l.y-y] & l.cells.get((x&~1)+2*c,0) for c in range(w)):
                    self.shots.remove(sh);self.lasers.remove(l);self.points(25);break
        for h in self.humans:
            if h.state=='fall' and abs(relative(h.x,self.plabx))<14 and abs(h.py-self.screen_y)<9:self.catch(h)
    def collision_hit(self, e):
        # RA37 COLIDE/IC50: each packed byte must be nonzero, not each nibble.
        x=int(relative(e.x,self.bgl)); sx=x&~1; y=e.py
        ew,eh,ed=sprite(e,x&1)
        px=(self.plax16>>8)*2; py=self.screen_y
        pw,ph,pd=picture('PLAPIC' if self.direction>0 else 'PLBPIC',int(bool(self.plax16&128)))
        for xx in range(max(px,sx),min(px+2*pw,sx+2*ew),2):
            for yy in range(min(py+ph,y+eh)-1,max(py,y)-1,-1):
                if pd[((xx-px)//2)*ph+yy-py] and ed[((xx-sx)//2)*eh+yy-y]:
                    return xx,yy
        return None

    def check_wave_clear(self):
        if not self.planet_pending and self.planet_effect is None and not any(e.kind not in ('missile','fireball','baiter','baiter_master','munchie') for e in self.enemies) and not self.reserve and not self.wave_clear and not any(h.state in ('fall','carry') for h in self.humans):
            self.finish_wave(sum(h.state!='dead' for h in self.humans))

    def finish_wave(self, humans):
        self.warp_target=0;self.wave_clear=True;self.bonus_start_score=self.score
        self.points(2500 if self.wave%10==5 else 100*min(self.wave,5)*humans)
        self.bonus_humans=humans;self.wave_timer=192 if self.wave%10==5 else 128+4*humans
        self.events.append('wave_clear:'+str(self.wave))

    def start_wave_two(self):
        self.start_wave(2)

    def start_wave(self,wave):
        from combat import populate
        from gate import init
        from messages import Messages
        self.difficulty={};self.difficulty_clock=0;self.popups.clear();self.messages=Messages();self.probe_deadline=0;self.probe_message_started=False
        self.spoiler_timer=__import__('spoilers').TIM[min(wave,11)];self.wave=wave;self.wave_clear=False;self.wave_timer=0;self.bozo=False
        self.spawn_timer=1;self.planet_pending=False;self.planet_effect=None
        self.planet=wave%10!=5 and (wave%5==1 or self.bonus_humans>0)
        n=(10 if wave%5==1 else self.bonus_humans) if self.planet else 0;self.humans.clear();self.enemies.clear();self.shots.clear();self.lasers.clear();self.enemy_explosions.clear()
        self.bgl=0;self.direction=1;self.plax16=0x2000;self.play16=0x8000;self.plaxv=self.playv=0;self.plabx=0x800
        for q in range(4):
            if n>7:
                for _ in range(n//4):self.add_human(q*0x4000)
        for _ in range(n-len(self.humans)):self.add_human(None)
        from difficulty import for_world,apply
        p=for_world(self,wave);apply(self,p);self.reserve=p['lander'];self.spoiler_timer=p['ufo_time']
        populate(self,{k:p[k] for k in ('tie','probe','swarmer','yllabian','firebomber','dynamo')})
        init(self)
        self.challenge_timer=128 if wave%5==0 else 0
        self.events.append('wave_start:'+str(wave))

    def step(self,smart_bomb=False,hyperspace=False,**controls):
        from combat import populate,update
        if not hasattr(self,'combat_ready'):
            self.combat_ready=True;self.bomb_held=False;self.hyper_held=False;self.bomb_flash=0;self.hyper_timer=0;self.death_timer=0;self.game_over=False
            from difficulty import for_world,apply
            p=for_world(self,0 if self.bozo else self.wave);apply(self,p)
            self.difficulty_clock=0;self.spoiler_timer=p['ufo_time']
            populate(self)
            from gate import init
            init(self)
        if self.game_over:return
        if self.planet_effect is not None:
            self.tick+=1
            running=self.planet_effect.step()
            self.events.extend(self.planet_effect.sound_events)
            if not running:
                self.planet_effect=None
                for e in self.enemies:
                    if ((e.x-self.bgl+3200)&MASK)<16000:e.x=(e.x+0x8000)&MASK
                    if e.kind=='lander':self.mutate(e)
                self.messages.cancel('unstable');self.events.append('planet_destroyed')
            return
        if self.planet_pending and not (self.death_timer or self.hyper_timer or self.gate_timer):
            from planet import PlanetExplosion
            self.popups.clear();self.planet_effect=PlanetExplosion(self);self.planet_pending=False;self.planet=False
            self.shots.clear();self.lasers.clear();self.enemy_explosions.clear();self.inviso_explosions.clear();self.inviso_active=False
            self.events.append('planet_explosion');return
        if getattr(self,'pro_timer',0):
            self.tick+=1;self.rng.rand();self.pro_timer-=1
            self.pro_phase_ticks-=1
            if not self.pro_phase_ticks:
                if self.pro_phase=='flash':
                    self.pro_color=0;self.pro_flashes-=1
                    if not self.pro_flashes:
                        self.finish_wave(sum(h.state!='dead' for h in self.humans));return
                    self.pro_delay=max(self.pro_delay,0x160)-0x60
                    self.pro_phase='black';self.pro_phase_ticks=self.pro_delay>>8
                else:
                    from stargate_render import COLTAB
                    self.pro_phase='flash';self.pro_phase_ticks=2;self.pro_color=COLTAB[self.rng.rand()&31]
            return
        if getattr(self,'warp_timer',0):
            self.tick+=1;self.warp_timer-=1
            if not self.warp_timer:
                self.wave_clear=True;self.bonus_start_score=self.score
                self.events.append("warp_bonus_begin")
                self.warp_bonus_paid=0
                if self.bonus_humans:
                    self.points(2000);self.warp_bonus_paid=1
                self.wave_timer=128+4*self.bonus_humans
            return
        if getattr(self,'challenge_timer',0):
            self.challenge_timer-=1;self.tick+=1;return
        if self.wave_clear and not self.death_timer:
            self.tick+=1
            if self.wave_timer>0:self.wave_timer-=1
            if getattr(self,"warp_target",0) and self.warp_bonus_paid<self.bonus_humans:
                due=min(self.bonus_humans,1+(128+4*self.bonus_humans-self.wave_timer)//4)
                while self.warp_bonus_paid<due:
                    self.points(2000);self.warp_bonus_paid+=1
            if not self.wave_timer:
                target=getattr(self,'warp_target',0) or self.wave+1
                if getattr(self,'warp_restore',False):self.bonus_humans=10
                self.warp_restore=False;self.warp_target=0;self.start_wave(target)
            return
        if not self.death_timer and not self.hyper_timer:
            from gate import tick as gate_tick
            if gate_tick(self):
                self.tick+=1;self.rng.rand();return
        self.bomb_flash=max(0,self.bomb_flash-1)
        if smart_bomb and not self.bomb_held and self.bombs and not self.death_timer and not self.hyper_timer:
            self.bombs-=1;self.bomb_flash=8;self.events.append("smart_bomb")
            for e in self.enemies[:]:
                if ((e.x-self.bgl)&MASK)<0x9c*64:self.kill_enemy(e,smart=True)
        self.bomb_held=smart_bomb
        if hyperspace and not self.hyper_held and not self.hyper_timer and not self.death_timer:
            self.hyper_timer=55;self.lasers.clear();self.events.append("hyperspace")
        self.hyper_held=hyperspace
        if self.hyper_timer:
            self.hyper_timer-=1
            if self.hyper_timer==40:
                self.shots.clear();self.bgl=(self.rng.seed<<8)|self.rng.hi;self.direction=1 if self.rng.hi&1 else -1;self.plax16=0x2000 if self.direction>0 else 0x7000;self.play16=(44+(self.rng.hi>>1))<<8;self.plaxv=self.playv=0
            if not self.hyper_timer and self.rng.lo>192:self.player_death()
            controls={}
        if self.death_timer:
            self.death_timer-=1
            self.tick+=1;self.rng.rand()
            age=136-self.death_timer
            if age==40:self.events.append("sound_stop")
            if age==26:
                # PDEATH/PDTH5: clear the active battlefield after the flash.
                self.enemies.clear();self.humans.clear();self.shots.clear();self.enemy_explosions.clear();self.popups.clear()
            if 27<=age<40:
                x,y,d=self.death_origin
                hit=(x+2*(self.rng.lo&7),y+(self.rng.hi&3)+1)
                e=EnemyExplosion.start(self.plabx,y,8,6,d,self.bgl,hit)
                if e:self.enemy_explosions.append(e)
            self.enemy_explosions=[e for e in self.enemy_explosions if e.step()]
            if not self.death_timer:
                counts,humans=self.death_saved
                if not any(counts.get(k,0) for k in ('lander','mutant','firebomber','dynamo','yllabian','probe','swarmer','tie')) and not self.wave_clear:
                    self.finish_wave(humans)
                if not self.lives:self.game_over=True;return
                self.play16=0x8000;self.plaxv=self.playv=0;self.shots.clear()
                self.restore_battlefield()
            return
        old_lasers=tuple(self.lasers);old_inviso=self.inviso_active
        super().step(**controls);self.rng.rand()
        if any(all(l is not old for old in old_lasers) for l in self.lasers):self.events.append('laser')
        if self.inviso_active and not old_inviso:self.events.append('inviso')
        self.messages.step()
        if getattr(self,'probe_deadline',0) and self.tick<self.probe_deadline and sum(e.kind=='probe' for e in self.enemies)>=3:
            remaining=self.probe_deadline-self.tick
            if self.tick%64==1:
                self.messages.send('probe',remaining//64,conditional=getattr(self,'probe_message_started',False))
                self.probe_message_started=True
        if self.tick%15==1 and self.planet:
            danger=planet_unstable(self)
            if danger and self.messages.key!='unstable':self.messages.send('unstable')
            elif not danger:self.messages.cancel('unstable')
        if self.tick%15==1:
            if getattr(self,'difficulty',None):
                from difficulty import apply,delta
                self.difficulty_clock+=1
                if self.difficulty_clock>=40:
                    self.difficulty_clock=0;apply(self,delta(self.difficulty,2))
            # PLAS is spare ships; native lives includes the active ship.
            if self.bozo and (self.score>=2000 or any(h.state=='carry' for h in self.humans) or (self.lives>2 and self.score>=1000)):
                from difficulty import for_world,apply
                self.bozo=False;apply(self,for_world(self,self.wave))
                for e in self.enemies:
                    if e.kind=='lander':
                        if e.state=='seek':
                            v=self.rng.rmax(self.lander_xmax);e.vx=~v if e.vx<0 else v
                        e.shot=self.rng.rmax(self.lander_shot)
            self.spawn_timer-=1;landers=sum(e.kind==('lander' if self.planet else 'mutant') for e in self.enemies)
            if self.spawn_timer<=0 or not landers:
                self.spawn_timer=self.wave_time
                if landers<8:
                    for _ in range(min(self.wave_size,self.reserve)):
                        self.spawn();self.reserve-=1
            from spoilers import dispatch
            dispatch(self)
        self.popups=[a for a in self.popups if a.step()]
        self.integrate();self.human_walk()
        for e in self.enemies[:]:
            if e.appear:e.appear-=1
            if self.tick>=e.wake:
                if e.kind=='lander':
                    if getattr(e,'rotate_only',False):
                        e.frame=(e.frame+1)%4;e.rotate_only=False;e.wake=self.tick+3
                    else:self.lander(e)
                elif e.kind=='mutant':self.mutant(e)
                elif e.kind in ('baiter','baiter_master','munchie'):
                    from spoilers import update as spoiler_update
                    spoiler_update(self,e)
                else:update(self,e)
        self.fall_logic()
        if getattr(self,"pro_timer",0):return
        for sh in self.shots:sh.x=(sh.x+sh.vx)&MASK;sh.y+=sh.vy;sh.life-=1
        self.shots=[sh for sh in self.shots if sh.life>0 and 44<=sh.y>>8<=240 and -16<=relative(sh.x,self.bgl)<320]
        self.enemy_explosions=[e for e in self.enemy_explosions if e.step()];self.hit_test()
        if not (getattr(self,'test_invulnerable',False) or self.inviso_active or self.hyper_timer or self.death_timer):
            for e in self.enemies[:]:
                hit=None if e.appear else self.collision_hit(e)
                if hit is not None:
                    self.kill_enemy(e,hit)
                    self.player_death()
                    break
            if not self.death_timer:
                hit_shot=next((sh for sh in self.shots if abs(relative(sh.x,self.plabx))<8 and abs((sh.y>>8)-self.screen_y)<5),None)
                if hit_shot is not None:
                    if hit_shot.kind=='tie_bomb':self.shots.remove(hit_shot);self.points(25)
                    self.player_death()
        if not self.death_timer and not self.planet_pending and not getattr(self,'pro_timer',0):self.check_wave_clear()

    def restore_battlefield(self):
        # PLSAV/PLRES/ASTRES: restore counts, not the previous actor positions.
        from combat import populate
        counts,humans=self.death_saved
        from difficulty import for_world,apply
        self.bozo=self.wave==1;self.difficulty_clock=0
        apply(self,for_world(self,0 if self.bozo else self.wave))
        self.reserve=counts.get('lander',0);self.spawn_timer=1;self.spoiler_timer=__import__('difficulty').value(self,'ufo_time',__import__('spoilers').TIM[__import__('spoilers').idx(self)])
        for q in range(4):
            if humans>7:
                for _ in range(humans//4):self.add_human(q*0x4000)
        for _ in range(humans-len(self.humans)):self.add_human(None)
        populate(self,counts)
        for _ in range(counts.get('mutant',0)):
            self.rng.rand();e=Actor('mutant',self.rng.word(),(46+(self.rng.hi>>1))<<8,state='seek',wake=self.tick+1,shot=self.mutant_shot);self.enemies.append(e)
        # Homing missiles are transient; do not respawn them.

    def player_death(self):
        if self.death_timer or getattr(self,'test_invulnerable',False):return
        from collections import Counter
        counts=Counter(e.kind for e in self.enemies);counts['lander']+=self.reserve
        self.death_saved=(counts,sum(h.state!='dead' for h in self.humans))
        self.events.append("death");self.lives=max(0,self.lives-1);self.death_timer=136;self.inviso_active=False
        self.lasers.clear();self.inviso_explosions.clear()
        raw=('0009110111F11119ADDDA91F19109AAFA9110119A911A9F10011911AA91A00019F1A91F1000019F1111A000001F91A19' if self.direction>0 else '0000001A11A9000011A1A1A90000111FF1A900011919A10101A19119A9F111119AFDAA1110119ADFA9F110191FA019A0')
        self.death_origin=((self.plax16>>8)*2,self.screen_y,bytes.fromhex(raw))
        for h in self.humans:
            if h.state=='carry':h.state='fall';h.vy=0;h.wake=self.tick


    def add_human(self,quadrant):
        self.rng.rand();w=self.rng.word();x=w if quadrant is None else quadrant+(w&0x1fff)
        h=Actor('human',x,0xe000,direction=1 if w&1 else -1);h.active=in_active(x,self.bgl);self.humans.append(h);return h

    def points(self,n,x=None,y=None):
        # SCORE keeps four packed BCD bytes, but RCHK compares only low six digits.
        # Replay threshold is three BCD bytes; addition has no carry beyond them.
        self.score=(self.score+n)%100_000_000
        if self.bonus_interval and self.score%1_000_000>=self.next_bonus:
            self.next_bonus=(self.next_bonus+self.bonus_interval)%1_000_000
            # PLAS counts spare ships during play; native lives includes current ship.
            self.lives=(self.lives%256)+1;self.bombs=(self.bombs+1)&255
            amount=getattr(self,"adjustments",[0]*17+[10])[17]
            if self.inviso_energy+amount<=255:self.inviso_energy+=amount
            self.events.append('extra_life')
        if x is not None:self.rescue_popup(n,x,y<<8)

    def rescue_popup(self,n,x,y):
        # LMA12 P5001/P2503: signed SEED >> 3, plus PLAXV upper word.
        vx=signed(self.plaxv>>8)
        if n==250 and not visible(x,self.bgl):
            right=relative(x,self.plabx)>=0
            x=(self.bgl+(312*32 if right else 0))&MASK
            vx+=-64 if right else 64
        else:
            self.rng.rand();r=self.rng.seed
            vx+=(r-256 if r&128 else r)>>3
        self.popups.append(RescueAward(x,(y+(-0x2000 if y&0x8000 else 0x1800))&MASK,vx,self.rng.hi-256,n))

    def target(self):
        for _ in range(len(self.humans)):
            self.target_cursor=(self.target_cursor+1)%len(self.humans)
            h=self.humans[self.target_cursor]
            if h.state!='dead':return h
        return None

    def spawn(self):
        self.rng.rand();x=self.rng.word();shot=self.rng.rmax(self.lander_shot);v=self.rng.rmax(self.lander_xmax);v=~v if v&1 else v
        e=Actor('lander',x,46<<8,vx=v,vy=self.lander_yv,state='seek',target=self.target(),wake=self.tick+6,shot=shot,appear=47 if visible(x,self.bgl) else 0,active=True)
        self.enemies.append(e)
        if e.appear:self.events.append('appear')
        if not e.target:self.mutate(e)
        return e

    def mutate(self,e):
        was_lander=e.kind=='lander'
        e.kind='mutant';e.state='seek';e.target=None;e.appear=0;e.shot=self.mutant_shot
        if was_lander:self.check_lander_message()
        # SCZ00 falls straight through to SCZ0, not a three-tick idle.
        self.mutant(e)

    def catch(self,h):
        if h.state!='fall':return
        n=500*min(4,1+sum(a.state=='carry' for a in self.humans));h.state='carry';h.vx=h.vy=0;self.points(n);self.rescue_popup(n,h.x,h.y);self.events.append('catch')

    def land(self,h,n):
        was_carried=h.state=='carry';h.state='walk';h.vx=h.vy=0
        if n==500 and was_carried and not self.reserve and not any(e.kind not in ('missile','fireball','baiter','baiter_master','munchie') for e in self.enemies) and not any(a.state in ('fall','carry') for a in self.humans):
            self.points(2000)
            # PROCAT: NAP 1, then 24 two-tick flashes with decreasing black gaps.
            self.pro_flashes=24;self.pro_delay=0x800;self.pro_phase='intro';self.pro_phase_ticks=1;self.pro_color=0
            d=0x800;self.pro_timer=1+48
            for _ in range(23):
                d=max(d,0x160)-0x60;self.pro_timer+=d>>8
            x=int(relative(h.x,self.bgl));y=h.py
            # OBJX is a packed-column address; source subtracts 8 columns and 21 rows.
            self.pro_position=((x&~1)-16,y-21) if 0<=x<312 else (144,155)
            self.events.append('pro_catch');return
        self.points(n);self.rescue_popup(n,h.x,h.y);self.events.append('rescue')

    def human_walk(self):
        # ASTRO rotates through sixteen target entries, one every two ticks.
        if self.tick%2:return
        self.walk_cursor=(self.walk_cursor+1)%16
        if self.walk_cursor>=len(self.humans):return
        h=self.humans[self.walk_cursor]
        if h.state!='walk' or not visible(h.x,self.bgl):return
        if self.rng.seed<=8:h.direction=-h.direction;h.frame=0
        else:
            target=min(232,altitude(h.x)+(4 if h.direction<0 else 15))
            h.y+=((target>h.py)-(target<h.py))*256
            h.frame^=1
        h.x=(h.x+32*h.direction)&MASK

    def fire_enemy(self,e):
        e.shot-=1
        if e.shot>0:return
        e.shot=self.rng.rmax(self.lander_shot if e.kind=='lander' else self.baiter_shot if e.kind=='baiter' else self.mutant_shot)
        if not visible(e.x,self.bgl) or len(self.shots)>=20 or e.appear:return
        # SHOOT: packed screen-coordinate signed 8-bit difference, x4; optional player velocity.
        # Shell X is in packed-screen Q8.8; convert to world Q11.5 (divide by four).
        dx=signed((signed(self.plabx-e.x)>>6)+((self.rng.seed&31)-16),8)
        if self.rng.seed>120:dx+=signed(self.plaxv>>8)
        dy=signed(self.screen_y-e.py+((self.rng.lo&31)-16),8)*4
        self.shots.append(Shot(e.x,e.y,dx,dy));self.events.append('enemy_fire');self.events.append('enemy_fire:'+e.kind)

    def lander(self,e):
        h=e.target
        if e.state in ('seek','grab'):
            if h is None or h.state!='walk':
                e.target=self.target();h=e.target;e.state='seek'
                if h is None:self.mutate(e);return
                # LMA12 LANDS0 -> LNDSAA -> GTARG -> LANDSA:
                # A carried/abducted humanoid remains in the TLIST but cannot
                # be kidnapped.  Crucially, LANDS0 does NOT stop processing:
                # it continues its six-tick cruise/animation and LSHOT even
                # when every remaining humanoid is unavailable for pickup.
            if h.state=='walk' and e.state=='seek' and (e.x>>8)&0xfc==(h.x>>8)&0xfc:
                e.state='grab';e.vx=e.vy=0;e.frame=0;self.events.append('grab')
            if e.state=='seek':
                gap=altitude(e.x)-50-e.py
                e.vy=self.lander_yv if gap>0 else (~self.lander_yv if gap<-20 else 0)
                if not e.appear and visible(e.x,self.bgl):
                    self.fire_enemy(e);e.frame=(e.frame+1)%4;e.rotate_only=True;e.wake=self.tick+3
                else:e.wake=self.tick+6
                return
            # LANDG: direct pixel adjustments independent of velocity integrator.
            ex=e.x&0xffe0;hx=h.x&0xffe0
            if ex!=hx:e.x=(e.x+(32 if signed(ex)<signed(hx) else -32))&MASK
            goal=h.py-12
            if goal!=e.py:e.y+=self.lander_yv if goal>e.py else ~self.lander_yv
            elif ((e.x+0x40-h.x)&MASK)<=0x80:
                e.state='lift';e.vy=~self.lander_yv;h.state='abducted';h.vy=e.vy;self.events.append('abduct');e.wake=self.tick+3;return
            self.fire_enemy(e);e.wake=self.tick+1;return
        # LANDF never checks the target slot during ascent. Even if the
        # astronaut is shot, the Lander flies to YMIN+8 before LNDFXA
        # notices the empty target slot and returns it to the reserve.
        if e.state=='lift':
            if e.py>52:
                self.fire_enemy(e);e.frame=(e.frame+1)%4;e.wake=self.tick+3;return
            e.state='absorb'
            # LANDFX: LSKSND starts as the Lander begins absorbing a humanoid.
            self.events.append('absorb')
        if e.state=='absorb':
            if h is None or h.state=='dead':
                self.enemies.remove(e);self.reserve+=1;return
            e.vy=h.vy=0
            if h.py>e.py:
                h.y-=256;e.wake=self.tick+1
                # LNDFX0 clears D, then loads A (not B) with $12.
                # SNDOUT sees B=0 (idle), not the intended bonus pulse.
                # Preserve the existing LSKSND spinner rather than invent a pulse.
            else:
                self.kill_human(h,((int(relative(h.x,self.bgl))&~1)+2,h.py))
                self.mutate(e);self.events.append('mutation')

    def mutant(self,e):
        # LMA12 SCZ0: signed CMPY/BGE; not a shortest-path wrap calculation.
        e.vx=self.mutant_xv if signed(self.plabx)>=signed(e.x) else -self.mutant_xv
        close=((self.plabx-e.x+380)&MASK)<=0x700
        dy=self.screen_y-e.py
        v=self.mutant_yv
        if close:
            e.vy=v if dy>=0 else ~v  # SCZ6/7: seek player height
        elif dy>0:
            e.vy=~v if dy<=8 else 0  # SCZ2/3: avoid same firing line
        else:
            e.vy=v if signed(dy,8)>-8 else 0
        # SCZ5 falls through to SCZ10 even OFF screen. SCZ7 checks OBJX
        # only in the close branch. OBJX approximated by native visibility.
        if not close or visible(e.x,self.bgl):
            hop=self.mutant_ry if self.rng.seed&128 else -self.mutant_ry
            y=(e.py+hop)&255
            if y<44:y=240
            e.y=(y<<8)|(e.y&255)
            self.fire_enemy(e)
        e.wake=self.tick+3

    def integrate(self):
        # SCPROC: ISCAN every eight ticks, OSCAN two ticks later.
        # Two ASLB/ROLA pairs multiply inactive velocity by FOUR, not eight.
        for a in self.humans+self.enemies:
            if a.state=='dead':continue
            n=1 if a.active else (4 if self.tick%8==0 else 0)
            a.x=(a.x+n*a.vx)&MASK;a.y+=n*a.vy
            if a.kind!='human':
                if a.py<44:a.y=(240<<8)|(a.y&255)
                elif a.py>240:a.y=(44<<8)|(a.y&255)
            if self.tick%8==0 and not a.active and in_active(a.x,self.bgl):a.active=True
            if self.tick%8==2 and a.active and not in_active(a.x,self.bgl):a.active=False

    def fall_logic(self):
        for h in self.humans:
            if h.state=='fall' and self.tick>=h.wake:
                if h.vy+8<0x300:h.vy+=8
                if h.py>=altitude(h.x):
                    if h.vy<=0xe0:self.land(h,250)
                    else:self.kill_human(h,((int(relative(h.x,self.bgl))&~1)+2,h.py+7))
                h.wake=self.tick+4
            if h.state=='carry':
                h.x=(self.plabx+128)&MASK;h.y=(self.screen_y+10)<<8
                if h.py>altitude(h.x):self.land(h,500)
