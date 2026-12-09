"""Native single-channel Stargate audio; RA37 SNDLD/SNDSEQ and source tables."""
from defender_sound_sequences import Sequence
from defender_runtime_audio import sound_bytes
from defender_full_audio import pcm
from functools import lru_cache
from collections import deque
from pathlib import Path

def seq(p,*slots):return Sequence(p,slots)
S={
 'hyperspace':seq(0xd0,(1,48,21)), 'high_score':seq(0xff,(1,1,27),(1,1,1)), 'top_score':seq(0xff,(1,1,27),(1,1,2)),
 'coin':seq(0xff,(1,24,0x19)), 'extra_life':seq(0xef,(1,32,0x1e)),
 'death':seq(0xee,(2,8,0x11),(1,32,0x17)), 'start_one':seq(0xf0,(1,64,0x0a)), 'start_two':seq(0xf0,(1,16,0x0b)),
 'smart_bomb':seq(0xe8,(6,4,0x11),(1,16,0x17)), 
 'planet_cannon':seq(0xe8,(1,0x08,0x17)), 'planet_lightning':seq(0xe8,(1,0x18,0x11)),
 'planet_hit':seq(0xe8,(1,0x0a,0x06)), 'planet_laser':seq(0xe8,(1,0x08,0x14)),
 'planet_timing':seq(0xe8,(1,0x08,0x01),(1,0x01,0x13)),
 'catch':seq(0xe0,(3,10,8)), 'rescue':seq(0xe0,(1,24,31)), 'human_lost':seq(0xe0,(1,24,17)), 'fall':seq(0xd8,(1,16,26)),
 'appear':seq(0xd0,(1,48,21)), 'abduct':seq(0xe1,(1,16,11)), 'absorb':seq(0xc8,(10,1,14)), 'laser':seq(0xc0,(1,48,20)), 'grab':seq(0xc0,(1,32,24)),
 'pro_catch':seq(0xff,(1,48,13)), 'inviso':seq(0xec,(1,16,8)), 'warp':seq(0xff,(32,2,0x12),(96,1,0x12)),
 'enemy_fire:yllabian':seq(0xc0,(3,8,2)), 'enemy_fire:dynamo':seq(0xc0,(1,64,25),(1,1,22)), 'enemy_fire:baiter_master':seq(0xd0,(1,16,24)),
 'enemy_hit:baiter_master':seq(0xd0,(1,12,1),(1,8,23)), 'enemy_hit:munchie':seq(0xd0,(1,12,26),(1,8,23)),
}
for kinds,p,t,c in [('lander',0xd0,10,6),('mutant',0xd0,8,23),('probe',0xd0,16,5),('baiter yllabian',0xd0,8,7),('tie dynamo missile',0xd0,10,1),('swarmer',0xc0,8,7),('fireball firebomber',0xe0,24,17)]:
    for k in kinds.split():S['enemy_hit:'+k]=seq(p,(1,t,c))
for kinds,t,c in [('lander baiter',8,3),('mutant fireball',48,9),('swarmer',24,12)]:
    for k in kinds.split():S['enemy_fire:'+k]=seq(0xc0,(1,t,c))
@lru_cache(maxsize=96)
def buffer(code,step=1):
    if code in (0,0x13,0x1b,0x1c):return b'\0\0'*4800
    if code in (2,4,24):return pcm(code,seconds=30)
    return sound_bytes(code,48,step)

class SoundBoard:
    def __init__(self,channel,factory):
        self.channel=channel;self.factory=factory;self.cache={};self.tunes={};self.boot_sound=None;self.log=deque(maxlen=2048);self.reset()
    def reset(self):
        self.channel.stop();self.priority=0;self.slots=();self.index=0;self.repeat=0;self.timer=0;self.acc=0.;self.thrust=False;self.step=0;self.last=None;self.event=None;self.organ=False
    def request(self,event):
        s=S.get(event)
        if not s or s.priority<self.priority:return False
        self.event=event;self.priority=s.priority;self.slots=s.slots;self.index=0;self.repeat=0;self.timer=1;return True
    def preload(self):
        """Build every playable command and every spinner/warp variation before play."""
        from defender_boot_audio import boot_pcm
        from stargate_organ import organ_pcm
        for c in range(32):
            if c in (0,19,27,28):continue
            for step in (range(1,32) if c in (14,18) else (1,)):
                key=(c,step)
                if key not in self.cache:self.cache[key]=self.factory(buffer=buffer(c,step))
        for top in (False,True):
            if top not in self.tunes:self.tunes[top]=self.factory(buffer=organ_pcm(top))
        if self.boot_sound is None:self.boot_sound=self.factory(buffer=boot_pcm())
    def boot(self):
        from defender_boot_audio import boot_pcm
        if self.boot_sound is None:self.boot_sound=self.factory(buffer=boot_pcm())
        self.reset();self.channel.play(self.boot_sound)
    def emit(self,c,loop=False,step=1):
        self.log.append(c);self.last=c;self.thrust=loop and c==22
        if c==27:self.organ=True;self.channel.stop();return
        if self.organ:
            self.organ=False
            if c in (1,2):
                from stargate_organ import organ_pcm
                if (c==2) not in self.tunes:self.tunes[c==2]=self.factory(buffer=organ_pcm(c==2))
                self.channel.play(self.tunes[c==2]);return
        if c in (0,19,28):self.channel.stop();return
        key=(c,step)
        if key not in self.cache:self.cache[key]=self.factory(buffer=buffer(c,step))
        self.channel.play(self.cache[key],loops=-1 if loop else 0)
    def tick(self,events=(),thrust=False,alive=True):
        for e in events:
            if e=='sound_stop':self.reset()
            elif e=='warp_bonus_begin':
                # Native visual effect ends before the source RCKSND timer.
                # Release only that sequence so SCORE replay requests can play.
                if self.event=='warp':
                    self.reset()
            else:self.request(e)
        self.acc+=52/3125
        while self.acc>=.016:
            self.acc-=.016
            if self.timer:
                self.timer-=1
                if self.timer:continue
                if not self.repeat:
                    if self.index>=len(self.slots):self.priority=0
                    else:
                        self.repeat,self.period,self.code=self.slots[self.index];self.index+=1
                if self.repeat:
                    self.repeat-=1;self.timer=self.period
                    if self.code in (14,18):self.step=self.step%31+1
                    else:self.step=0
                    self.emit(self.code,step=max(1,self.step));continue
            if thrust and alive and not self.thrust:self.emit(22,True)
            elif self.thrust and not(thrust and alive):self.channel.stop();self.thrust=False

class SilentBoard:
    def boot(self):pass
    def reset(self):pass
    def request(self,*a):pass
    def tick(self,*a,**k):pass
    def emit(self,*a,**k):pass
