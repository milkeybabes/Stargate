"""Alternating players: SD51 START/STTRAN, PLSTR5, PLE01–PLE3."""
from inhabitants import World

class Match:
    def __init__(self, players, resources, settings=None):
        self.worlds=[World() for _ in range(players)]
        self.index=0; self.timer=128 if players==2 else 0; self.phase='prompt' if self.timer else 'play'
        for w in self.worlds:
            from adjustments import values
            a=values(settings or {});w.adjustments=a
            w.lives=w.bombs=resources; w.inviso_energy=min(255,resources*a[17]);w.bonus_interval=w.next_bonus=a[0]*1000
        self.done=False
    @property
    def world(self):return self.worlds[self.index]
    def next_player(self):
        n=len(self.worlds)
        for k in range(1,n+1):
            i=(self.index+k)%n
            if self.worlds[i].lives:
                self.worlds[i].rng=self.world.rng
                self.index=i; self.phase='prompt'; self.timer=128;return
        self.phase='over';self.timer=96
    def step(self, **inputs):
        if self.done:return
        if self.phase=='bonus':
            w=self.world
            if w.wave_timer>1:
                if w.game_over:w.wave_timer-=1;w.tick+=1
                else:w.step()
                return
            if w.lives:w.step()
            self.after_death();return
        if self.phase!='play':
            self.timer-=1
            if self.timer<=0:
                if self.phase=='over':self.done=True
                elif self.phase=='out':self.next_player()
                else:self.phase='play'
            return
        w=self.world; dying=getattr(w,'death_timer',0)
        w.step(**inputs)
        if dying and not w.death_timer:
            if w.wave_clear and (len(self.worlds)>1 or w.game_over):
                self.phase='bonus';return
            self.after_death()
    def after_death(self):
        w=self.world
        if len(self.worlds)==1:
            if w.game_over:self.phase='over';self.timer=96
            else:self.phase='play'
        elif not w.lives and any(v.lives for v in self.worlds):self.phase='out';self.timer=96
        else:self.next_player()
    def draw(self,thrust=False):
        from stargate_render import draw
        return draw(self.world,thrust,match=self)
