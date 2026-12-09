"""SGW4 flight-only renderer. Hardware addresses from RB37 and SPHR56."""
from render import Frame

from stargate_graphics import PALETTE,picture
TER=bytes.fromhex('C7C7 C7C7 C7C7 8747 4707 0707 0707 0707 0707 0F1F 1717 1717 1717 1717 1757 9787')
COLTAB=bytes.fromhex('38 39 3A 3B 3C 3D 3E 3F 37 2F 27 1F 17 47 47 87 87 C7 C7 C6 C5 CC CB CA DA E8 F8 F9 FA FB FD FF BF 3F 3E 3C')
TCTAB=((0x81,0x81,0x2f),(0x81,0x2f,7),(0x2f,0x81,7))
SCANNER_GLYPHS={'^': [[0, 15, 255, 0, 0], [240, 255, 255, 240, 240], [0, 0, 240, 0, 0]], ' ': [[0, 0, 0, 0, 0]], 'S': [[255, 240, 255, 0, 255], [240, 0, 240, 240, 240]], 'C': [[255, 240, 240, 240, 255], [240, 0, 0, 0, 240]], 'A': [[255, 240, 255, 240, 240], [240, 240, 240, 240, 240]], 'N': [[255, 240, 240, 240, 240], [240, 240, 240, 240, 240]], 'E': [[255, 240, 255, 240, 255], [240, 0, 240, 0, 240]], 'R': [[255, 240, 255, 240, 240], [240, 240, 0, 240, 240]]}
def pic(f,name,x,y,odd=0):
    w,h,d=picture(name,odd);f.packed(x,y,w,h,d)
def draw_score(f,score,offset=0,color=12):
    digits=['0C0C0C0C0C0C0C00CC0000000000CC00CCCCCCCCCCCCCC00', '00000C00000000000CCCC00000000000CCCCCCCCCCCCCC00', '0C0C0000000C0C00CC00000CC000CC00CCCCCCC00000CC00', '0C00000000000C00CC0000CC0000CC00CCCCCCCCCCCCCC00', '00000C0C000000000CC000CC00000000CCCCCCCCCCCCCC00', '0C0C0C0C00000C00CCC0C0CC0000CC00CC0000CC0C0CCC00', '0C0C0C0C0C0C0C00CCC0C0CCC0C0CC00CC0000CC0C0CCC00', '0C000000000C0C00CC00000CCCC0C000CCCCCCC000000000', '0C0C0C000C0C0C00CCC0C0CCC0C0CC00CC0C0CC00C0CCC00', '0C0C0C0C00000C00CCC0C0CC0000CC00CC0C0CCC0C0CCC00']
    value=str(score).rjust(2,'0')[-7:]
    for i,d in enumerate(value,7-len(value)):f.packed(14+offset+8*i,35,3,8,bytes.fromhex(digits[int(d)].replace("C",format(color,"X"))))

def terrain_color(s):
    base=TER[s.bgl>>11]
    from inhabitants import planet_unstable
    if not planet_unstable(s):return base
    # GEXT0/1/2 writes at 0,5,9; terrain writer every four ticks.
    phase=s.tick%15;age=phase-max(t for t in (0,5,9) if t<=phase)
    return (0 if phase>=9 else 255) if age<=s.tick%4 else base

def draw(s,thrust=False,match=None):
    f=Frame();p=list(PALETTE);
    if getattr(s,'warp_timer',0):
        from warp_effect import draw_warp
        draw_warp(f,p,s.warp_duration-s.warp_timer,s.warp_seed);return f.rgb(p)
    if getattr(s,"planet_effect",None) is not None:
        s.planet_effect.draw(f,p);return f.rgb(p)
    p[7]=terrain_color(s);p[1]=COLTAB[(s.tick//2)%len(COLTAB)]
    if s.tick>=6:p[13:16]=TCTAB[(s.tick//6-1)%3]
    # CBOMB: three ticks blank active score, six ticks RNG-selected colour.
    p[12]=0 if s.tick%9<3 else COLTAB[s.score_color_index]
    from bonus_font import text
    if getattr(s,'challenge_timer',0) and (match is None or match.phase=='play'):
        # TEXT31 CHSUB / CHFBMP / CHYLMP: packed column addresses.
        text(f,2*0x3f,0x70,' WAVE '+str(s.wave)+':',13)
        text(f,2*(0x2e if s.wave%10==0 else 0x32),0x88,'FIREBOMBER SHOWDOWN' if s.wave%10==0 else 'YLLABIAN DOGFIGHT',10)
        return f.rgb(p)
    # RB37 BORDER: literal packed addresses, including inward-only corners.
    border=0x66 if getattr(s,"attract",False) else {1:0xbb,2:0x33,3:0x22,4:0x11,5:0x44}.get(getattr(s,"wave",1),0xbb)
    def put(addr,v):f.pair(2*(addr>>8),addr&255,v)
    for col in list(range(44))+list(range(108,156)):put(col*256+43,border)
    for addr in (0x2c07,0x2d07,0x2c24,0x2d24,0x6b07,0x6a07,0x6a24,0x6b24):put(addr,border)
    for y in range(7,43):put(0x2b00+y,border&15);put(0x6c00+y,border&240)
    for col in range(72,80):
        for y in (6,7,36,37):put(col*256+y,0x99)
    if getattr(s,"planet",True):
        for i,(y,a,b) in enumerate(s.scanner_records()):put((44+i)*256+y,a);put((44+i)*256+y+1,b)
    for col,v in ((72,0x90),(79,0x09)):
        for y in (8,9,34,35):put(col*256+y,v)
    # RB37 SCNR2: scanner packed X from high six bits, Y from OY16 / 8.
    left=(s.bgl-(0x8000-150*32))&65535
    for a in getattr(s,'humans',[])+getattr(s,'enemies',[]):
        if a.state=='dead':continue
        addr=0x2c03+(((a.x-left)&65535)>>10)*256+(a.py>>3)
        color={'human':0x6666,'lander':0x4433,'mutant':0xcc33,'firebomber':0xacca,'dynamo':0x9229,'missile':0x9000,'yllabian':0x2222,'fireball':0x4000,'tie':0x8888,'probe':0xcccc,'swarmer':0x2424,'baiter':0x3333,'baiter_master':0x3333,'munchie':0x3300}[a.kind]
        put(addr,color>>8);put(addr+1,color&255)
    from gate import scanner as scanner_gate
    if not getattr(s,"attract",False) or getattr(s,"demo_gate",False):scanner_gate(f,s,left)
    x=2*(0x47+((s.plax16>>8)>>4));y=3+(s.screen_y>>3)
    f.pair(x,y,0x90);f.pair(x,y+1,0x99);f.pair(x,y+2,0x90);f.pair(x-2,y+1,0x09)
    from messages import Messages
    if getattr(s,"demo_label",None):
        from messages import paint
        addr,label,color=s.demo_label;paint(f,2*(addr>>8),addr&255,label,color)
    elif not getattr(s,"attract",False) or getattr(s,"demo_gate",False):getattr(s,'messages',Messages()).draw(f,p,border)
    offset=204*match.index if match else 0
    worlds=match.worlds if match else [s]
    for j,w in enumerate(worlds):
        x=14+204*j
        active=not match or j==match.index
        spare=max(0,getattr(w,'lives',3)-(1 if not match else int(active and match.phase in ('play','prompt','bonus') and not getattr(w,'death_timer',0))))
        for i in range(min(7,spare)):pic(f,'PL1P',x+8*i,19)
        for i in range(min(7,getattr(w,'bombs',3))):pic(f,'SBPIC',x+8*i,26)
        for i in range(min(35,(w.inviso_energy+4)//5)):f.pair(x+2*i,32,0xff);f.pair(x+2*i,33,0xff)
        draw_score(f,getattr(w,'score',0),204*j,12 if active else 9)
    if getattr(s,"attract",False):draw_score(f,0);draw_score(f,0,204)
    if match and match.phase not in ('play','bonus'):
        # SD51 PL01$, PLE01/PLE2; TEXT31 PLYRMP/GOMP.
        if match.phase in ('prompt','out'):
            text(f,126,128 if match.phase=='prompt' else 120,'PLAYER '+str(match.index+1),1)
        if match.phase in ('out','over'):text(f,122,136 if match.phase=='out' else 128,'GAME OVER',10)
        return f.rgb(p)
    if getattr(s,'wave_clear',False) and not getattr(s,'death_timer',0):
        p[0]=0
        if getattr(s,'warp_target',0):
            text(f,104,80,'...WARP TO WAVE '+str(s.warp_target),9)
            text(f,112,144,'BONUS  X  2000',15)
            count=min(s.bonus_humans,max(0,1+(128+4*s.bonus_humans-s.wave_timer)//4))
            for i in range(count):pic(f,'ASTP3',112+8*i,160)
            draw_score(f,s.bonus_start_score+count*2000,offset)
        elif s.wave%10==5:
            x=text(f,56,112,'YLLABIAN STARFLEET TERMINATED...',14)
            x=text(f,120,144,'2500  ',15)
            for ch,c in zip('BONUS',(13,14,15,13,14)):x=text(f,x,144,ch,c)
            draw_score(f,s.score,offset)
        else:
            text(f,108,80,'ATTACK WAVE '+str(s.wave),1)
            text(f,120,96,'COMPLETED',1)
            text(f,112,144,'BONUS  X  '+str(100*min(s.wave,5)),15)
            count=min(s.bonus_humans,max(0,1+(128+4*s.bonus_humans-s.wave_timer)//4))
            for i in range(count):pic(f,'ASTP3',112+8*i,160)
            draw_score(f,s.bonus_start_score+count*100*min(s.wave,5),offset)
        return f.rgb(p)
    for col,y,c in s.star_pixels():f.pair(2*col,y,(c<<4) if s.bgl&0x40 else c)
    if s.star_erase is not None:
        col,y=s.star_erase;f.pair(2*col,y,0)
    if getattr(s,"planet",True):
        for i,(a,b) in enumerate(s.terrain.columns(s.bgl)):
            f.pixel(2*i,a,7);f.pixel(2*i+1,b,7)
        for x,y in s.lava_pixels():
            f.pair(x,y,0x44);f.pair(x,y+1,0x44)
    from gate import draw as draw_gate
    if not getattr(s,"attract",False) or getattr(s,"demo_gate",False):draw_gate(f,s)
    from inhabitants import sprite,relative
    for a in getattr(s,'humans',[])+getattr(s,'enemies',[]):
        if a.state=='dead':continue
        x=int(relative(a.x,s.bgl));y=a.py
        if 0<=x<300 and 44<=y<=240:
            w,h,data=sprite(a,x&1)
            if a.appear:
                from effects import blocks
                w,h,even=sprite(a,0)
                for xx,yy,b0,b1 in blocks(x//2,y,w,h,even,a.appear):f.pair(xx,yy,b0);f.pair(xx,yy+1,b1)
                continue
            f.packed(x&~1,y,w,h,data)
    for a in getattr(s,'popups',[]):
        x=int(relative(a.x,s.bgl));y=a.y>>8
        name={250:"C25P1",500:"C5P1",1000:"C10P1",1500:"C15P1",2000:"C20P1"}[a.value]
        w,h,data=picture(name,x&1)
        if 44<=y and y+h<=256 and -2*w<x<312:f.packed(x&~1,y,w,h,data)
    for sh in getattr(s,'shots',[]):
        x=int(relative(sh.x,s.bgl));y=sh.y>>8
        if 0<=x<300:pic(f,'YLBP1' if sh.kind=='yllabian' else 'BMBP1',x&~1,y,x&1)
    for exp in getattr(s,'enemy_explosions',[]):
        for xx,yy,b0,b1 in exp.blocks(s.bgl):f.pair(xx,yy,b0);f.pair(xx,yy+1,b1)
    for l in s.lasers:
        for x,b in l.cells.items():f.pair(x,l.y,b)
    for exp in s.inviso_explosions:
        for xx,yy,b0,b1 in exp.blocks(s.bgl):f.pair(xx,yy,b0);f.pair(xx,yy+1,b1)
        xx,yy=exp.center(s.bgl);f.pair(xx,yy,0);f.pair(xx,yy+1,0)
    if getattr(s,'bomb_flash',0)%4 in (1,2):p[0]=255
    if getattr(s,'death_timer',0):
        age=136-s.death_timer
        if age<24 and age%4>=2:
            x,y,_=s.death_origin
            w,h,d=picture('PLAPIC' if s.direction>0 else 'PLBPIC')
            f.packed(x,y,w,h,bytes((0xb0 if v&0xf0 else 0)|(0x0b if v&15 else 0) for v in d))
            p[11]=(7,15,63,127,255,23)[age//4]
        if 24<=age<26:p[0]=255
        return f.rgb(p)
    if getattr(s,'gate_timer',0):
        level=abs(s.gate_timer-14)/15
        p=[int((v&7)*level)|(int(((v>>3)&7)*level)<<3)|(int((v>>6)*level)<<6) for v in p]
        return f.rgb(p)
    if getattr(s,'hyper_timer',0) or getattr(s,'game_over',False):return f.rgb(p)
    if getattr(s,'pro_timer',0):
        p[0]=s.pro_color;p[5]=0
        # Frozen field; the original makes the message visible with each background flash.
        if s.pro_phase!='intro':
            x,y=s.pro_position;text(f,x,y,'2000!',5)
        if not s.inviso_active:
            pic(f,'PLAPIC' if s.direction>0 else 'PLBPIC',(s.plax16>>8)*2,s.screen_y,int(bool(s.plax16&128)))
        return f.rgb(p)
    if s.inviso_active:
        if s.inviso_flash:p[0]=7
        return f.rgb(p)
    x=(s.plax16>>8)*2;y=s.screen_y;col=x-2 if s.direction>0 else x+16
    for j in range(5):f.pair(col,y+1+j,(s.tick//4*17+j*29+0x76)&255)
    if thrust:
        for offset,ys in ((1,(2,3,4)),(2,(2,3,4)),(3,(3,))):
            for j in ys:f.pair(col-2*offset*s.direction,y+j,(s.tick//4*31+j*19+offset*37)&255)
    pic(f,'PLAPIC' if s.direction>0 else 'PLBPIC',x,y,int(bool(s.plax16&128)))
    return f.rgb(p)
