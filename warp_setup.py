"""Manual warp fixture: enter the gate using ordinary flight controls."""
def setup_warp(w, wave=1):
    w.step()
    if wave != 1:
        w.bonus_humans=10
        w.start_wave(wave)
    w.test_invulnerable=True
    w.enemies.clear(); w.shots.clear(); w.lasers.clear(); w.popups.clear()
    w.enemy_explosions.clear()
    # Keep the normal wave active; don't let a cleared fixture finish early.
    w.reserve=max(1,w.reserve); w.spawn_timer=10000; w.spoiler_timer=10000
    w.direction=1; w.plax16=0x2000; w.plaxv=0; w.playv=0
    w.plabx=(w.bgl+((w.plax16>>2)&0xffe0))&65535
    w.play16=112<<8
    w.gate_x=(w.plabx+48*32)&65535; w.gate_y=w.screen_y
    w.gate_timer=0; w.gate_lock=0
    for h in w.humans[:4]:
        h.state='carry'; h.x=w.plabx; h.y=w.play16; h.vx=h.vy=0
    return w
