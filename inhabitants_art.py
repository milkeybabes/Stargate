from stargate_graphics import picture
HUMAN_EXPLOSION=picture('ASXP1')[2]
def sprite(a,odd=0):
    if a.kind=='human':name='ASTP'+str((1 if a.direction<0 else 3)+a.frame%2)
    elif a.kind=='lander':name='LNDP'+str(1+a.frame%4)
    else:name='SCZP1'
    return picture(name,odd)
def pixels(a,odd=0):
    w,h,data=sprite(a,odd)
    return [(2*c+k,r) for c in range(w) for r in range(h) for k in (0,1) if data[c*h+r] & (15 if k else 240)]
