"""Native cabinet startup and persistent settings (not hardware diagnostics)."""
import json
from pathlib import Path
from render import Frame
from bonus_font import text

# TESTB12 DEFALT: raw adjustment bytes (BCD where applicable).
FACTORY_ADJUSTMENTS = [0x10,3,7,3,1,4,1,1,0,0,0,3,5,0x30,0,0,0,0x10,4,0x10,0x20,0,0,0,0,0,0]
DEFAULTS = {'schema':1, 'adjustments':FACTORY_ADJUSTMENTS, 'high_scores':[], 'audits':{}, 'credits':0}
TEST_TICKS = 180
RESTORE_TICKS = 180

def save_settings(path,data):
    path=Path(path)
    path.parent.mkdir(parents=True,exist_ok=True)
    temp=path.with_suffix('.json.tmp')
    temp.write_text(json.dumps(data,indent=2)+'\n',encoding='utf-8')
    temp.replace(path)

def load_settings(path):
    path=Path(path)
    try:
        data=json.loads(path.read_text(encoding='utf-8'))
    except FileNotFoundError:
        data=json.loads(json.dumps(DEFAULTS))
        path.parent.mkdir(parents=True,exist_ok=True)
        temp=path.with_suffix('.json.tmp')
        temp.write_text(json.dumps(data,indent=2)+'\n',encoding='utf-8')
        temp.replace(path)
        return data, True
    # Never silently erase a damaged or newer settings file.
    if not isinstance(data,dict) or data.get('schema')!=1 or not isinstance(data.get('adjustments'),list) or len(data['adjustments'])!=len(FACTORY_ADJUSTMENTS) or not all(type(v) is int and 0<=v<=255 for v in data['adjustments']):
        raise ValueError(f'Invalid or unsupported settings: {path}')
    # SD51 INIT10–12 rejects backed-up BCD credit values above 20.
    credits=data.get('credits',0)
    if type(credits) is not int or not 0<=credits<=20:
        data['credits']=0
        save_settings(path,data)
    return data,False

class Startup:
    def __init__(self,path):
        self.settings,self.first_run=load_settings(path)
        self.mode='tests';self.age=0
    def step(self):
        self.age+=1
        if self.mode=='tests' and self.age>=TEST_TICKS:
            self.mode='restore' if self.first_run else 'done';self.age=0
        elif self.mode=='restore' and self.age>=RESTORE_TICKS:
            self.first_run=False;self.mode='tests';self.age=0
    def draw(self):
        f=Frame();p=[0]*16;p[9]=255
        # TEXT31 INSUB / OKMP / RESMSP, packed addresses.
        if self.mode=='tests':
            text(f,0x30*2,0x70,'INITIAL TESTS INDICATE:',9)
            text(f,0x3a*2,0x90,'ALL SYSTEMS GO',9)
        elif self.mode=='restore':
            text(f,0x21*2,0x80,' FACTORY SETTINGS  RESTORED',9)
        return f.rgb(p)
