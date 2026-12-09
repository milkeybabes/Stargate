"""Repeatable manual rescue scenario; no changes to normal game rules."""
from inhabitants import World, Actor, altitude

def setup_procatch(w):
    w.step()
    w.enemies.clear(); w.reserve=0; w.shots.clear(); w.lasers.clear()
    w.enemy_explosions.clear(); w.popups.clear()
    w.test_invulnerable=True
    w.spoiler_timer=600
    w.play16=120<<8; w.playv=w.plaxv=0
    x=(w.plabx+42*32)&65535
    h=w.humans[0]; h.x=x; h.y=132<<8; h.state='abducted'; h.active=True; h.vx=0; h.vy=-64
    e=Actor('lander',x,120<<8,vy=-64,state='lift',target=h,wake=w.tick+3,shot=255)
    w.enemies.append(e)
    w.gate_x=(w.plabx+32768)&65535
    return w
