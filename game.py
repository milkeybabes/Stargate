"""Flight demonstrator: fixed 60.096 Hz native logic, no ROMs."""
import argparse
from pathlib import Path
from flight import Flight,RATE
from inhabitants import World
from stargate_render import draw
from controls import load_bindings,resolve_bindings,flight_inputs
from render import W,H
from screenshot_capture import next_screenshot_path
from cabinet import Cabinet
from avi_capture import AVI,rgb_to_bgr
from recording import next_recording_path,record_frame
from startup import Startup
from multiplayer import Match
from high_scores import Entry
from startup import save_settings
from display_shell import Presentation

def main():
    ap=argparse.ArgumentParser();ap.add_argument('--flight-only',action='store_true');ap.add_argument('--wave',type=int,choices=range(1,256),default=None);ap.add_argument('--scale',type=int,default=3);ap.add_argument('--fullscreen',action='store_true');ap.add_argument('--invincible',action='store_true',help='Development: disable player deaths');ap.add_argument('--procatch', '--test-procatch', action='store_true', help='Development: final Lander rescue setup');ap.add_argument('--warp-test',action='store_true',help='Development: four passengers and a gate ahead');ap.add_argument('--avi',metavar='FILE');ap.add_argument('--avi-frames',type=int,default=0);ap.add_argument('--record-attract',action='store_true',help='Record normal cabinet attract mode (default with --avi)');ap.add_argument('--bezel',action='store_true');ap.add_argument('--score-test',type=int,metavar='POINTS');ap.add_argument('--nosound',action='store_true');ap.add_argument('--sound-test',action='store_true');a=ap.parse_args()
    if a.score_test is not None and not 0<=a.score_test<=9999999:ap.error('--score-test requires a score between 0 and 9999999')
    if a.avi_frames<0:ap.error('--avi-frames must be nonnegative')
    direct=a.score_test is not None or a.wave is not None or a.flight_only or a.invincible or a.procatch or a.warp_test
    a.wave=a.wave or 1
    if a.procatch and (a.flight_only or a.wave!=1):ap.error('--procatch requires wave 1 gameplay')
    if a.warp_test and (a.flight_only or a.procatch or a.wave not in (1,2,3,4,6,7,8,9)):ap.error('--warp-test requires an ordinary warp-eligible wave')
    import pygame as pg
    pg.mixer.pre_init(48000,-16,1,256,allowedchanges=0)
    pg.init()
    from stargate_audio import SoundBoard,SilentBoard
    audio=SilentBoard()
    if not a.nosound and pg.mixer.get_init()==(48000,-16,1):audio=SoundBoard(pg.mixer.Channel(0),pg.mixer.Sound)
    elif not a.nosound:print('Audio unavailable: expected 48000 Hz signed 16-bit mono')
    from stargate_sound_test import SoundTest
    from adjustments import Operator
    operator=Operator()
    lab=SoundTest(pg,audio);lab.active=a.sound_test
    if a.sound_test:lab.active=True
    pg.display.set_caption('Stargate' + (' — PRO CATCH TEST MODE' if a.procatch else ' — WARP TEST MODE' if a.warp_test else ' — INVINCIBLE TEST MODE' if a.invincible else ''))
    presentation=Presentation(pg,a.scale,a.fullscreen)
    if a.bezel:presentation.toggle_bezel()
    pg.mouse.set_visible(False)
    keys=resolve_bindings(pg,load_bindings(Path(__file__).with_name('controls.json')))
    def new_game():
        if a.flight_only:return Flight()
        w=World();w.test_invulnerable=a.invincible
        if a.warp_test:
            from warp_setup import setup_warp
            return setup_warp(w,a.wave)
        if a.procatch:
            from procatch_setup import setup_procatch
            return setup_procatch(w)
        if a.wave>1:
            w.step();w.bonus_humans=10;w.start_wave(a.wave)
        return w
    settings_path=Path(__file__).with_name("stargate_nvram.json")
    boot=None if direct else Startup(settings_path)
    cab=Cabinet();s=new_game() if direct else None;match=None;entry=None
    if a.score_test is not None:
        s=None;entry=Entry(cab.settings,[a.score_test]);entry=None if entry.done else entry
    boot_wait=160 if boot is not None else 0
    if isinstance(audio,SoundBoard):
        from time import perf_counter
        print('Preparing native Stargate sounds...',flush=True)
        started=perf_counter();audio.preload()
        print(f'Audio ready: {len(audio.cache)} effects/variants + 3 tunes in {perf_counter()-started:.2f}s',flush=True)
        pg.event.pump()
    if boot is not None:audio.boot()
    def current_frame():return lab.draw() if lab.active else operator.draw(cab.settings) if operator.active else (bytes(W*H*3) if boot_wait else boot.draw()) if boot is not None else entry.draw() if entry is not None else cab.draw() if s is None else match.draw(thrust) if match is not None else draw(s,thrust)
    clock=pg.time.Clock();paused=False;acc=0.;running=True;thrust=False
    reverse_pending=False;held=set()
    capture=AVI(a.avi,W,H) if a.avi else None
    try:
      while running:
        dt=min(clock.tick(240)/1000,.1)
        for e in pg.event.get():
            if e.type==pg.QUIT:running=False
            if e.type==pg.VIDEORESIZE:presentation.resize(e.size)
            if e.type==pg.KEYUP:held.discard(e.key)
            if e.type==pg.WINDOWFOCUSLOST:held.clear();reverse_pending=False
            if e.type==pg.KEYDOWN:
                if (e.key==keys["reverse"] or (e.key==pg.K_LALT and pg.K_LALT not in keys.values())) and e.key not in held:reverse_pending=True
                first_press=e.key not in held
                held.add(e.key)
                if e.key==pg.K_F2 and first_press:
                    if boot is not None:continue
                    if lab.active:lab.active=False
                    elif operator.active:operator.active=False
                    else:operator.open()
                    audio.reset();acc=0;held.clear();continue
                if lab.active:
                    if first_press:lab.key(e.key)
                    continue
                if operator.active:
                    mapping={keys['up']:'up',keys['down']:'down',pg.K_UP:'up',pg.K_DOWN:'down',keys['fire']:'plus',keys['thrust']:'minus',pg.K_ESCAPE:'back'}
                    if boot is not None:continue
                    if first_press and e.key in mapping:
                        if operator.key(mapping[e.key],cab)=='sound':lab.active=True
                    continue
                if e.key==pg.K_ESCAPE:running=False
                elif e.key==pg.K_F5 and first_press:paused=not paused;acc=0;reverse_pending=False;audio.reset()
                elif e.key==pg.K_F3 and first_press:
                    boot=None if direct else Startup(settings_path);cab=Cabinet();s=new_game() if direct else None;match=None;entry=None
                    if a.score_test is not None:
                        s=None;entry=Entry(cab.settings,[a.score_test]);entry=None if entry.done else entry
                    acc=0;paused=False;thrust=False;reverse_pending=False;audio.reset()
                    boot_wait=160 if boot is not None else 0
                    if boot is not None:audio.boot()
                elif entry is not None and first_press and e.key in (keys['up'],keys['down'],keys['fire']):
                    if e.key==keys['fire']:entry.fire()
                    else:entry.move(1 if e.key==keys['up'] else -1)
                    if entry.done:entry=None;cab.finish_game(score_entered=True)
                elif e.key in (pg.K_5,pg.K_6,pg.K_7) and first_press and boot is None:
                    audio.request("coin")
                    if s is None and entry is None:cab.coin(slot=e.key-pg.K_5)
                    else:cab.coin(in_game=True,slot=e.key-pg.K_5)
                elif first_press and s is None and boot is None and entry is None and (e.key==keys['reverse'] or (e.key==pg.K_LALT and pg.K_LALT not in keys.values())):
                    cab.help('secrets');reverse_pending=False
                elif first_press and s is None and boot is None and entry is None and e.key==keys['hyperspace']:
                    cab.help('hall')
                elif e.key in (pg.K_1,pg.K_2) and first_press and s is None and boot is None and entry is None:
                    players=1 if e.key==pg.K_1 else 2
                    pack=cab.start(players)
                    if pack:
                        audio.request("start_one" if players==1 else "start_two")
                        match=Match(players,pack[1],cab.settings);s=match.world
                        acc=0;reverse_pending=False
                elif e.key==pg.K_F11 and first_press:
                    presentation.toggle_fullscreen()
                    pg.mouse.set_visible(False)
                elif e.key==pg.K_F10 and first_press:
                    if capture and not capture.closed:capture.close();capture=None
                    elif e.mod & pg.KMOD_SHIFT:
                        capture=AVI(next_recording_path(),W,H)
                        print(f'Recording: {capture.path}')
                    else:
                        presentation.toggle_bezel();pg.mouse.set_visible(False)
                elif e.key==pg.K_F12 and first_press:
                    path=next_screenshot_path()
                    pg.image.save(pg.image.frombytes(current_frame(),(W,H),'RGB'),str(path))
                    print(f'Screenshot: {path}')
        if not paused and not lab.active and not operator.active:
            acc+=dt
            while acc>=1/RATE:
                audio_events=[];audio_thrust=False;audio_alive=False
                if boot is not None:
                    if boot_wait:boot_wait-=1
                    else:boot.step()
                    if boot.mode=="done":
                        from high_scores import DAILY_DEFAULTS
                        boot.settings['mortals']=[dict(r) for r in DAILY_DEFAULTS]
                        cab=Cabinet(boot.settings,settings_path);boot=None
                elif entry is not None:
                    tune=entry.take_tune()
                    if tune:audio.request(tune)
                    entry.step()
                    if entry.done:entry=None;cab.finish_game(score_entered=True)
                elif s is None:cab.step()
                else:
                    inp=flight_inputs(pg.key.get_pressed(),keys,special=not a.flight_only);inp['reverse'] |= reverse_pending or keys['reverse'] in held or (pg.K_LALT not in keys.values() and pg.K_LALT in held);reverse_pending=False;thrust=inp['thrust']
                    old_world=s;old_events=len(getattr(s,'events',[]));old_lasers=tuple(s.lasers)
                    if match is not None:
                        match.step(**inp);s=match.world
                        if match.done:
                            entry=Entry(cab.settings,[w.score for w in match.worlds],lambda:save_settings(settings_path,cab.settings))
                            match=None;s=None;cab.finish_game();thrust=False
                            if entry.done:entry=None
                    else:s.step(**inp)
                    audio_events=list(getattr(old_world,'events',[])[old_events:])
                    if a.flight_only and any(all(l is not old for old in old_lasers) for l in old_world.lasers):audio_events.append('laser')
                    audio_alive=s is not None and not any(getattr(s,k,False) for k in ('death_timer','hyper_timer','gate_timer','warp_timer','wave_clear','game_over','planet_effect','challenge_timer','pro_timer')) and (match is None or match.phase=='play')
                    audio_thrust=thrust and audio_alive
                    if s is not old_world:audio_events.append('sound_stop')
                audio.tick(audio_events,audio_thrust,audio_alive)
                if capture and not capture.closed:
                    record_frame(capture,current_frame())
                    if a.avi_frames and capture.frames>=a.avi_frames:capture.close()
                acc-=1/RATE
        presentation.present(current_frame());pg.display.flip()
    finally:
        if capture:capture.close()
        audio.reset();pg.quit()
if __name__=='__main__':main()
