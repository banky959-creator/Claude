import sys
from lib import *
from ep05 import cloth,fillp,bez
CH=[('H','فيه يوم قلت:|كفاية كده'),
('S','عيّنات اترمت،'),('S','وفلوس راحت،'),('S','ومشاوير ما جابتش نتيجة'),
('S','وبقيت أرجع البيت'),('S','وأنا مش عارف'),('S','أنا بعمل إيه أصلًا'),
('S','يمكن الحاجة اللي في دماغي'),('S','مش موجودة'),
('H','يمكن الأسهل|إني أقف هنا…'),('S','وأقفل الموضوع'),
('S','لحد ما حكيت لواحد صاحبي…'),('H','وكان عنده|نفس الحكاية')]
def steps(x,y,n,w,h,sg=-1):      # stair profile, climbing in direction sg
    p=[(x,y)]
    for i in range(n):p+=[(x+sg*i*w,y-(i+1)*h),(x+sg*(i+1)*w,y-(i+1)*h)]
    return np.array(p,float)
def s1(s,g,t,a):       # a climb towards the piece; the gold line stops half way up
    X,Y,w,h=960,1120,88,46;stop=s.wd(0,3);gone=E(t,s.wd(0,4),s.e(0)+.35)
    ground(g,Y,a,1)
    # the way still to go: dashed, and it fades once he stops
    up=steps(X-4*w,Y-4*h,4,w,h);up=np.r_[up,[(80,Y-8*h)]];v=a*(1-.72*gone)
    dash(g,up,DEAD,2.6,v,1,(14,11))
    g.c.save();g.c.set_dash([9,10]);hood(g,196,Y-8*h-352*.74-4,.74,v,1,0,DEAD,False,det=0);g.c.restore()
    # the steps already built
    for i in range(4):
        x=X-i*w;y=Y-(i+1)*h;k=E(t,-.9+i*.42,-.2+i*.42)
        g.line(seg(x,Y,x,y),LN,2.6,a,0,k);g.line(seg(x-w,Y,x-w,y),DM,2,a,0,k)
        for j in range(1,5):g.line(seg(x-j*w/5,Y,x-j*w/5,y),DM,1.5,a*.8,0,k)
    k=.30+.70*(1-(1-cl((t+.05)/(stop+.12)))**1.6);e=g.line(steps(X,Y,4,w,h),GD,5.5,a,0,k)
    g.dot(*e,13,GD,a)
    if k<1:q=(t*1.6)%1;g.line(arc(*e,13+30*q,0,360,50),GD,2,a*(1-q))
    else:                           # a hard stop: the bar comes down in front of him
        b=O(t,stop+.05,stop+.35);g.line(seg(e[0]-34,e[1]-150+150*0,e[0]-34,e[1]-150+150*b),IV,7,a)
FALL=[(205,1065,-8,0),(420,1066,5,2),(312,1052,14,4),(530,1060,-16,5),(250,945,20,1),(470,942,-9,3),(360,905,9,2),(400,800,-22,4)]
def s2(s,g,t,a):       # samples dropped on a heap, then the coins go one by one
    a0,b0,r0=s.c(1),s.c(2),s.wd(2,1);G=1130;ground(g,G,a,1);S=142
    for i,(x,y,r,z) in enumerate(FALL):
        u=a0-.22+i*.105;k=cl((t-u)/.34)
        if k<=0:continue
        yy=lerp(500,y,k*k)-9*math.sin(math.pi*cl((t-u-.34)/.2))*(k>=1);c=g.c;c.save();c.translate(x,yy);c.rotate(math.radians(r+(1-k)*70))
        fillp(g,[(-S/2,-S/2),(S/2,-S/2),(S/2,S/2),(-S/2,S/2)],BG,a*min(1,k*2.5));cloth(g,0,0,S,a*min(1,k*2.5),1,z,mix(LN,DEAD,E(t,u+.2,u+.6)),DM);c.restore()
    X,rx,ry,hh,n=820,104,27,36,9
    for i in range(n):
        q=O(t,b0-.34+i*.03,b0-.04+i*.03);o=cl((t-(r0-.12)-(n-1-i)*.085)/.42)
        if q<=0 or o>=1:continue
        o2=o*o;x=X+o2*170;y=G-ry-8-i*hh-(1-q)*60-90*math.sin(o*math.pi*.5);v=a*q*(1-o)
        el=arc(0,0,1,0,360,70);top_=np.c_[x+el[:,0]*rx,y-hh+6+el[:,1]*ry];lo=arc(0,0,1,0,180,40);bot=np.c_[x+lo[:,0]*rx,y+lo[:,1]*ry]
        fillp(g,np.r_[bot,top_[35:71]],BG,v);g.line(bot,GD,3,v);g.line(top_,GD,3,v)
        for d in(-1,1):g.line(seg(x+d*rx,y,x+d*rx,y-hh+6),GD,3,v)
        if i==n-1 or o>0:g.line(np.c_[x+el[:,0]*rx*.72,y-hh+6+el[:,1]*ry*.68],GD,1.8,v*.8)
    k=E(t,r0+.45,r0+.85);dash(g,np.c_[X+arc(0,0,1,0,360)[:,0]*rx,G-ry-8+arc(0,0,1,0,360)[:,1]*ry],DEAD,2,a*k,1,(9,9))
HM=(540,800)
LT_=lambda i,j:(HM[0]+i*150-j*37,HM[1]-i*14+j*130)
LOOP=[[(0,0),(2,0),(2,-2),(1,-2),(1,-1),(0,-1),(0,0)],[(0,0),(0,-2),(-2,-2),(-2,-1),(-1,-1),(-1,0),(0,0)],
    [(0,0),(-3,0),(-3,1),(-1,1),(-1,2),(0,2),(0,0)],[(0,0),(0,1),(1,1),(1,2),(3,2),(3,1),(2,1),(2,0),(0,0)]]
FAR=[2,2,2,4]
def s3(s,g,t,a):       # every road he takes brings him back to the same door
    a0=s.c(3);en=s.e(3)+.1
    for i in range(-5,6):
        k=E(t,a0-.35+abs(i)*.03,a0+.25+abs(i)*.03)
        for d in(-6,6):
            A,B=LT_(i,-3),LT_(i,3);g.line(seg(A[0]+d,A[1],B[0]+d,B[1]),DM,1.6,a*.65,0,k)
            if abs(i)<4:A,B=LT_(5,i*1.),LT_(-5,i*1.);g.line(seg(A[0],A[1]+d,B[0],B[1]+d),DM,1.6,a*.65,0,k)
    n=len(LOOP);st=(en-a0+.2)/n;tip=None
    for i,R in enumerate(LOOP):
        p=np.array([LT_(*q) for q in R],float);u=a0-.2+i*st;k=cl((t-u)/(st*1.02));k=k*k*(3-2*k);d=E(t,u+st,u+st+.35)
        if k<=0:continue
        e=g.line(p,mix(GD,DEAD,d),lerp(5,3,d),a*(1-.25*d),0,k)
        if k<1:tip=e
        m=p[FAR[i]];q=O(t,u+st*.5,u+st*.5+.2)
        for z in(-1,1):g.line(seg(m[0]-13*z,m[1]-13,m[0]+13*z,m[1]+13),mix(IV,DEAD,d),4,a*q)
    x,y=HM;h=np.array([(x-46,y+44),(x-46,y-14),(x,y-58),(x+46,y-14),(x+46,y+44),(x-46,y+44)],float)
    g.dot(x,y,74,BG,a);g.line(h,IV,3.6,a);g.line(np.array([(x-13,y+44),(x-13,y+8),(x+13,y+8),(x+13,y+44)],float),IV,2.6,a)
    if tip is not None:g.dot(*tip,11,GD,a)
def s4(s,g,t,a):       # one window lit at night, then inside it: a sheet and a line that goes nowhere
    a0,b0,c0=s.c(4),s.c(5),s.c(6);G=1130;x0,x1,tp=300,780,540;nc,nr=5,5;cw=(x1-x0)/nc;rh=(G-tp)/nr
    hm=s.wd(4,2);lit=O(t,hm+.02,hm+.25);z=E(t,b0-.12,b0+.75)
    wx,wy=x0+2.5*cw,tp+1.5*rh;ww,wh=60,74;S=math.exp(math.log(9.6)*z);tx,ty=lerp(wx,540,z),lerp(wy,800,z)
    T=lambda p:np.c_[(np.asarray(p,float)[:,0]-wx)*S+tx,(np.asarray(p,float)[:,1]-wy)*S+ty]
    o=a*(1-E(z,.2,.7));g.c.save();g.c.rectangle(0,410,W,810);g.c.clip()
    if o>.004:
        k=E(t,a0-.4,a0+.35);g.line(T(seg(80,G,1000,G)),LN,3,o,0,k)
        g.line(T([(x0,G),(x0,tp),(x1,tp),(x1,G)]),DEAD,3,o,0,k);g.line(T(seg(x1+14,tp-14,x0-14,tp-14)),DEAD,3,o,0,k)
        for r in range(nr):
            for c in range(nc):
                if (r,c)==(1,2):continue
                X,Y=x0+(c+.5)*cw,tp+(r+.5)*rh
                if r==nr-1 and c==2:g.line(T([(X-24,G),(X-24,Y-20),(X+24,Y-20),(X+24,G)]),DEAD,2.4,o*k)
                else:g.line(T(rect(X-30,Y-37,X+30,Y+37)),DM,2,o*cl(k*2-.6-(r+c)*.05))
        # moon and a few stars
        m=E(t,a0-.3,a0+.4);g.line(T(path([(884,470),((842,492),(842,560),(884,582)),((824,580),(806,486),(884,470))])),LN,2.6,o,0,m)
        for i,(X,Y) in enumerate(((170,500),(232,640),(140,770),(930,690),(880,830),(420,470),(650,480))):g.dot(*T([(X,Y)])[0],2.6,LN,o*m*(.45+.4*math.sin(t*3+i*2)))
        # he walks home; then the light goes on
        w=E(t,a0-.25,hm+.05);X=lerp(1000,540,w);p=T([(X,G-13)])[0];g.dot(*p,10,GD,o*(1-lit))
    g.c.restore();R=rect(wx-ww/2,wy-wh/2,wx+ww/2,wy+wh/2);P=T(R);fillp(g,P,GD,a*lit*lerp(.42,.07,z));g.line(P,mix(DM,GD,lit),lerp(2.4,4,z),a*max(lit,.9*E(t,a0-.2,a0+.3)))
    i=a*E(z,.72,1)
    if i<=.004:return
    zz=S/9.6;g.c.save();g.c.translate(tx,ty);g.c.scale(zz,zz);g.c.translate(-540,-800)
    yb=1075;g.line(seg(828,yb,252,yb),LN,3.2,i)          # table, board, lamp
    bd=np.array([(300,yb-16),(338,660),(640,660),(678,yb-16),(300,yb-16)],float);g.line(bd,LN,3,i);g.line(seg(652,785,326,785),DM,1,0)
    g.line(np.array([(742,yb),(742,780),(690,600)],float),LN,3,i);g.line(seg(780,yb-4,704,yb-4),LN,5,i);g.dot(742,780,7,LN,i)
    sh=np.array([(716,572),(664,606),(612,594),(674,530),(716,572)],float)
    fillp(g,[(620,598),(664,606),(668,yb-16),(310,yb-16)],GD,i*.10*(1+.25*math.sin(t*7)*math.sin(t*2.3)));fillp(g,sh,BG,i);g.line(sh,LN,3,i)
    # the scribble: starts as a clean line, then tangles
    n=900;u=np.linspace(0,1,n);r=np.clip((u-.10)*3,0,1);cx=620-235*u**.6*1.0;cx=np.where(u<.1,620-900*u,490+0*u)
    th=u*2*math.pi*9.3
    xx=488+r*(112*np.sin(th*.93+1.1)+38*np.sin(th*2.17));yy=868+r*(112*np.cos(th*.71)+34*np.sin(th*1.63+.6))
    f=np.clip(u/.10,0,1);sx,sy=612,720;xx=np.where(u<.10,lerp(sx,488,f),xx);yy=np.where(u<.10,720+148*f**2,yy)
    q=cl((t-b0-.45)/(s.e(6)+.15-b0-.45));g.line(np.c_[xx,yy],IV,2.6,i,0,q);g.c.restore()
_r=np.random.default_rng(6)
def _pts():
    o=[]
    for q,w,tone in HOOD:
        if tone:continue
        L=np.hypot(*np.diff(q,axis=0).T).sum();o.append(resamp(q,max(2,int(L/8))))
    return np.concatenate(o)
PT=_pts();PR=_r.random((len(PT),4))
def s5(s,g,t,a):       # the piece in his head: only dots, and it does not hold
    a0,b0=s.c(7),s.c(8);Z=1.62;X,Y=540,785-150*Z;go=s.wd(8,1)-.12
    k=(t-a0+.3)/.95;gr=E(t,b0-.1,go+.4);g.c.save();g.c.rectangle(0,400,W,860);g.c.clip()
    for (x,y),(p,q,r,z) in zip(PT,PR):
        ap=O(k,(1-(y+66)/420)*.0+(y+66)/420*.7,(y+66)/420*.7+.3)
        if ap<=0:continue
        u=cl((t-go-.42*(1-(y+66)/432)*1-.12*p)/.85);br=1.6*math.sin(t*2.6+q*6.3)
        px=X+x*Z+br-u*u*(60+190*p)-(1-ap)*18*(q-.5);py=Y+y*Z+br*.7-u**1.6*(50+230*q)+26*math.sin(u*5+r*6)*u
        g.dot(px,py,lerp(3.5,2.2,u),mix(GD,DEAD,gr),a*ap*(1-u)*(.72+.28*math.sin(t*5+z*6.3)))
    g.c.restore()
ML=[np.hypot(*np.diff(c,axis=0).T).sum() for c in MARK]
STOP=(sum(ML[:-2])+ML[-2]*.62)/sum(ML)      # the exact place the intro stopped
def s6(s,g,t,a):       # the half-drawn mark from the intro, then the shutter comes down on it
    a0,st,b0=s.c(9),s.wd(9,4),s.c(10);en=s.e(10);W_,cy,G=760,790,1010
    k=STOP*(1-(1-cl((t-a0+.25)/(st-a0+.25)))**1.5);d=E(t,st+.25,b0+.1)
    sh=E(t,b0-.28,en+.05);top_,bot=452,1120
    ground(g,bot,a,E(t,a0-.3,a0+.3))
    cut=lerp(top_+14,bot-20,sh) if t>b0-.5 else 400
    g.c.save();g.c.rectangle(0,cut,W,bot-cut);g.c.clip()       # behind the shutter it is gone
    tip=markline(g,540,cy,W_,a,k,mix(LN,DEAD,d),3.6)
    if tip is not None:
        g.dot(*tip,12,GD,a*(1-.9*E(t,b0,b0+.35)))
        if t<st:q=(t*1.6)%1;g.line(arc(*tip,12+28*q,0,360,50),GD,2,a*(1-q))
    g.c.restore()
    if t>b0-.5:                 # roller shutter, slat by slat, leaves a hair of light
        v=a*E(t,b0-.5,b0-.2);x0,x1=96,984;e=lerp(top_+14,bot-20,sh)
        g.c.rectangle(x0,top_,x1-x0,e-top_);g.c.set_source_rgba(*BG,v);g.c.fill()
        for x in(x0,x1):g.line(seg(x,top_-26,x,bot),LN,3,v)
        g.line(rect(x0-10,top_-34,x1+10,top_),LN,3,v)
        y=e
        while y>top_+6:g.line(seg(x1-6,y,x0+6,y),LN if y==e else DEAD,4 if y==e else 2,v*(1 if y==e else .8));y-=37
        g.line(seg(600,e-15,480,e-15),LN,4,v)
        l=E(t,en-.15,en+.3)
        if l>0:fillp(g,[(x0+6,e+5),(x1-6,e+5),(x1-6,bot-3),(x0+6,bot-3)],GD,v*l*.55);g.line(seg(lerp(540,x1-6,l),bot-4,lerp(540,x0+6,l),bot-4),GD,4,v*l)
def s7(s,g,t,a):       # his half climb, and next to it somebody else's: the same one
    a0,tl,fr,b0,sm=s.c(11),s.wd(11,2),s.wd(11,4),s.c(12),s.wd(12,2);Y=1120;w,h,n=76,88,5;XR,XL=1004,76
    ground(g,Y,a,1)
    def side(X,sg,k,dotk):
        p=steps(X,Y,n,w,h,sg);g.line(p,LN,4,a,0,k)
        for i in range(n):
            q=cl(k*n*1.05-i);x=X+sg*i*w;y=Y-(i+1)*h
            for j in range(1,5):g.line(seg(x+sg*j*w/5,Y,x+sg*j*w/5,y),DM,1.5,a*.8,0,q)
            g.line(seg(x+sg*w,Y,x+sg*w,y),DM if i<n-1 else LN,2 if i<n-1 else 3.4,a,0,q)
        e=p[-1]-np.array([sg*22,18]);return e
    k1=E(t,a0-.35,a0+.25);e=side(XR,-1,k1,1);d1=O(t,a0-.1,a0+.2);mt=E(t,sm+.35,s.end+.25);g.dot(e[0]-mt*72,e[1],15*d1,GD,a*d1)
    # telling: rings travel from him across the gap
    for i in range(4):
        u=(t-tl-i*.28)/1.1
        if 0<u<1:g.line(arc(*e,20+330*u,128,232,70),GD,3.2*(1-u)+.8,a*(1-u)*.9*(1-E(t,b0,b0+.4)))
    k2=E(t,b0-.25,sm+.35);d2=O(t,fr-.08,fr+.22)
    m=side(XL,1,k2,1) if k2>0 else np.array([XL+n*w-22,Y-n*h-18.])
    g.dot(m[0]+mt*72,m[1],15*d2,GD,a*d2);u=(t-fr)/.7
    if 0<u<1:g.line(arc(*m,15+60*u,0,360,60),GD,2.4,a*(1-u))
    j=E(t,sm-.05,sm+.55);y=e[1]+18          # the missing piece between the two
    xa,xb=XR-n*w,XL+n*w;g.line(seg(xa,y,lerp(xa,540,j),y),GD,6,a*(j>0));g.line(seg(xb,y,lerp(xb,540,j),y),GD,6,a*(j>0))
EP=Ep(6,CH,[(0,1,s1),(1,3,s2),(3,4,s3),(4,7,s4),(7,9,s5),(9,11,s6),(11,13,s7)],('الحلقة الجاية','صاحبي','بكرة، الساعة 9 بالليل'))
# the bed thins out after the hook and opens again on «حكيت»
_a,_b=EP.c(1),EP.wd(11,2)
_m=f"clip((t-{_a:.2f})/1.2\\,0\\,1)*clip(({_b+.35:.2f}-t)/.7\\,0\\,1)"
EP.music=f"asplit[p][q];[p]lowpass=f=420,volume='{_m}':eval=frame[p1];[q]volume='1-{_m}':eval=frame[q1];[p1][q1]amix=inputs=2:normalize=0"
if __name__=='__main__':run(EP,sys.argv[1:])
