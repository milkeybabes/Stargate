"""Native packed graphics data; no ROM or CPU emulation needed at runtime."""
import json
from pathlib import Path
DATA=json.loads(Path(__file__).with_name('graphics.json').read_text())
PALETTE=tuple(DATA['palette'])
TDATA=bytes.fromhex(DATA['terrain_hex'])
MTERR=bytes.fromhex(DATA['scanner_hex'])[:192]
def picture(name,odd=0):
    e=DATA['pictures'][name]; frames=e['frames']; f=frames[odd % len(frames)]
    return e['packed_width'],e['height'],bytes.fromhex(f['hex'])
def terrain_heights():
    y=224; heights=[]
    for byte in TDATA[:256]:
        for bit in range(7,-1,-1):
            heights.append(y); y+=1 if byte&(1<<bit) else -1
    assert len(heights)==2048 and y==224
    return tuple(heights)
def draw_picture(frame,name,x,y):
    """Use Defender Frame.packed interface, including odd alignment."""
    w,h,raw=picture(name,x&1);frame.packed(x&~1,y,w,h,raw)
