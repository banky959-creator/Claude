import sys
from lib import *
from ep03 import staves,top,hoops,prof,bow,RYK
CH=[('H','محل ورا محل…|مصنع ورا مصنع'),
('S','بدأت من محلات القماش'),('S','في جسر السويس،'),
('S','وبعدها مصانع العاشر من رمضان والعبور،'),('S','وبعدها مصانع الخياطة'),
('S','لمست كل خامة،'),('S','وسألت كل مصنع'),
('S','كتير شكله حلو…'),('S','بس أنا مهندس،'),('S','والشكل لوحده مش كفاية'),
('S','وكل مرة كنت بسأل نفس السؤال:'),('H','هتعيش؟'),
('S','والإجابة كانت دايمًا…'),('H','لأ'),
('S','ومع كل لأ…'),('S','كان فيه حاجة جوايا بتقلّ')]
def fillp(g,p,col,a):
    if a<=.004:return
    g.c.new_path();g.c.move_to(*p[0])
    for q in p[1:]:g.c.line_to(*q)
    g.c.close_path();g.c.set_source_rgba(*col,a);g.c.fill()
def rclip(g,x,y,h):g.c.save();g.c.rectangle(x-h,y-h,2*h,2*h);g.c.clip()
def cloth(g,x,y,s,a,k,i,col=LN,tone=DM,pat=1.):
    """a pinked swatch; i picks its weave, so no two neighbours are the same"""
    if a<=.004 or k<=0:return
    n=8;h=s/2;p=[]
    for (ax,ay,bx,by) in((h,-h,-h,-h),(-h,-h,-h,h),(-h,h,h,h),(h,h,h,-h)):
        for j in range(n*2):
            f=j/(n*2);o=(-s*.03 if j%2 else 0);nx,ny=(by-ay)/s,-(bx-ax)/s
            p.append((x+ax+(bx-ax)*f+nx*o,y+ay+(by-ay)*f+ny*o))
    p.append(p[0]);g.line(np.array(p),col,2.4,a,0,k)
    v=a*cl(k*2-1)*pat
    if v<=0:return
    m=h*.82;rclip(g,x,y,m);z=i%6;st=2*m/6
    if z==0:                       # plain weave
        for q in np.arange(-m,m+1,st):g.line(seg(x-m,y+q,x+m,y+q),tone,1.6,v);g.line(seg(x+q,y-m,x+q,y+m),tone,1.6,v)
    elif z==1:                     # rib
        for q in np.arange(-m,m+1,st):
            for d in(-3,3):g.line(seg(x+q+d,y-m,x+q+d,y+m),tone,1.6,v)
    elif z==2:                     # twill
        for q in np.arange(-3*m,3*m,st*.8):g.line(seg(x+q-m,y+m,x+q+m,y-m),tone,1.6,v)
    elif z==3:                     # herringbone
        for q in np.arange(-3*m,3*m,st*.9):
            for c in range(4):
                x0=x-m+c*m/2;sg=1 if c%2 else -1;g.line(seg(x0,y+q,x0+m/2,y+q+sg*m/2),tone,1.6,v)
    elif z==4:                     # knit loops
        for q in np.arange(-m,m+1,st):
            pp=[(x+q+(5 if r%2 else -5),y-m+r*m/6) for r in range(13)];g.line(np.array(pp),tone,1.6,v)
    else:                          # check
        for q in np.arange(-m,m+1,st*2):
            for d in(-8,0,8):g.line(seg(x-m,y+q+d,x+m,y+q+d),tone,1.4,v);g.line(seg(x+q+d,y-m,x+q+d,y+m),tone,1.4,v)
    g.c.restore()
# ---- the wall of swatches, shared by three scenes
P4=[(255+c*190,535+r*182) for r in range(4) for c in (3,2,1,0)]        # right to left, top down
def s1(s,g,t,a):       # one long street walked right to left: shops, then factories, never stopping
    G=1070;m=s.wd(0,3)
    cam=300+430*t+470*max(0,t-m+.1)-(120*E(t,s.c(1)-.5,s.c(1)+.2))
    # far row, slower
    far=cam*.42
    for i in range(12):
        x=880-i*215+far
        if -260<x<1100:
            hh=(190,330,240,400,290)[i%5];b=G-(330+hh*.62);g.line(np.array([(x,G),(x,b),(x+130,b),(x+130,G)],float),DM,2,a*.75)
            for r in range(4):
                for c in range(3):g.line(rect(x+18+c*36,b+22+r*46,x+38+c*36,b+50+r*46),DM,1.4,a*.55)
    pos=0
    for i in range(14):          # near row
        isf=i>=4;w=330 if not isf else 470
        pos-=w+38;X=1420+pos+cam
        if X>1120 or X+w+60<-60:continue
        k=1 if i<3 else E(X,-w-40,-w*.1)
        g.c.save();g.c.rectangle(X-4,300,w+8,G-300);g.c.set_source_rgba(*BG,a);
        g.c.new_path();h=(368 if not isf else 214);g.c.rectangle(X,G-h,w-(0 if not isf else 80),h);g.c.fill();g.c.restore()
        if not isf:shop(g,X,G,1.5,a,1)
        else:factory(g,X,G,2.12,a,1)
    ground(g,G,a,1,0,1080)
    # him: a gold point on the pavement and the way behind it
    y=G+50;g.line(seg(1080,y,430,y),GD,4,a,0,E(t,-.6,.5));u=E(t,-.6,.5);px=lerp(1080,430,u);g.dot(px,y,11,GD,a)
    q=(t*1.4)%1;g.line(arc(px,y,11+30*q,0,360,50),GD,2,a*(1-q))
def bez(p,n=60):return path([p[0],tuple(p[1:])],n)
J,T10,OB=(330,1010),(800,695),(680,955)
R1=bez([(180,1105),(220,1090),(270,1055),J]);R2=bez([J,(400,700),(560,600),T10]);R3=bez([T10,(960,740),(900,955),OB])
def s2(s,g,t,a):       # schematic map, area names only
    b,j,z,ob=s.c(1),s.c(2),s.wd(3,2),s.wd(3,5);a0=b-.12
    rd=[[(80,900),(300,860),(560,960),(1000,880)],[(120,560),(300,700),(420,900),(470,1150)],[(700,1150),(690,960),(560,640),(520,450)],
        [(80,700),(380,640),(700,700),(1000,640)],[(930,450),(900,700),(960,900),(900,1150)],[(80,1040),(400,1120),(700,1040),(1000,1090)]]
    for i,r in enumerate(rd):
        p=bez(r);k=E(t,a0-.35+i*.05,a0+.4+i*.05);n=np.gradient(p,axis=0);n=np.c_[-n[:,1],n[:,0]]/np.hypot(n[:,0],n[:,1])[:,None]
        for d in(-6,6):g.line(p+n*d,DM,1.8,a*.85,0,k)
    segs=[(R1,b-.05,j+.05),(R2,s.c(3)-.1,z+.25),(R3,ob-.25,ob+.3)]
    tip=None
    for p,u,v in segs:
        e=g.line(p,GD,4.6,a,0,E(t,u,v))
        if e is not None:tip=e
    # stops: drawn when reached, dead when left
    for (x,y),nm,u,lv,kind,lx,ly in((J,'جسر السويس',j,s.c(3)+.35,'s',J[0]+175,J[1]+78),(T10,'العاشر من رمضان',z,ob,'f',T10[0]-20,T10[1]-212),(OB,'العبور',ob,99,'f',OB[0],OB[1]+76)):
        k=E(t,u-.15,u+.4);d=E(t,lv,lv+.45);c=mix(IV,DEAD,d)
        if k<=0:continue
        ix,iy=(x,y-34);w=150 if kind=='s' else 158
        X=ix-w/2;hh=172 if kind=='s' else 160
        g.c.rectangle(X-6,iy-hh-2,w+12,hh);g.c.set_source_rgba(*BG,a*k);g.c.fill()
        (shop(g,X,iy,.68,a*(1-.35*d),k,c) if kind=='s' else factory(g,X,iy,.78,a*(1-.35*d),k,c))
        fillp(g,arc(x,y,15,0,360,40),BG,a);g.line(arc(x,y,15,-90,270,60),c,3.6,a,0,k);g.dot(x,y,6*k,c,a)
        sf=spr(nm,RP,44,LT);w2=sf[3]/4
        g.c.rectangle(lx-w2-8,ly-42,2*w2+16,58);g.c.set_source_rgba(*BG,.85*a*k);g.c.fill()
        g.text(nm,lx,ly,RP,44,c,a*k,LT)
    if tip is not None:
        q=(t*1.4)%1;g.dot(*tip,10,GD,a);g.line(arc(*tip,10+30*q,0,360,50),GD,2,a*(1-q))
def s3(s,g,t,a):       # sewing: the way he walks turns into a running seam
    a0=s.c(4);k=lambda d,l=.45:E(t,a0-.34+d*.8,a0-.34+d*.8+l);B=1010
    # head and arm
    g.line(path([(905,B),(905,640),((905,560),(870,530),(800,530)),(370,530),((300,530),(268,560),(268,620)),(268,770),(392,770),(392,700),((392,672),(410,656),(440,656)),(700,656),((736,656),(756,676),(756,712)),(756,B)]),LN,3.4,a,0,k(0,.75))
    g.line(rect(150,B,960,B+74),LN,3.2,a,0,k(.1,.6))
    w=arc(940,640,66,0,360,80);fillp(g,w,BG,a*k(.2));g.line(w,LN,3,a,0,k(.2));an=t*9
    for i in range(3):
        q=an+i*math.pi/3;g.line(seg(940+54*math.cos(q),640+54*math.sin(q),940-54*math.cos(q),640-54*math.sin(q)),DM,2,a*k(.4))
    g.line(rect(560,470,620,530),DM,2.2,a*k(.3));g.line(seg(590,470,590,440),DM,2.2,a*k(.3))
    ph=t*17;dy=52*(.5-.5*math.cos(ph))
    g.line(rect(310,770,350,820+dy*.9),LN,2.6,a*k(.25));g.line(seg(330,820+dy*.9,330,B-62+dy*1.05),IV,3.4,a*k(.25))
    g.line(np.array([(352,770),(352,B-12),(300,B-8)],float),LN,2.6,a,0,k(.3))
    # cloth sliding under, gold stitches coming out behind the needle
    g.line(seg(1000,B-4,80,B-4),IV,3.2,a,0,k(.15,.5))
    th=np.array([(590,440),(400,500),(292,560),(330,800+dy*.9),(330,B-62+dy*1.05)],float);g.line(th,GD,2.2,a*.9,0,k(.3,.4))
    n=int(max(0,(t-a0)*17/(2*math.pi))*1.0)+1;off=(ph%(2*math.pi))/(2*math.pi)*40
    G2=1140;y=B+37
    for i in range(40):
        x=330-i*40-off
        if i<=n and x>150:g.line(seg(x,B-13,x-24,B-13),GD,4.6,a)
    # three more machines? no: the seam itself, seen flat below
    for d in(-26,26):g.line(seg(1000,G2+d,80,G2+d),DM,2,a,0,k(.2,.6))
    kk=E(t,a0,s.e(4)+.15);x1=lerp(1000,80,kk)
    for i in range(24):
        x=1000-i*40
        if x-24>x1:g.line(seg(x,G2,x-24,G2),GD,4.6,a)
    if kk<1:g.dot(x1,G2,9,GD,a)
def icon(g,x,y,a,k,c):factory(g,x-62,y+52,.62,a,k,c)
def s4(s,g,t,a):       # touch every cloth, ask every factory; then the good-looking ones come forward
    a0,b0,c0=s.c(5),s.c(6),s.c(7);e0,e1=s.e(5)+.1,s.e(6)+.15
    # ring path over the wall
    def ringpos(q):      # snake over the 16
        q=cl(q)*15;i=min(14,int(q));f=q-i;f=f*f*(3-2*f)
        o=[r*4+(c if r%2==0 else 3-c) for r in range(4) for c in range(4)];A,B=P4[o[i]],P4[o[i+1]];return lerp(A[0],B[0],f),lerp(A[1],B[1],f)
    o=[r*4+(c if r%2==0 else 3-c) for r in range(4) for c in range(4)]
    v1=E(t,a0-.05,e0);v2=(t-(b0-.05))/(e1-b0+.05);v1=cl((t-a0+.05)/(e0-a0+.05))
    good={2,3,5,8,13,15}
    lk=E(t,c0-.1,c0+.3)
    for rank,i in enumerate(o):
        x,y=P4[i];d1=O(t,a0-.3+rank*.018,a0+.12+rank*.018);touched=cl((v1*15-rank)*2.2+1)
        fl=cl(v2*15-rank+1) if v2>0 else 0        # flips to a factory as he asks
        bk=E(t,c0-.15+(i%4)*.05,c0+.25+(i%4)*.05)
        ga=1 if i in good else .30
        sq=abs(1-2*fl)
        if fl<.5 or bk>0:
            hi=(lk if i in good else 0);aa=a*(1-(1-ga)*lk)*(1-fl if bk==0 else 1)
            near=max(0,1-abs(v1*15-rank)) if v2<=0 else 0
            c=mix(DEAD,LN,touched);c=mix(c,IV,hi);yy=y+(1-(bk if fl>=1 else 1))*0
            if bk>0:aa=a*bk*(1-(1-ga)*lk)
            cloth(g,x,y,150*(1+.10*near+.07*hi),aa,d1,i,c,mix(mix(DM,DEAD,touched*.35),LN,hi*.55))
        if fl>0 and bk<1:icon(g,x,y,a*(1-bk),cl(fl*1.2),LN)
    act=v1 if t<b0-.12 else v2
    ra=a*(1-E(t,c0-.2,c0+.05))*O(t,a0-.1,a0+.15)
    mv=E(t,b0-.25,b0-.05);pa=ringpos(v1);pb=ringpos(v2);p=(lerp(pa[0],pb[0],mv),lerp(pa[1],pb[1],mv))
    g.line(arc(*p,104,0,360,90),GD,3.6,ra)
def s5(s,g,t,a):       # the engineer tests one: it looks fine, then it takes a load and does not come back
    a0,b0=s.c(8),s.c(9);nk=s.wd(9,2);dn=s.wd(9,3)
    y0=505;h0=300;W0=360
    pull=E(t,b0-.05,b0+.62);off=E(t,nk-.1,nk+.3)      # weight on, weight off
    st=pull*(1-.22*E(t,nk,nk+.5));h=h0+205*st
    k=E(t,a0-.25,a0+.5)
    g.line(seg(800,y0-34,280,y0-34),LN,3.4,a,0,k);g.line(seg(800,y0-20,280,y0-20),LN,2.2,a,0,k)
    for x in(380,540,700):g.line(rect(x-11,y0-34,x+11,y0+12),LN,2.6,a*k)
    col=mix(IV,DEAD,off)
    def X(u,v):return 540+u*W0/2*(1-.20*st*math.sin(math.pi*min(1,v*1.0)*.9)+.10*off*v*u*0)
    def Y(u,v):return y0+v*h+26*st*(1-u*u)*v*v
    n=9
    for i in range(n+1):
        u=-1+2*i/n;g.line(np.array([(X(u,v),Y(u,v)) for v in np.linspace(0,1,24)]),col if i in(0,n) else mix(DM,col,.45),3.2 if i in(0,n) else 1.9,a,0,E(t,a0-.2+i*.03,a0+.4+i*.03))
    for i in range(n+1):
        v=i/n;g.line(np.array([(X(u,v),Y(u,v)) for u in np.linspace(1,-1,24)]),col if i in(0,n) else mix(DM,col,.45),3.2 if i in(0,n) else 1.9,a,0,E(t,a0-.1+i*.03,a0+.5+i*.03))
    # the load
    wa=a*E(t,b0-.45,b0-.1)*(1-off);yb=Y(0,1)+26*off*3
    if wa>0:
        g.line(seg(540,yb,540,yb+38),LN,3,wa);p=np.array([(498,yb+38),(582,yb+38),(612,yb+122),(468,yb+122),(498,yb+38)],float);fillp(g,p,DM,wa*.5);g.line(p,LN,3.2,wa)
    # gold: where it started, how far it went
    q=E(t,a0+.1,a0+.7);xg=850;dash(g,seg(800,y0+h0,260,y0+h0),DEAD,1.8,a,E(t,b0-.15,b0+.35),(14,11))
    dimv(g,xg,y0,Y(1,1),a,q)
def s6(s,g,t,a):       # one question, put to every one of them, until it is the only thing there
    a0,b0=s.c(10),s.c(11);z=E(t,b0-.45,b0+.25)
    for i,(x,y) in enumerate(P4):
        q0=a0-.12+i*.085;cloth(g,x,y,150,a*(1-z)*.8,1,i,DEAD,DM)
        k=E(t,q0,q0+.3)
        if k>0:
            xx,yy=x,y+38;fa=k*(1-z) if i else k
            if i==0:continue
            g.dot(x,y,60,BG,a*(1-z)*k*.9);g.text('؟',xx,yy,'Amiri-Bold',112,IV,a*fa*(1-z)**2,sc=.6+.4*k)
    k=E(t,a0-.12,a0+.18);x,y=P4[0]
    g.dot(x,y,60,BG,a*(1-z)*k*.9);pu=1+.02*math.sin((t-b0)*5)*z
    g.text('؟',lerp(x,540,z),lerp(y+38,1040,z),'Amiri-Bold',560,mix(IV,GD,E(t,b0-.4,b0)),a*k,sc=lerp(.2,1.25,z)*pu)
def s7(s,g,t,a):       # hope goes over them one last time, then no, no, no
    a0,b0=s.c(12),s.c(13);end=s.e(13)
    for i,(x,y) in enumerate(P4):
        d=O(t,a0-.15+i*.015,a0+.25+i*.015);r=(i*7)%16;u=b0-.05+r*.042
        k=E(t,u,u+.2);w=max(0,1-abs((t-a0)*13-i)/2.2)
        c=mix(mix(LN,IV,w),DEAD,k);cloth(g,x,y,150*(1+.06*w),a*(1-.35*k),d,i,c,mix(DM,DEAD,w))
        if k>0:
            for d2 in(seg(x+66,y-66,x-66,y+66),):g.line(d2,IV,6,a,0,k)
def s8(s,g,t,a):       # what the barrel was holding: every no lets a little out
    a0,b0=s.c(14),s.c(15);hh=600;ww=450;cy=785;N0=s.wd(14,2);q=s.wd(15,4)
    staves(g,540,cy,hh,ww,a*.42,lambda j:E(t,a0-.3+j*.02,a0+.2+j*.02),1.,grain=0,col=DEAD)
    # level: a step at the no, then it keeps going down
    drop=.16*E(t,s.wd(14,1)-.05,s.wd(14,1)+.35)+.20*E(t,N0,N0+.45)+.22*E(t,b0,b0+.55)+.72*E(t,s.wd(15,2)-.05,s.end+.25)
    L=-.66+drop
    if L<.99:
        yy=np.linspace(L,1,24);hw=ww/2*prof(yy,1)-5;yp=cy+yy*hh/2;c=g.c;u=np.linspace(-1,1,50)
        wv=yp[0]+6*np.sin(u*7+t*4.2)*(1-u**4)
        c.new_path();c.move_to(540-hw[0],yp[0])
        for p,v in zip(540+u*hw[0],wv):c.line_to(p,v)
        for p,v in zip(540+hw,yp):c.line_to(p,v)
        for v in np.linspace(1,-1,30):c.line_to(540+v*hw[-1],yp[-1]+RYK*hh*bow(v))
        for p,v in zip((540-hw)[::-1],yp[::-1]):c.line_to(p,v)
        c.close_path();c.set_source_rgba(*GD,.24*a);c.fill();g.line(np.c_[540+u*hw[0],wv],GD,4.4,a)
        # marks left where it used to stand
        for lv,tm in((-.66,s.wd(14,1)),(-.50,N0),(-.30,b0),(-.08,s.wd(15,2))):
            k=E(t,tm,tm+.3)
            if k>0:
                w=ww/2*prof(lv,1)-8;dash(g,seg(540+w,cy+lv*hh/2,540-w,cy+lv*hh/2),DEAD,1.8,a*.9,k,(12,10));g.line(seg(806,cy+lv*hh/2,836,cy+lv*hh/2),DEAD,2.6,a*k)
        yl=cy+L*hh/2;g.line(np.array([(812,yl),(840,yl-13),(840,yl+13),(812,yl)],float),GD,3.4,a)
    k=O(t,a0-.3,a0+.15);top(g,540,cy,hh,ww,a,k);hoops(g,540,cy,hh,ww,a*.55,lambda j:k)
    g.line(seg(836,cy-hh/2,836,cy+hh/2),DEAD,2,a*.8,0,k)
    ground(g,cy+hh/2+RYK*hh+6,a,k)
EP=Ep(5,CH,[(0,1,s1),(1,4,s2),(4,5,s3),(5,8,s4),(8,10,s5),(10,12,s6),(12,14,s7),(14,16,s8)],('الحلقة الجاية','كفاية كده','بكرة، الساعة 9 بالليل'))
if __name__=='__main__':run(EP,sys.argv[1:])
