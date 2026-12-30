import sys
from lib import *
from ep03 import cask,hoops
CH=[('H','بُص على الدبليو كويس'),
('S','السي حرف بخط كلاسيكي'),
('S','والدبليو مرسومة خطين تُقال متوازيين،'),('S','مايلين لليمين'),
('S','لوحين من ألواح البرميل…'),('S','أو عمودين شايلين مبنى'),
('S','ودي العلامة اللي هتلاقيها'),('S','صغيّرة على الصدر،'),('S','بنفس لون القطعة'),
('S','الاسم جاهز،'),('S','والعلامة جاهزة…'),
('S','فاضل أصعب حاجة في الحكاية كلها:'),('H','إني ألاقي|اللي هيبنيها')]
def fillp(g,p,col,a):
    if a<=.004:return
    g.c.new_path();g.c.move_to(*p[0])
    for q in p[1:]:g.c.line_to(*q)
    g.c.close_path();g.c.set_source_rgba(*col,a);g.c.fill()
def four(p,ix,n=40):      # closed outline cut at 4 corners (TL,TR,BR,BL), each side resampled alike
    p=np.roll(p,-ix[0],0);ix=[(i-ix[0])%len(p) for i in ix]
    if ix[1]>ix[2]:p=np.roll(p[::-1],1,0);ix=[(-i)%len(p) for i in ix]
    p=np.r_[p,p[:1]];ix=ix+[len(p)-1];return np.concatenate([resamp(p[ix[i]:ix[i+1]+1],n) for i in range(4)])
def stroke4(c):
    c=c[:-1];q=lambda f:int(np.argmin(f))
    top=c[:,1]<14;bot=c[:,1]>1605;x=c[:,0]
    return four(c,[q(np.where(top,x,9e9)),q(np.where(top,-x,9e9)),q(np.where(bot,-x,9e9)),q(x)])
ST=[stroke4(MARK[3]),stroke4(MARK[4])]
MX=(1601+3325)/2          # centre of the W inside the mark
def side4(L,R):           # L,R = left and right edge, top to bottom
    n=40;return np.concatenate([resamp(np.array([L[0],R[0]]),n),resamp(R,n),resamp(np.array([R[-1],L[-1]]),n),resamp(L[::-1],n)])
def s1(s,g,t,a):       # the real mark, then in on the W
    k=E(t,.15,1.55);w=lerp(860,1290,k);sc=w/3326;cy=800
    cx=lerp(540,540+(1663-MX)*sc,k)
    markline(g,cx,cy,w,a*(1-k),1,LN,3,which=(0,1,2))
    markline(g,cx,cy,w,a,1,GD,4.2,which=(3,4),fill=.10+.16*k)
    q=E(t,.7,1.7)       # cap line and base line hold it
    for y in(cy-810*sc,cy+810*sc):dash(g,seg(1010,y,70,y),DEAD,1.6,.8*a,q)
def s2(s,g,t,a):       # the C alone, on the circle it is drawn from
    a0=s.c(1);sc=.405;ox=540-812*sc;oy=806-810*sc;w=3326*sc;X=lambda x:ox+x*sc;Y=lambda y:oy+y*sc
    for i,y in enumerate((0,810,1620)):dash(g,seg(1000,Y(y),80,Y(y)),DEAD,1.6,.8*a,E(t,a0-.15+i*.07,a0+.5+i*.07))
    dash(g,seg(X(812),Y(-90),X(812),Y(1710)),DEAD,1.6,.8*a,E(t,a0,a0+.6))
    z=s.wd(1,2)          # بخط كلاسيكي: the circle behind it
    g.line(arc(X(812),Y(810),812*sc,-60,-420,200),GD,3,a,0,E(t,a0+.1,z+.75))
    cx=ox+w/2;markline(g,cx,oy+810*sc,w,a,E(t,a0-.12,a0+.95),IV,4,which=(0,1,2),fill=.16*E(t,z,z+.7))
    f=s.wd(1,3)          # thick and thin: measured on the letter
    v=E(t,f-.05,f+.5);yy=Y(810);g.line(seg(X(0),yy,X(300),yy),IV,5,a,0,v)
    for x in(0,300):g.line(seg(X(x),yy-20*v,X(x),yy+20*v),IV,3.4,a*v)
def s3(s,g,t,a):       # two strokes -> two staves -> two columns
    a0,m0,b0,c0=[s.c(i) for i in(2,3,4,5)];sc=.40;cy=800
    W2=s.wd(2,2);H2=s.wd(2,3);P=s.wd(2,4)
    kb=E(t,b0-.1,b0+.75);kc=E(t,c0-.05,c0+.7)
    # targets: staves 4 and 6 of the ep03 barrel; columns
    bh,bw=600,470;bcy=800;ys=np.linspace(-1,1,40);prf=1+.20*(1-ys*ys)-.10;ry=.055*bh
    def stave(i):
        e=[]
        for u in(-1+2*i/9,-1+2*(i+1)/9):
            f=math.sin(u*math.pi/2);e.append(np.c_[540+f*bw/2*prf,bcy+ys*bh/2+ry*math.sqrt(1-f*f)])
        return side4(*e)
    G=1130;ct=800
    col=lambda x:side4(np.array([(x-32,ct),(x-32,G)],float),np.array([(x+32,ct),(x+32,G)],float))
    # barrel round them
    q=E(t,b0+.25,b0+1.15)*(1-E(t,c0-.15,c0+.3))
    if q>0:cask(g,540,bcy,bh,bw,a*.62*q,q)
    # guides, parallel
    gd=E(t,P-.1,P+.55)*(1-kb)
    if gd>0:
        for c in MARK[3:]:
            for side in(np.min,np.max):
                x1,x2=[side(c[abs(c[:,1]-v)<9][:,0]) for v in(700,1150)];Xx=lambda v:540+((x1+(x2-x1)*(v-700)/450)-MX)*sc
                p=seg(Xx(-70),cy+(-70-810)*sc,Xx(1780),cy+(1780-810)*sc);dash(g,p,DEAD,1.8,a*.9*(1-kb),E(t,P-.1,P+.55))
    # slant: plumb line and gold angle, on the right-hand stroke
    ms=E(t,m0-.1,m0+.5)*(1-kb)
    if ms>0:
        c=MARK[4];x1,x2=[np.max(c[abs(c[:,1]-v)<9][:,0]) for v in(700,1150)]
        bx=540+(x1+(x2-x1)*(1619-700)/450-MX)*sc;by=cy+809*sc;ang=math.degrees(math.atan2(450,x1-x2))
        g.line(seg(bx,by,bx,by-690),LN,2.4,a*(1-kb),0,E(t,m0-.1,m0+.35))
        lm=s.wd(3,1);r=430;k2=E(t,m0+.1,lm+.4)
        if k2>0:
            e=arc(bx,by,r,-90,-ang,60);g.line(e,GD,4.4,a*(1-kb),0,k2)
            z=max(2,int(k2*59));p=e[z];d=e[z]-e[z-2];d=d/np.hypot(*d);n=np.array([-d[1],d[0]])
            for sg in(1,-1):g.line(np.array([p,p-d*20+n*sg*11]),GD,4.4,a*(1-kb))
    for j in(0,1):
        p0=(ST[j]-np.array([MX,810]))*sc+np.array([540,cy]);p1=stave((3,5)[j]);p2=col((385,695)[j])
        p=lerp(lerp(p0,p1,kb),p2,kc);d=O(t,a0-.12+j*.22,W2-.05+j*.3)
        cc=mix(IV,GD,E(t,b0-.1,b0+.4));fillp(g,p,cc,a*(.05+.17*E(t,H2-.1,H2+.4))*cl(d*3-2));g.line(p,cc,4.2,a,0,d)
    if q>0:hoops(g,540,bcy,bh,bw,a*q,lambda j:cl(q*3-1.2-j*.2))
    # the load they carry
    if t>c0-.3:
        L=s.wd(5,2);M=s.wd(5,3);ground(g,G+4,a,E(t,c0,c0+.5))
        k=E(t,c0+.25,c0+.8);dy=-46*(1-k)
        g.line(rect(250,ct-44+dy,830,ct-4+dy),LN,3.2,a*cl(k*3),0,1)
        building(g,300,780,470,ct-46,a,E(t,L-.15,M+.65),6,4)
def s4(s,g,t,a):       # small on the chest, then the same colour as the cloth
    a0,b0,c0=s.c(6),s.c(7),s.c(8);x,y,S=540,560,1.72;mx,my=x+58*S,y+130*S
    z=E(t,c0-.2,c0+.55);dim=1-.65*z
    hood(g,x,y,S,a*dim,E(t,a0-.2,a0+1.0),mark=False);g.img('mark',mx,my-10*S,46,LN,a*dim*E(t,a0+.35,a0+.9))
    my-=10*S
    sm=s.wd(7,0);k=E(t,sm-.45,sm+.35)
    r=lerp(lerp(150,54,k),292,z);cx,cy=lerp(mx,540,z),lerp(my,812,z)
    if z>0:              # looking close: knit wales, and the mark in the very same tone
        fillp(g,arc(cx,cy,r,0,360),BG,a*z);fillp(g,arc(cx,cy,r,0,360),DM,a*z*.62)
        g.c.save();g.c.new_path();g.c.arc(cx,cy,r,0,7);g.c.clip()
        for i in range(-24,25):
            u=cx+i*24*r/292;n=int(2*r/12)+2;p=np.array([(u+(5 if h%2 else -5)*r/292,cy-r+h*12) for h in range(n)],float);g.line(p,BG,1.5,a*z*.5)
        w=s.wd(8,1);q=E(t,c0-.05,w+.35);g.img('mark',cx,cy,max(12,round(360*r/292)),BG,a*z*.75*q)
        g.img('mark',cx-3,cy-4,max(12,round(360*r/292)),mix(DM,LN,.16),a*z*q)
        # light passes over the stitching
        sh=(t-w+.1)/1.0
        if 0<sh<1:
            c=g.c;X=lerp(cx+420,cx-420,sh);gr=cairo.LinearGradient(X-110,0,X+110,0)
            for o,v in((0,0),(.5,.55),(1,0)):gr.add_color_stop_rgba(o,*LN,v*a*z)
            sf,iw,ih=limg('mark',360);c.save();c.translate(0,0);m=cairo.Matrix(2,0,0,2,-2*(cx-3-180),-2*(cy-4-ih/4));pt=cairo.SurfacePattern(sf);pt.set_matrix(m);c.set_source(gr);c.mask(pt);c.restore()
        g.c.restore()
    g.line(arc(cx,cy,r,-90,270),GD,3.4,a,0,k)
    for d in((1,0),(-1,0),(0,1),(0,-1)):
        g.line(seg(cx+d[0]*(r-12),cy+d[1]*(r-12),cx+d[0]*(r+22),cy+d[1]*(r+22)),GD,3.4,a*cl(k*2-1))
def s5(s,g,t,a):       # the sheet: name in place, mark in place, the third box still empty
    a0,b0=s.c(9),s.c(10);x0,x1=170,910;ys=(500,705,960,1150)
    k=O(t,a0-.15,a0+.45);g.line(rect(x0,ys[0],x1,ys[3]),LN,3,a,0,k)
    for i,y in enumerate(ys[1:3]):g.line(seg(x1,y,x0,y),LN,2.2,a,0,E(t,a0+i*.1,a0+.6+i*.1))
    g.img('word',500,(ys[0]+ys[1])/2,440,IV,a*E(t,a0-.05,a0+.45))
    markline(g,500,(ys[1]+ys[2])/2,340,a,E(t,b0-.15,b0+.6),IV,2.4,fill=E(t,b0+.25,b0+.75))
    for w,y in((s.wd(9,1),(ys[0]+ys[1])/2),(s.wd(10,1),(ys[1]+ys[2])/2)):
        g.line(np.array([(812,y),(832,y+22),(872,y-26)],float),GD,5,a,0,E(t,w-.05,w+.35))
    z=s.wd(10,1);dash(g,rect(x0+26,ys[2]+26,x1-26,ys[3]-26),DEAD,2,a,E(t,z,z+.8))
def s6(s,g,t,a):       # empty plot; the building exists only as dashes; then the line leaves to look
    a0,b0=s.c(11),s.c(12);G=1076;ground(g,G,a,O(t,a0-.15,a0+.3))
    x0,x1,top=330,750,480;p=.8*a
    fx=np.linspace(x0,x1,4);fy=np.linspace(G,top,6)
    for x in(x0-44,x1+44):  # survey stakes
        k=E(t,a0-.05,a0+.35);g.line(seg(x,G,x,G-60*k),LN,3.4,a*k)
    for i,x in enumerate(fx):dash(g,seg(x,G,x,top),LN,2.4,p,O(t,a0-.05+i*.08,a0+.9+i*.08),(14,11))
    for j,y in enumerate(fy[1:]):dash(g,seg(x1,y,x0,y),LN,2.4,p,E(t,a0+.35+j*.17,a0+.9+j*.17),(14,11))
    for r in range(5):
        for c in range(3):
            q=E(t,a0+1.0+(r*3+c)*.075,a0+1.35+(r*3+c)*.075)
            if q>0:dash(g,rect(fx[c]+32,fy[r+1]+30,fx[c+1]-32,fy[r]-30),DEAD,1.8,p*q,1,(9,8))
    z=s.wd(12,1);e=E(t,b0-.1,s.e(12)+.3)
    q=E(t,b0-.35,b0+.05);xx=lerp(540,-40,e);yy=G+40
    g.line(seg(540,yy,xx,yy),GD,4,a*q);g.line(seg(540,G,540,yy),GD,4,a,0,q)
    g.dot(xx,yy,11,GD,a*q)
    if q>0:g.line(arc(xx,yy,11+34*((t*1.3)%1),0,360,50),GD,2,a*q*(1-(t*1.3)%1))
EP=Ep(4,CH,[(0,1,s1),(1,2,s2),(2,6,s3),(6,9,s4),(9,11,s5),(11,13,s6)],('الحلقة الجاية','اللف','بكرة، الساعة 9 بالليل'))
if __name__=='__main__':run(EP,sys.argv[1:])
