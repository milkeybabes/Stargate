"""SD51 WVTAB, GETWV, WDELT: byte tables and bounded difficulty arithmetic."""
TABLE = {'lander': ((20, 0, 0, 0), (11, 11, 10, 10, 18, 0, 17, 17, 17, 17, 0, 18)), 'tie': ((3, 0, 0, 0), (0, 0, 0, 0, 1, 0, 2, 3, 3, 3, 0, 2)), 'probe': ((6, 0, 0, 0), (0, 0, 0, 3, 4, 0, 4, 4, 4, 4, 6, 4)), 'mutant': ((20, 0, 0, 0), (0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0)), 'swarmer': ((20, 0, 0, 0), (0, 0, 0, 0, 0, 8, 0, 0, 0, 0, 0, 0)), 'yllabian': ((10, 0, 0, 0), (0, 0, 7, 4, 5, 22, 5, 5, 5, 6, 0, 3)), 'gate': ((3, 0, 0, 0), (1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1)), 'firebomber': ((10, 0, 0, 0), (3, 3, 3, 6, 3, 0, 3, 3, 3, 4, 13, 4)), 'dynamo': ((3, 0, 0, 0), (2, 2, 2, 2, 3, 6, 3, 3, 3, 3, 0, 4)), 'wave_time': ((30, 0, 0, 0), (30, 30, 25, 20, 16, 16, 16, 16, 16, 16, 16, 16)), 'wave_size': ((4, 0, 0, 0), (4, 4, 3, 3, 5, 5, 4, 4, 4, 4, 4, 4)), 'lander_xmax': ((96, 0, 3, 2), (22, 22, 30, 36, 46, 48, 50, 52, 54, 56, 58, 60)), 'lander_yhi': ((1, 0, 0, 0), (0, 0, 0, 1, 1, 1, 1, 1, 1, 1, 1, 1)), 'lander_ylo': ((255, 0, 16, 0), (80, 112, 176, 0, 0, 0, 0, 0, 0, 0, 0, 0)), 'lander_shot': ((255, 16, 252, 254), (255, 74, 58, 42, 42, 40, 38, 36, 34, 32, 30, 28)), 'tie_xv': ((48, 0, 0, 0), (32, 32, 40, 44, 48, 48, 48, 48, 48, 48, 48, 48)), 'mutant_ry': ((3, 0, 0, 0), (1, 1, 1, 2, 2, 2, 2, 2, 2, 3, 3, 3)), 'mutant_yhi': ((1, 0, 0, 0), (0, 0, 0, 1, 1, 1, 1, 1, 1, 1, 1, 1)), 'mutant_ylo': ((255, 0, 8, 6), (64, 98, 224, 2, 18, 24, 30, 36, 42, 48, 54, 60)), 'mutant_xv': ((96, 0, 8, 4), (8, 12, 28, 36, 40, 44, 48, 52, 56, 60, 64, 68)), 'mutant_shot': ((255, 8, 254, 254), (255, 42, 34, 30, 28, 26, 24, 22, 20, 18, 16, 14)), 'sw_xv': ((96, 0, 8, 2), (22, 22, 30, 32, 34, 36, 38, 40, 42, 44, 46, 48)), 'sw_shot': ((40, 10, -2, -1), (25, 25, 25, 25, 24, 23, 22, 21, 20, 19, 18, 17)), 'sw_accel': ((63, 0, 0, 0), (31, 31, 31, 63, 63, 63, 63, 63, 63, 63, 63, 63)), 'ufo_time': ((255, 48, 248, 252), (240, 212, 196, 164, 148, 144, 140, 138, 137, 136, 135, 134)), 'ufo_shot': ((20, 3, 255, 255), (15, 15, 13, 12, 10, 9, 8, 7, 6, 5, 4, 3)), 'ufo_seek': ((200, 40, -12, -8), (250, 240, 220, 200, 200, 192, 184, 176, 168, 162, 154, 146)), 'yl_shot': ((255, 2, 0, 0), (255, 96, 12, 6, 5, 4, 4, 4, 4, 4, 4, 3)), 'yl_accel': ((255, 0, 0, 0), (15, 31, 31, 31, 31, 31, 31, 31, 31, 31, 31, 31)), 'yl_xv': ((104, 24, 1, 1), (32, 32, 56, 72, 88, 88, 88, 88, 88, 88, 88, 88)), 'fb_freq': ((242, 208, 1, 2), (128, 128, 200, 211, 212, 215, 218, 221, 224, 227, 231, 234)), 'fb_dodge': ((255, 0, 0, 0), (48, 48, 64, 80, 160, 160, 160, 160, 160, 160, 160, 160)), 'dyn_freq': ((255, 0, 4, 8), (40, 40, 56, 80, 80, 248, 80, 96, 112, 128, 144, 160)), 'missile_speed': ((80, 0, 2, 2), (1, 8, 32, 36, 40, 44, 44, 48, 48, 48, 48, 60)), 'bm_seek': ((255, 0, 0, 0), (240, 240, 224, 208, 192, 176, 168, 160, 152, 144, 136, 128)), 'bm_shot': ((255, 0, 0, 0), (96, 96, 80, 64, 48, 44, 40, 36, 32, 28, 28, 28)), 'mch_sleep': ((255, 0, 0, 0), (16, 16, 16, 15, 14, 13, 12, 11, 10, 9, 8, 8)), 'mch_xv': ((255, 0, 0, 0), (64, 64, 64, 64, 64, 64, 64, 64, 64, 64, 64, 64)), 'mch_yv': ((255, 0, 0, 0), (1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1))}
def delta(params, index, count=1):
    result=dict(params)
    for _ in range(count):
        for name,(limits,values) in TABLE.items():
            d=limits[index]&255
            d=d-256 if d>=128 else d
            v=result[name]+d
            if 0<=v<=255 and ((d>=0 and v<=limits[0]) or (d<0 and v>=limits[1])):result[name]=v
    return result

def parameters(wave, initial=5, ceiling=30, slope_start=0, slope_end=0, slope_delta=0):
    if wave<0:raise ValueError('negative wave')
    i=min(wave,11)
    p={n:v[i] for n,(_,v) in TABLE.items()}
    if wave and wave%5==0:
        j=10 if wave%10==0 else 5
        for n in list(TABLE)[:9]:p[n]=TABLE[n][1][j]
    steps=max(0,wave-11)
    if slope_start<=wave:steps+=max(0,min(wave,slope_end)-slope_start+1)*slope_delta
    steps=min(ceiling,(steps+initial)&255)
    return delta(p,3,steps)

def apply(w,p):
    w.difficulty=p
    for n in ('wave_time','wave_size','lander_xmax','lander_shot','mutant_xv','mutant_ry','mutant_shot'):setattr(w,n,p[n])
    w.lander_yv=p['lander_yhi']*256+p['lander_ylo'];w.mutant_yv=p['mutant_yhi']*256+p['mutant_ylo']

def value(w,name,legacy):
    return getattr(w,'difficulty',{}).get(name,legacy)


def for_world(w,wave):
    return parameters(wave,*getattr(w,"adjustments",[0]*12+[5,30,0,0,0])[12:17])
