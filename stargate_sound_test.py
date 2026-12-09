"""F2 standalone audition; no reference samples used."""
from pathlib import Path
NAMES=['Idle','Bomber hit','Yllabian shot','Lander / Baiter shot','GWAVE 04','Pod hit','Lander hit','Baiter / Swarmer hit','Catch / Inviso','Mutant / fireball shot','Start one player','Start two / Lander pickup','Swarmer shot','PRO CATCH','Absorption spinner','Background noise','Background 2','Lightning','Bonus / warp pulse','Stop background','Laser','Appearance','Thrust','Cannon / death','Lander grab / Munchie launch','Coin / missile launch','Humanoid scream','Organ select','Organ note','Variable 1','Extra life','Humanoid land']
class SoundTest:
    def __init__(self,pg,board):self.pg=pg;self.board=board;self.active=False;self.code=1;self.font=pg.font.Font(None,16)
    def key(self,k):
        p=self.pg
        if k==p.K_ESCAPE:self.active=False;self.board.reset()
        elif k in (p.K_UP,p.K_DOWN):self.code=(self.code+(-1 if k==p.K_UP else 1))%32
        elif k==p.K_RETURN:self.board.emit(self.code)
        elif k==p.K_SPACE:self.board.reset()
    def draw(self):
        p=self.pg;f=p.Surface((292,240));f.fill((0,0,0))
        for y,t,c in [(18,'STARGATE NATIVE SOUND TEST',(255,220,0)),(58,f'COMMAND ${self.code:02X}',(255,255,255)),(79,NAMES[self.code],(80,255,180)),(135,'UP / DOWN: SELECT',(255,255,255)),(153,'ENTER: PLAY   SPACE: STOP',(255,255,255)),(171,'F2 / ESC: RETURN',(255,255,255)),(210,'Native synthesis - no WAV assets',(150,150,150))]:f.blit(self.font.render(t,True,c),(10,y))
        return p.image.tobytes(f,'RGB')
