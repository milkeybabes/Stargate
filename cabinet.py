"""First cabinet presentation pass: LOG11 CRDPAG, START and OTSGM."""
from render import Frame
from stargate_graphics import PALETTE
from stargate_render import pic
from bonus_font import text
from messages import paint
from logo_data import LETTERS
from help_pages import secrets, hall
from startup import FACTORY_ADJUSTMENTS, save_settings

OPMTAB=(7,0x87,255,255,0xc7,0xc7,255,255)
LCTAB=(0x37,0x2f,0x27,0x1f,0x17,0x47,0x47,0x87,0x87,0xc7,0xc7,0xc6,0xc5,0xcc,0xcb,0xca,0xc0,0xd0,0x98,0x38,0x33)
SHKTAB=(7,15,0x17,0x1e,0x25,0x2c,0x2b,0x2a,0x28,0x60,0xd0,0xc0,0xc3,0x85,0x47,0x87)

def logo_columns():
    columns=[]
    for c,off,col in zip('STARGATE',(0,16,31,47,63,79,95,111),range(1,9)):
        data=LETTERS['SG'+c];i=0;x=off*2
        while data[i]:
            n=1
            if data[i]&0xc0==0x80:n=data[i]&63;i+=1
            y=0;runs=[]
            while True:
                v=data[i];i+=1;length=v&63
                if v&64:runs.append((y,length))
                y+=length
                if v&128:break
            for _ in range(n):columns.append((x,col,tuple(runs)));x+=1
    return tuple(columns)
COLUMNS=logo_columns()
LOGO_READY=150+len(COLUMNS)+40
HALO_START=LOGO_READY+40
# LOG2: region $0E58 through $967C (exclusive), split at $4B.
HALO_X0,HALO_Y0=28,88
HALO_X1,HALO_Y1=300,124
HALO_SPLIT=150
HALO_RIGHT=280 # HAL$55 sets XTEMP to $8C
HALO_VERTICAL=(HALO_X1-HALO_X0)//2
HALO_DURATION=HALO_VERTICAL+2*(HALO_Y1-HALO_Y0)

def halo_run(f, coords):
    # VFILL/HFILL: recolour the first and last two solid pixels of each run.
    run=[]
    def shade():
        for x,y in run[:2]+run[-2:]:f.pixel(x,y,9)
    for x,y in coords:
        if f.data[y*312+x]:run.append((x,y))
        else:shade();run=[]
    # VADV/HADV exits at the boundary without shading the trailing edge.
    for x,y in run[:2]:f.pixel(x,y,9)

def logo_halo(f,age):
    if age<0:return
    # Two nibble columns per NAP 1, then alternating left/right half rows.
    for x in range(HALO_X0,min(HALO_X1,HALO_X0+2*(age+1))):
        halo_run(f,((x,y) for y in range(HALO_Y0,HALO_Y1)))
    for i in range(min(2*(HALO_Y1-HALO_Y0),max(0,age-HALO_VERTICAL+1))):
        y=HALO_Y0+i//2
        lo,hi=(HALO_X0,HALO_SPLIT) if i%2==0 else (HALO_SPLIT,HALO_RIGHT)
        halo_run(f,((x,y) for x in range(lo,hi)))


def large(f,addr,s,c):text(f,2*(addr>>8),addr&255,s,c)
def small(f,addr,s,c):paint(f,2*(addr>>8),addr&255,s,c)
def border(f,c):
    for x in range(0,88):f.pixel(x,43,c)
    for x in range(216,312):f.pixel(x,43,c)
    for y in range(7,43):f.pixel(87,y,c);f.pixel(216,y,c)
    for y in (7,36):
        for x in range(88,92):f.pixel(x,y,c)
        for x in range(212,216):f.pixel(x,y,c)
    for x in range(144,160):f.pixel(x,36,9)

def resources(f,n,x):
    for i in range(n):pic(f,'PL1P',x+8*i,19);pic(f,'SBPIC',x+8*i,26)
    for i in range(n*2):f.pair(x+2*i,32,255);f.pair(x+2*i,33,255)

def start_package(credits,players):
    if players not in (1,2) or credits<players:return None
    return (players*2,7) if credits>=players*2 else (players,3)

class Cabinet:
    def __init__(self, settings=None, settings_path=None):
        self.settings=settings if settings is not None else {}
        self.settings_path=settings_path
        self.credits=self.settings.get('credits',0);self.age=0
        self.mode='credits' if self.credits else 'hall';self.demo=None
    def persist_credits(self):
        self.settings['credits']=self.credits
        if self.settings_path is not None:save_settings(self.settings_path,self.settings)
    def coin(self, in_game=False, slot=0):
        from adjustments import values
        a=values(self.settings);audit=self.settings.setdefault('audits',{});key=('left_coins','center_coins','right_coins')[slot];audit[key]=audit.get(key,0)+1
        units=audit.get('pending_units',0)+a[4+slot];bonus=audit.get('bonus_units',0)+a[4+slot]
        before=self.credits
        if a[7] and units>=max(a[7],a[9]):
            earned,units=divmod(units,a[7]);self.credits=min(99,self.credits+earned)
        if a[8] and audit.get("pending_units",0)+a[4+slot]>=a[9]:
            earned,_=divmod(bonus,a[8]);self.credits=min(99,self.credits+earned)
            if earned:units=bonus=0
        audit["credits_awarded"]=audit.get("credits_awarded",0)+self.credits-before
        audit.update(pending_units=units,bonus_units=bonus);self.persist_credits()
        if not in_game:self.mode='credits';self.age=0;self.demo=None
    def help(self,mode):
        if self.mode!=mode:self.mode=mode;self.age=0;self.demo=None
    def step(self):
        self.age+=1
        if self.mode=='logo' and self.age>=HALO_START+HALO_DURATION+255:
            from attract import Attract
            self.help('attract');self.demo=Attract()
        if self.mode=='attract':
            self.demo.step()
            if self.demo.phase=='done':self.help('hall')
        if self.mode=='credits' and self.age>=8*276:self.help('hall')
        if self.mode=='secrets' and self.age>=197//8+16*60:self.return_to_menu()
        if self.mode=='hall' and self.age>=197//10+45+8*60:self.help('logo')
    def start(self,players):
        from adjustments import values
        a=values(self.settings)
        pack=start_package(self.credits,players)
        if a[10]:pack=(0,a[1])
        elif pack:pack=(pack[0],a[2] if pack[0]==players*2 else a[1]) if a[2] or pack[0]==players else (players,a[1])
        if pack:
            audit=self.settings.setdefault('audits',{});key=f'games_{players}_player';audit[key]=audit.get(key,0)+1
            self.credits-=pack[0];self.persist_credits()
        return pack
    def finish_game(self, score_entered=False):
        # LOG11 GOV$: ATRFLG forces HALL even with credits remaining.
        self.mode='hall' if score_entered or not self.credits else 'credits'
        self.age=0;self.demo=None
    def return_to_menu(self):self.mode='credits' if self.credits else 'logo';self.age=0;self.demo=None
    def preview(self):
        from adjustments import values
        a=values(self.settings)
        if self.credits<2:return (1,a[1])
        phase=self.age%276
        if phase<10 or 138<=phase<148:return (0,0)
        players=1 if phase<138 else 2
        return players,a[2] if self.credits>=players*2 and a[2] else a[1]
    def draw(self):
        if self.mode=='attract':return self.demo.draw()
        f=Frame();p=list(PALETTE);p[10]=OPMTAB[(self.age//5)%8]
        if self.mode=='credits':
            p[1]=LCTAB[(self.age//3)%len(LCTAB)];p[15]=(0x2f,0x07,0x07)[(self.age//6)%3];p[8]=0xc7;p[9]=255;p[6]=0x92
            border(f,6)
            players,n=self.preview()
            if players:
                large(f,0x3514,f'{players} PLAYER START',10);resources(f,n,14)
                if players==2:resources(f,n,218)
            large(f,0x3e40,f'CREDITS: {self.credits}',1)
            from adjustments import values
            adj=values(self.settings)
            for a,c,n in ((0x1958,1,adj[1]),(0x5958,2,adj[2])):
                large(f,a,f'{c} CREDIT GAME',15)
                large(f,a+0x18,f'{n} SHIPS',1)
                large(f,a+0x28,f'{n} SMART BOMBS',1)
                large(f,a+0x38,f'{n} INVISO UNITS',1)
            small(f,0x14ac,f'EXTRA SHIP, SMART BOMB, INVISO TIME AWARDED EVERY {adj[0]*1000} POINTS' if adj[0] else 'NO EXTRA SHIP AWARDS',10)
            small(f,0x33c0,'GAME SECRETS:PRESS REVERSE',8)
            small(f,0x2bcc,'HIGH SCORE DISPLAY:PRESS HYPERSPACE',8)
            small(f,0x3ee0,'COPYRIGHT 1981',10);small(f,0x35e8,'WILLIAMS ELECTRONICS INC.',10)
        elif self.mode in ('secrets','hall'):
            for j in range(1,9):p[j]=LCTAB[((self.age//3)+j-1)%len(LCTAB)]
            speed=8 if self.mode=='secrets' else 10
            for x,c,runs in COLUMNS[:min(len(COLUMNS),self.age*speed)]:
                for y,n in runs:f.vline(28+x,16+y,16+y+n,c)
            if self.mode=='secrets':secrets(f,self.credits,self.settings.get('adjustments',FACTORY_ADJUSTMENTS))
            else:hall(f,self.age,self.settings)
        else:
            # LOG11 OOM/OTSGM: 25-character operator lines, then logo at $0E58.
            a=self.age;op1='WILLIAMS ELECTRONICS INC.';op2='PRESENTS:'
            large(f,0x2520,op1[:min(len(op1),a//3)],10)
            large(f,0x3b30,op2[:max(0,(a-75)//3)],10)
            count=max(0,min(len(COLUMNS),a-150))
            if a<150+len(COLUMNS)+40:
                if a>=150:p[0]=SHKTAB[((a-150)//8)%16] if (a-150)%8<5 else 0
                for j in range(1,9):p[j]=0
            else:
                for j in range(1,9):p[j]=LCTAB[((a//3)+j-1)%len(LCTAB)]
            for x,c,runs in COLUMNS[:count]:
                for y,n in runs:f.vline(28+x,88+y,88+y+n,c)
            if a>=HALO_START:
                p[9]=7
                logo_halo(f,a-HALO_START)
            if a>=LOGO_READY:
                large(f,0x3498,'COPYRIGHT 1981',10);large(f,0x25a8,'WILLIAMS ELECTRONICS INC.',10)
                large(f,0x3abc,f'CREDITS: {self.credits}',10)
                small(f,0x28cc,'HIGH SCORE DISPLAY:PRESS HYPERSPACE',8);small(f,0x30d4,'GAME SECRETS:PRESS REVERSE',8)
        return f.rgb(p)
