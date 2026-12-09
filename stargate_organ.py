"""VSNDRM2 ORGAN1 / FIFTH / NINTH. Source-table native synthesis."""
from functools import lru_cache
from williams_6808_core import DAC
T=dict(A=36780//2,BF=38967//2,CS=46340//2,D=49096//2,EF=52015//2,E=55108//2,F=58385//2,G=65535//2,R=65535//2)
D=dict(A=63,BF=55,CS=35,D=29,EF=23,E=18,F=13,G=4,R=4)
FIFTH='G2 R G2 R G2 R EF1:14'
NINTH='D4 R D3 R:5 A3 R A2 R:5 D2 R D1 R A2 R A1 R:7 A2 D2 E2 F2 E2 F2 G3 F2 E2 D2 BF3 A3 G3 F2 E2 D2 CS2 D2 E2 D3 R D2 R A3 R A2 R:5 D1:10'
@lru_cache(maxsize=2)
def organ_pcm(top=False):
    dac=DAC();phase=0
    for item in (NINTH if top else FIFTH).split():
        note,_,mult=item.partition(':');mult=int(mult or 1)
        key=note.rstrip('1234');mask=0 if key=='R' else (0xf8,0x7c,0x3e,0x1f)[int(note[-1])-1]
        if key=='G':mask={2:0xf8,3:0x7c}[int(note[-1])]
        # Source note duration divides before multiplying; final half-note uses /2.
        count=T[key]//(5 if top else 6)//(2 if mult in (10,14) else 4)*(mult//2 if mult in (10,14) else mult)
        for _ in range(count):
            phase=(phase+1)&255;dac.write(((phase&mask).bit_count()<<5)&255, 58+D[key])
    dac.hold(40);return dac.pcm().tobytes()
