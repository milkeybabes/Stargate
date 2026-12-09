"""LOG11 SECRET/HALL presentation; TEXT31 message coordinates."""
from bonus_font import text, GLYPHS
from messages import paint
from startup import FACTORY_ADJUSTMENTS
# TESTC8 DEFHSR / DEFSC2, packed BCD decoded.
IMMORTALS=[('VID',41645),('KID',41635),('LTD',41630),('DRJ',36440),('LED',21857),('SAM',19555),('SSR',14565),('EPJ',12755),('JER',12750),('CRB',12150),('PGD',11110),('KJF',10420),('MRS',9235),('MLG',9190),('CHO',8405),('TMH',7655),('WIZ',7535),('MHS',6785),('MDR',6665),('MPT',5960),('W R',5670),('DGY',5560),('GHH',5430),('EJS',5320),('BAC',5240),('G W',5220),('JJK',5210),('S M',5180),('R G',5155),('L R',5130),('SFD',5115),('AKD',5105),('CWK',5070),('LIU',5045),('TIM',5020),('KRD',4865),('NHD',4785),('RAY',4765),('GAY',4765),('RKM',4555)]
def large(f,a,s,c):return text(f,2*(a>>8),a&255,s,c)
def small(f,a,s,c):paint(f,2*(a>>8),a&255,s,c)
def secrets(f,credits,adjustments):
    n=adjustments[18]; v=adjustments[19]; last=(v>>4)*10+(v&15)
    x=0x40*2
    for ch,c in zip('SECRETS',range(8,1,-1)):x=text(f,x,0x44,ch,c)
    for a,heading,body,c in [(0x1055,'WARP:',f' RESCUE {n} HUMANOIDS AND CARRY THEM INTO STARGATE',8),(0x106f,'INVISO:','ACTIVATE INVISO ANTIMATTER CLOAKING DEVICE TO DISAPPEAR',7),(0x10b7,'SMART BOMB:',' DESTROYS ALL ENEMIES ON SCREEN',4)]:
        x=large(f,a,heading,c);paint(f,x+(x%2),a&255,body,c)
    for a,s,c in [(0x225d,f'WARP NOT ALLOWED AFTER WAVE {last}',8),(0x2263,'FLYING BACKWARDS INTO STARGATE INHIBITS WARP',8),(0x2477,'AND DESTROY EVERYTHING IN YOUR PATH',7),(0x237d,' RED LINE BELOW SMART BOMB DISPLAY SHOWS INVISO TIME LEFT',7),(0x3f89,'TRANSPORTS PLAYER TO HUMANOIDS BEING',6),(0x3f91,'ABDUCTED.  OTHERWISE TRANSPORTS PLAYER',6),(0x3f97,'TO OPPOSITE SIDE OF PLANET',6),(0x32a3,'PLANET EXPLODES WHEN ALL HUMANOIDS LOST',5),(0x32ab,'HUMANOIDS RESTORED AFTER EVERY 5TH WAVE',5)]:small(f,a,s,c)
    large(f,0x1089,'STARGATE:',6);large(f,0x10a3,'HUMANOIDS:',5)
    # ONSG at $338F, source palette registers 1,4,7.
    for x,y,w,h,c in [(102,139,15,12,1),(106,142,7,6,4),(109,144,1,2,7)]:
        f.hline(x,x+w,y,c);f.hline(x,x+w,y+h-1,c);f.vline(x,y,y+h,c);f.vline(x+w-1,y,y+h,c)
    small(f,0x14ca,'EXTRA SHIP, SMART BOMB, INVISO TIME AWARDED EVERY 10000 POINTS',10)
    large(f,0x3ee0,f'CREDITS: {credits}',1)
def hall(f,age,settings):
    large(f,0x3d3a,'IMMORTALS',1);large(f,0x40c0,'MORTALS',1)
    champ=settings.get('champion',{'name':'PHRED WILLIAMS','score':102181,'initials':'PHR'})
    large(f,0x0e47,f"1.  {champ['name']}  {champ['score']}  [{champ['initials']}\\",10)
    entries=settings.get('high_scores') or [{'name':n,'score':s} for n,s in IMMORTALS]
    for i,e in enumerate(entries[:39]):
        if i>=age:break
        x=0x0c*2+(i//13)*96;y=0x56+(i%13)*7;c=1+i%8
        name=str(e.get('name',''))[:3].upper();name=''.join(ch if ch in GLYPHS else ' ' for ch in name)
        # PR35V rank, initials and PRSCOR at +$E00.
        paint(f,x,y,f'{i+2:2d}  {name}',c);paint(f,x+28,y,str(e.get('score',0)).rjust(7),c)
    for i in range(6):
        x=24+(i//2)*96;y=0xd0+(i%2)*7;e=(settings.get('mortals') or [{'name':n,'score':s} for n,s in IMMORTALS[3:9]])[i];paint(f,x,y,f"{i+1} {e['name']:3} {e['score']:7}",1+i%8)
