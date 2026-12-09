"""TESTB12 adjustment limits and preset tables, stored as packed BCD."""
from startup import FACTORY_ADJUSTMENTS,save_settings
from render import Frame
from messages import paint, GLYPHS
from bonus_font import text
from stargate_graphics import PALETTE

def dec(v):return (v>>4)*10+(v&15)
def bcd(v):return (v//10)*16+v%10
LIMITS=((0,50),(1,20),(0,50),(0,8),(0,99),(0,99),(0,99),(0,99),(0,99),(0,99),(0,1),(0,5),(0,30),(0,99),(0,20),(0,99),(0,10),(5,20),(2,9),(1,99),(3,20))
DIFF=((5,30,0,0,0),(0,10,0,0,0),(3,13,0,0,0),(5,30,0,0,0),(5,50,2,6,1),(5,99,2,7,2))
PRICE=((1,4,1,1,0,0),(1,4,1,2,4,0),(6,0,1,1,0,0),(1,4,1,1,0,0),(1,16,6,2,0,0),(1,4,1,2,0,0),(1,0,4,1,0,0),(1,0,2,1,0,0),(1,0,2,2,0,0))
LABELS=('EXTRA SHIP EVERY','SHIPS FOR 1 CREDIT GAME','SHIPS FOR 2 CREDIT GAME','PRICING SELECTION','LEFT SLOT UNITS','CENTER SLOT UNITS','RIGHT SLOT UNITS','UNITS REQUIRED FOR CREDIT','UNITS REQUIRED FOR BONUS CREDIT','MINIMUM UNITS FOR ANY CREDIT','FREE PLAY','MASTER DIFFICULTY CONTROL','INITIAL DIFFICULTY','MAXIMUM DIFFICULTY','FIRST WAVE ACCELERATED DIFFICULTY','LAST WAVE ACCELERATED DIFFICULTY','DIFFICULTY ACCELERATION RATE','INVISO TIME PER SHIP','MEN NEEDED TO WARP','LAST WAVE WARP ALLOWED','LETTERS FOR HIGHEST SCORE NAME')

def values(settings):return [dec(v) for v in settings.get('adjustments',FACTORY_ADJUSTMENTS)]
def change(settings,i,d):
    a=values(settings)
    if (4<=i<=9 and a[3]) or (12<=i<=16 and a[11]):return
    lo,hi=LIMITS[i];a[i]=min(hi,max(lo,a[i]+d))
    if i==11:a[12:17]=DIFF[a[i]]
    elif i==3:a[4:10]=PRICE[a[i]]
    elif 12<=i<=16:a[11]=0
    elif 4<=i<=9:a[3]=0
    settings['adjustments']=[bcd(v) for v in a]

class Operator:
    def __init__(self):self.active=False;self.page=0;self.cursor=0;self.confirm=False
    def open(self):self.active=True;self.page=0;self.cursor=0;self.confirm=False
    def rows(self,s):
        a=values(s)
        if self.page==0:return [('GAME ADJUSTMENT',''),('MORE ADJUSTMENTS',''),('SOUND TEST',''),('BOOKKEEPING',''),('RETURN TO GAME','')]
        if self.page==3:return [(k.replace('_',' ').upper(),str(v)) for k,v in s.get('audits',{}).items() if isinstance(v,int)]+[('RETURN','')]
        indices=range(11) if self.page==1 else range(11,21)
        r=[(LABELS[i],('YES' if a[i] else 'NO') if i==10 else str(a[i]*1000 if i==0 else a[i])) for i in indices]
        return r+([('MORE ADJUSTMENTS','')] if self.page==1 else [('RESTORE FACTORY SETTINGS',''),('CLEAR BOOKKEEPING TOTALS',''),('RESET HIGH SCORE TABLE','')])
    def key(self,action,cab):
        s=cab.settings;rows=self.rows(s);n=len(rows)
        if action=='back' or (action=='up' and self.cursor==0):
            self.confirm=False
            if self.page==2:self.page=1;self.cursor=11
            elif self.page:self.page=0;self.cursor=0
            else:self.active=False
            return
        if action in ('up','down'):self.cursor=min(n-1,max(0,self.cursor+(-1 if action=='up' else 1)));self.confirm=False;return
        if action not in ('plus','minus'):return
        if self.page==0:
            if self.cursor==2:return 'sound'
            if self.cursor==4:self.active=False;return
            self.page=(1,2,0,3)[self.cursor];self.cursor=0;return
        if self.page==3:self.page=0;self.cursor=0;return
        if self.page==1 and self.cursor==11:self.page=2;self.cursor=0;return
        if self.page==2 and self.cursor>=10:
            if not self.confirm:self.confirm=True;return
            if self.cursor==10:s['adjustments']=list(FACTORY_ADJUSTMENTS)
            elif self.cursor==11:s['audits']={}
            else:
                for k in ('champion','high_scores','mortals'):s.pop(k,None)
            self.confirm=False
        else:change(s,self.cursor+(11 if self.page==2 else 0),1 if action=='plus' else -1)
        cab.persist_credits()
    def draw(self,s):
        f=Frame();p=list(PALETTE);p[9]=255;p[10]=7;p[11]=0xc7;p[12]=0x38
        text(f,45,15,('OPERATOR MENU','GAME ADJUSTMENT','MORE ADJUSTMENTS','BOOKKEEPING')[self.page],9)
        for i,(label,val) in enumerate(self.rows(s)):
            y=32+i*14
            while sum(2*len(GLYPHS.get(ch,GLYPHS[' '])) for ch in label)>236:label=label[:-1]
            paint(f,12,y,label,10 if i==self.cursor else 9)
            paint(f,254,y,val,12)
        paint(f,12,226,'PRESS FIRE AGAIN TO CONFIRM' if self.confirm else 'A Z MOVE   FIRE INCREASE   THRUST DECREASE',11)
        return f.rgb(p)
