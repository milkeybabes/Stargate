"""MESS2 message priorities, duration and blink; TEXT31 TAB35 original masks."""
GLYPHS={'0': [[255, 240, 240, 240, 255], [240, 240, 240, 240, 240]], '1': [[15, 15, 15, 15, 15], [0, 0, 0, 0, 0]], '2': [[255, 0, 255, 240, 255], [240, 240, 240, 0, 240]], '3': [[255, 0, 15, 0, 255], [240, 240, 240, 240, 240]], '4': [[240, 240, 255, 0, 0], [240, 240, 240, 240, 240]], '5': [[255, 240, 255, 0, 255], [240, 0, 240, 240, 240]], '6': [[255, 240, 255, 240, 255], [240, 0, 240, 240, 240]], '7': [[255, 0, 0, 0, 0], [240, 240, 240, 240, 240]], '8': [[255, 240, 255, 240, 255], [240, 240, 240, 240, 240]], '9': [[255, 240, 255, 0, 0], [240, 240, 240, 240, 240]], ' ': [[0, 0, 0, 0, 0]], '!': [[15, 15, 15, 0, 15], [0, 0, 0, 0, 0]], ',': [[0, 0, 0, 15, 0], [0, 0, 0, 240, 240]], '.': [[0, 0, 0, 0, 15], [0, 0, 0, 0, 0]], '^': [[0, 15, 255, 0, 0], [240, 255, 255, 240, 240], [0, 0, 240, 0, 0]], ':': [[0, 15, 0, 15, 0], [0, 0, 0, 0, 0]], '-': [[0, 0, 255, 0, 0], [0, 0, 240, 0, 0]], 'A': [[255, 240, 255, 240, 240], [240, 240, 240, 240, 240]], 'B': [[255, 240, 255, 240, 255], [240, 240, 0, 240, 240]], 'C': [[255, 240, 240, 240, 255], [240, 0, 0, 0, 240]], 'D': [[255, 240, 240, 240, 255], [0, 240, 240, 240, 0]], 'E': [[255, 240, 255, 240, 255], [240, 0, 240, 0, 240]], 'F': [[255, 240, 255, 240, 240], [240, 0, 240, 0, 0]], 'G': [[255, 240, 240, 240, 255], [240, 0, 240, 240, 240]], 'H': [[240, 240, 255, 240, 240], [240, 240, 240, 240, 240]], 'I': [[240, 240, 240, 240, 240]], 'J': [[0, 0, 0, 240, 255], [240, 240, 240, 240, 240]], 'K': [[240, 240, 255, 240, 240], [240, 240, 0, 240, 240]], 'L': [[240, 240, 240, 240, 255], [0, 0, 0, 0, 240]], 'M': [[255, 240, 240, 240, 240], [255, 240, 240, 0, 0], [240, 240, 240, 240, 240]], 'N': [[255, 240, 240, 240, 240], [240, 240, 240, 240, 240]], 'O': [[255, 240, 240, 240, 255], [240, 240, 240, 240, 240]], 'P': [[255, 240, 255, 240, 240], [240, 240, 240, 0, 0]], 'Q': [[255, 240, 240, 255, 0], [240, 240, 240, 240, 240]], 'R': [[255, 240, 255, 240, 240], [240, 240, 0, 240, 240]], 'S': [[255, 240, 255, 0, 255], [240, 0, 240, 240, 240]], 'T': [[255, 15, 15, 15, 15], [240, 0, 0, 0, 0]], 'U': [[240, 240, 240, 240, 255], [240, 240, 240, 240, 240]], 'V': [[240, 240, 240, 15, 15], [240, 240, 240, 0, 0]], 'W': [[240, 240, 240, 240, 255], [0, 0, 240, 240, 255], [240, 240, 240, 240, 240]], 'X': [[240, 240, 15, 240, 240], [240, 240, 0, 240, 240]], 'Y': [[240, 240, 255, 15, 15], [240, 240, 240, 0, 0]], 'Z': [[255, 0, 15, 240, 255], [240, 240, 0, 0, 240]]}
# descriptor: priority, duration, packed column offset, colour, blink interval
DESCRIPTORS={'landers':(0x20,0x80,12,5,8),'few':(0xe0,0xc0,11,15,0),'unstable':(0xf0,0xff,10,5,24),'warp':(0x80,0x90,4,7,0),'probe':(0xa0,0x50,12,8,0)}
class Messages:
    def __init__(self):self.key=None;self.left=0;self.age=0;self.value=0
    def send(self,key,value=0,conditional=False):
        if conditional and self.key!=key:return False
        if self.left and DESCRIPTORS[key][0]<DESCRIPTORS[self.key][0]:return False
        self.key=key;self.left=DESCRIPTORS[key][1];self.age=0;self.value=value;return True
    def step(self):
        if self.left:
            self.left-=1;self.age+=1
            if not self.left:self.key=None
    def cancel(self,key):
        if self.key==key:self.left=1
    def draw(self,f,p,border):
        if not self.key:
            paint(f,128,39,'^  SCANNER  ^',border&15);return
        key=self.key;_,_,offset,col,blink=DESCRIPTORS[key]
        if blink:p[5]=255 if self.age//blink%2==0 else 0
        msg={'landers':'ALL LANDERS DESTROYED!','few':' HUMANOIDS REMAINING: '+str(self.value),'unstable':'PLANET SURFACE UNSTABLE!','warp':'WARP REQUIRES '+str(self.value)+' ADDITIONAL M'+('AN' if self.value==1 else 'EN'),'probe':'POD INTERSECTION - 0:'+str(self.value).zfill(2)}[key]
        paint(f,88+2*offset,39,msg,col)

def paint(f,x,y,msg,col):
    for ch in msg:
        masks=GLYPHS[ch]
        for i,mask in enumerate(masks):
            for j,b in enumerate(mask):f.pair(x+i*2,y+j,b & (col*17))
        x+=2*len(masks)
