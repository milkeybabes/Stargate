"""Native end-game score entry, based on TESTC8 EGSUB/GODESB and TEXT31."""
from help_pages import IMMORTALS
from startup import FACTORY_ADJUSTMENTS
from render import Frame
from bonus_font import text
from messages import paint
from stargate_graphics import PALETTE

CHAMPION={'name':'PHRED WILLIAMS','initials':'PHR','score':102181}
ALPHABET=' ABCDEFGHIJKLMNOPQRSTUVWXYZ'
DAILY_DEFAULTS=[{'name':n,'score':s} for n,s in IMMORTALS[3:9]]

def tables(settings):
    champ=settings.setdefault('champion',dict(CHAMPION))
    if not settings.get('high_scores'):
        settings['high_scores']=[{'name':n,'score':s} for n,s in IMMORTALS[:39]]
    daily=settings.setdefault('mortals',[dict(r) for r in DAILY_DEFAULTS])
    return champ,settings['high_scores'],daily

def insert(rows,name,score,limit,cap=False):
    if cap:
        same=[i for i,r in enumerate(rows) if r['name']==name]
        if len(same)>=5:
            i=same[-1]
            if score<=rows[i]['score']:return
            rows.pop(i)
    rows.append({'name':name,'score':score});rows.sort(key=lambda r:r['score'],reverse=True);del rows[limit:]

class Entry:
    def __init__(self,settings,scores,save=lambda:None):
        self.settings=settings;self.scores=list(enumerate(scores,1));self.save=save
        self.done=False;self.stage='';self.age=0;self.tune=None;self.next()
    def next(self):
        champ,alltime,daily=tables(self.settings)
        while self.scores:
            self.player,self.score=self.scores.pop(0)
            if self.score>champ['score']:
                self.tune='top_score';self.stage='name';v=self.settings.get('adjustments',FACTORY_ADJUSTMENTS)[20];self.limit=max(1,min(20,(v>>4)*10+(v&15)));self.reset();return
            if self.score>daily[-1]['score'] or self.score>alltime[-1]['score']:
                self.tune='top_score' if self.score>daily[0]['score'] else 'high_score';self.stage='initials';self.limit=3;self.reset();return
        self.done=True
    def take_tune(self):
        tune=self.tune;self.tune=None;return tune
    def reset(self):self.chars=[];self.index=0;self.age=0
    def alphabet(self):return ALPHABET+(']' if self.chars else '')
    def move(self,d):self.index=(self.index+d)%len(self.alphabet())
    def fire(self):
        ch=self.alphabet()[self.index]
        if ch==']':
            self.chars.pop();self.index=0;return
        self.chars.append(ch);self.index=0
        if len(self.chars)==self.limit:self.finish()
    def finish(self):
        value=''.join(self.chars).ljust(self.limit)
        if self.stage=='name':
            self.full_name=value.rstrip();self.stage='champion_initials';self.limit=3;self.reset();return
        champ,alltime,daily=tables(self.settings)
        if self.stage=='champion_initials':
            insert(alltime,champ['initials'],champ['score'],39,True)
            champ.update(name=self.full_name,initials=value,score=self.score)
        elif self.score>alltime[-1]['score']:insert(alltime,value,self.score,39,True)
        if self.score>daily[-1]['score']:insert(daily,value,self.score,6)
        self.save();self.next()
    def step(self):
        self.age+=1
        if self.age>=640*self.limit:self.finish()
    def draw(self):
        f=Frame();p=list(PALETTE);p[4]=255;p[3]=0x2f;p[11]=0xc7;p[9]=255
        def line(a,s,c):text(f,2*(a>>8),a&255,s,c)
        line(0x4010,f'PLAYER {self.player}',4)
        if self.stage=='name':
            line(0x2028,'YOU HAVE JUST COMPLETED THE',11);line(0x2538,'GREATEST STARGATE MISSION',11);line(0x3658,'ENTER YOUR NAME',11);line(0x3468,f'[UP TO {self.limit} LETTERS\\',11);x=90
        else:
            if self.stage=='champion_initials':line(0x4564,'ALSO',9)
            else:line(0x212c,'YOU HAVE ENTERED THE REALM',4);line(0x2338,'OF THE STARGATE IMMORTALS',4)
            line(0x2d58,'ENTER YOUR INITIALS:',4);x=140
        for i in range(self.limit):
            ch=self.chars[i] if i<len(self.chars) else self.alphabet()[self.index] if i==len(self.chars) else ' '
            text(f,x+i*8,128,ch,4)
            if i==len(self.chars) and self.age%32<16:f.hline(x+i*8,x+i*8+6,137,4)
        paint(f,88,192,'USE UP-DOWN LEVER TO SELECT LETTER',3);paint(f,110,204,'USE FIRE TO ENTER LETTER',3)
        return f.rgb(p)
