"""Small buyer-visible arithmetic fixture only; actual Blender verification is separate."""
from math import pi,sin,cos
def fixture(f,density,wind,mix):
    rows=[]
    for i in range(192):
        if ((73*i)%192+.5)/192 > density: continue
        snow=int(((61*i)%192+.5)/192 < mix)
        u=((101*i)%192+.5)/192; t=(u+(f-1)/(60+60*snow))%1
        rows.append((i,snow,wind*t*(1+.4*snow)+.135*snow*sin(2*pi*t),.075*snow*cos(2*pi*t),.36+3.85*(1-t)))
    return rows
for d,w,s,expected in [(1,.65,0,(192,0)),(1,.65,.5,(192,96)),(.5,-.8,.5,(96,48)),(0,-.8,1,(0,0)),(1,0,1,(192,192))]:
    a=fixture(61,d,w,s); assert (len(a),sum(v[1] for v in a))==expected
a=fixture(61,.5,-.8,.5); b=fixture(61,.5,.65,.5)
assert all(x[0:2]==y[0:2] and x[2]<y[2] and x[3:]==y[3:] for x,y in zip(a,b))
print("f61 density=0.5: 48 rain + 48 snow; negative wind moves all 96 points left relative to positive; density=0 empty; PASS")
