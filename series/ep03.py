import sys
from lib import *
CH=[('H','زمان، كان فيه صنايعي|اسمه كوبر'),
('S','كلمة كوبر معناها'),('H','صانع البراميل'),
('S','صنايعي بياخد ألواح خشب،'),('S','يحنيها بإيده،'),('S','ويربطها بأطواق حديد…'),
('S','لحد ما تبقى برميل'),('S','ما يسرّبش،'),('S','ويعيش سنين'),
('S','ده بالظبط اللي كنت عايزه:'),('S','حاجة متجمّعة صح،'),('S','ومتربّطة صح…'),('H','وتعيش'),
('S','طب والدبليو اللي في العلامة؟'),('H','دي مش حرف عادي')]
HY=(-.74,-.40,.40,.74);RYK=.055
def prof(y,b):return 1+.20*b*(1-y*y)-.10*b
def fu(u,b):return lerp(u,math.sin(u*math.pi/2),b)
def bow(u):return math.sqrt(max(0,1-u*u))
def staves(g,cx,cy,hh,ww,a,kf,bend=1.,gap=0.,stag=0.,N=9,grain=1.,col=LN):
    """the ep02 planks: gap+stag loose, bend 0 flat -> 1 round. kf(j) draws stave j, right to left"""
    ys=np.linspace(-1,1,31);ry=RYK*hh*bend
    for i in range(N):
        off=(i-(N-1)/2)*gap;dy=stag*(26 if i%2 else -26);e=[]
        for u in(-1+2*i/N,-1+2*(i+1)/N):e.append((cx+fu(u,bend)*ww/2*prof(ys,bend)+off,cy+dy+ys*hh/2+ry*bow(fu(u,bend))))
        (L,yl),(R,yr)=e;k=kf(N-1-i)
        g.line(np.r_[np.c_[L,yl][::-1],np.c_[R,yr],[[L[-1],yl[-1]]]],col,2.4,a,0,k)
        if k>.6 and grain>0:
            for f in(.35,.68):g.line(np.c_[lerp(L,R,f),lerp(yl,yr,f)][4:-6],DM,1.4,a*grain*(k-.6)/.4)
def top(g,cx,cy,hh,ww,a,k,col=LN):       # open rim
    r=ww/2*.9;ry=RYK*hh;y=cy-hh/2;e=arc(0,0,1,0,-180,80);g.line(np.c_[cx+e[:,0]*r,y+e[:,1]*ry],col,3,a,0,k)
    e=arc(0,0,1,0,360,120);g.line(np.c_[cx+e[:,0]*(r-13),y+e[:,1]*(ry-5)],DM,2,a*k)
def band(cx,cy,hh,ww,yy,d=0.):
    r=ww/2*prof(yy,1)+3;e=arc(0,0,1,0,180,60);return np.c_[cx+e[:,0]*r,cy+(yy+d)*hh/2+e[:,1]*RYK*hh]
def hoops(g,cx,cy,hh,ww,a,qs,gold=None,wd=.06):      # iron bands fall into place, each one opaque
    for j,yy in enumerate(HY):
        q=qs(j)
        if q<=0:continue
        yp=lerp(-1.5,yy,1-(1-q)**3);p0=band(cx,cy,hh,ww,yy,yp-yy);p1=band(cx,cy,hh,ww,yy,yp-yy+wd);c=GD if j==gold else LN;A=a*cl(q*4)
        plate(g,np.r_[p0,p1[::-1]],BG,A,c,3.4 if j==gold else 2.8)
def cask(g,cx,cy,hh,ww,a,k,gold=None):
    staves(g,cx,cy,hh,ww,a,lambda j:cl(k*1.7-j*.08));top(g,cx,cy,hh,ww,a,cl(k*2-.8));hoops(g,cx,cy,hh,ww,a,lambda j:cl(k*3-1.2-j*.2),gold)
def letters(g,x,y,size,a,al,col=IV):      # COOPER, spaced; returns centre of each letter
    xs=[x+(i-2.5)*size*.80 for i in range(6)]
    for i,ch in enumerate('COOPER'):g.text(ch,xs[i],y,BM,size,col,a*al(i),N1,False)
    return xs
def s1(s,g,t,a):       # a finished barrel; the maker's name is stamped on it when he is named
    G=1140;hh=600;cy=G-hh/2-RYK*hh;ground(g,G,a,.5+.5*E(t,0,.6));cask(g,540,cy,hh,470,a,.55+.45*E(t,-.3,1.3))
    w=s.wd(0,5);q=E(t,w-.75,w-.15)     # blank label between the middle hoops
    if q>0:
        y0,y1=-.30,.36;p0=band(540,cy,hh,470,y0);p1=band(540,cy,hh,470,y1);g.c.save();plate(g,np.r_[p0,p1[::-1]],BG,a*q,BG,1);g.c.restore()
        for z in(p0,p1):g.line(z,DM,2,a,0,q)
        for p in((p0[0],p1[0]),(p0[-1],p1[-1])):g.line(np.array(p),LN,3,a)
    letters(g,540,cy+48+RYK*hh*.8,92,a,lambda i:E(t,w-.12+i*.07,w+.18+i*.07),GD)
def s2(s,g,t,a):       # one O leaves the name: a barrel seen from above, projected down to its elevation
    a0=s.c(1);m=s.wd(1,2);b0=s.c(2);k=E(t,m-.2,m+.5);S=lerp(196,136,k);y=lerp(760,546,k)
    for i,yy in enumerate((y,y-S*.70)):dash(g,seg(985,yy,95,yy),DEAD,1.5,.8*a,E(t,a0-.1+i*.1,a0+.6+i*.1))
    xs=letters(g,540,y,S,a,lambda i:E(t,a0-.12+i*.06,a0+.25+i*.06))
    R=lerp(S*.35,108,k);cx=lerp(xs[2],540,k);cy=lerp(y-S*.35,694,k);r=R-15*k;v=a*cl(k*4)
    if k>0:
        for z in(R,r):g.line(arc(cx,cy,z,-90,270),GD,3,v)
        for i in range(18):
            q=math.radians(i*20);g.line(seg(cx+r*math.cos(q),cy+r*math.sin(q),cx+R*math.cos(q),cy+R*math.sin(q)),GD,2,a*cl(k*3-2))
    by=1010;hh=290
    for z in(-1,1):dash(g,seg(cx+z*R,cy,cx+z*R,by),DEAD,1.8,a,E(t,m+.35,b0+.3))
    cask(g,540,by,hh,R*2/1.10,a,E(t,b0-.35,b0+.85))
    ground(g,by+hh/2+RYK*hh+4,a,E(t,b0-.2,b0+.6),140,940)
def s3(s,g,t,a):       # planks, the bend, the hoops; then it holds water, and keeps holding it
    a0,b0,h0,f0,w0,y0=[s.c(i) for i in(3,4,5,6,7,8)];hh=600;ww=440;cy=780
    jn=E(t,b0-.25,b0+.25);bd=E(t,b0-.02,s.e(4)+.12);full=E(t,f0-.1,f0+.7)
    # water behind the staves
    L=lerp(1.0,-.62,E(t,f0+.35,w0+.75))
    if L<.98:
        yy=np.linspace(L,1,24);hw=ww/2*prof(yy,1)-4;yp=cy+yy*hh/2;c=g.c
        c.new_path();c.move_to(540-hw[0],yp[0])
        n=40;u=np.linspace(-1,1,n);am=7*(1-.55*E(t,w0+.7,w0+1.6));wv=yp[0]+am*np.sin(u*7+t*4.2)*(1-u**4)
        for p,q in zip(540+u*hw[0],wv):c.line_to(p,q)
        for p,q in zip(540+hw,yp):c.line_to(p,q)
        for q in np.linspace(1,-1,30):c.line_to(540+q*hw[-1],yp[-1]+RYK*hh*bow(q))
        for p,q in zip((540-hw)[::-1],yp[::-1]):c.line_to(p,q)
        c.close_path();c.set_source_rgba(*LN,.17*a);c.fill();g.line(np.c_[540+u*hw[0],wv],IV,3,a)
    staves(g,540,cy,hh,ww,a*(1-.45*full),lambda j:E(t,a0-.12+j*.09,a0+.5+j*.09),bd,lerp(34,0,jn),1-jn,grain=1-full)
    if bd>.5:top(g,540,cy,hh,ww,a,E(t,b0+.5,b0+1.1))
    st=(h0-.1,s.wd(5,1)-.2,s.wd(5,1)+.15,s.wd(5,2)-.05);od=(3,0,2,1)   # bottom hoop first, gold one last
    hoops(g,540,cy,hh,ww,a,lambda j:E(t,st[od.index(j)],st[od.index(j)]+.5),1)
    G=cy+hh/2+RYK*hh+4;ground(g,G,a,E(t,f0-.2,f0+.5))
    if t>y0-.2:        # years pass along the ground, the level does not move
        n=int(12*E(t,y0-.15,s.e(8)-.1)+.001)
        for i in range(12):
            q=E(t,y0-.15+i*.085,y0+.15+i*.085);x=875-i*61;g.line(seg(x,G+38,x,G+38+26*q),LN,3,a*q)
def s4(s,g,t,a):       # barrel and hoodie: same joints, same hoop
    a0,j0,r0,v0=s.c(9),s.c(10),s.c(11),s.c(12);G=1110;hh=520;ww=350;bx=272;by=G-hh/2-RYK*hh;S=1.2;hx=752;hy=G-364*S
    k=E(t,a0-.12,a0+1.0);staves(g,bx,by,hh,ww,a,lambda j:cl(k*1.7-j*.08));top(g,bx,by,hh,ww,a,cl(k*2-.8))
    q=lambda j:E(t,a0+.35+j*.12,a0+.85+j*.12) if j<3 else E(t,r0-.15,r0+.35)
    hoops(g,bx,by,hh,ww,a,q,3)
    hood(g,hx,hy,S,a,E(t,a0+.35,a0+1.6),mark=False);ground(g,G+4,a,E(t,a0,a0+.7))
    # متجمعة: the joints light up one after another on both
    p=(t-j0+.1)/1.15
    if 0<p<1.6:
        ys=np.linspace(-1,1,31)
        for i in range(1,9):
            u=fu(-1+2*i/9,1);z=np.c_[bx+u*ww/2*prof(ys,1),by+ys*hh/2+RYK*hh*bow(u)];g.line(z,IV,4.4,a*math.exp(-((p-1+i/9)*4.2)**2))
        seam=[path([(m*98,52),((m*90,80),(m*94,120),(m*104,146))]) for m in(1,-1)]+[path([(m*104,146),((m*105,230),(m*105,290),(m*106,352))]) for m in(1,-1)]
        kk=E(t,j0-.05,j0+.8)
        for z in seam:g.line(z,IV,4,a*(1-.6*cl(p-1)),0,kk,(hx,hy,S))
    # متربّطة: the last hoop on the barrel, the ribbing on the hoodie
    d=E(t,r0+.2,r0+.9)
    if d>0:
        lo=path([(106,352),((20,356),(-60,356),(-106,352))]);up=path([(104,322),((20,326),(-60,326),(-104,322))])
        for z in(up,lo):g.line(z,GD,4,a,0,d,(hx,hy,S))
        for i in range(2,39,3):g.line(np.array([up[i],lo[i]]),GD,2,a*cl(d*40/ (i+1)-.6),0,1,(hx,hy,S))
        for m in(1,-1):
            z=np.array([(m*156,304),(m*109,311),(m*108,338),(m*158,330),(m*156,304)],float);g.line(z,GD,3.4,a,0,d,(hx,hy,S))
    e=E(t,v0-.1,v0+.75)      # وتعيش: time runs under both, unbroken
    g.line(seg(1000,G+58,lerp(1000,80,e),G+58),IV,3,a*cl(e*5))
    for i in range(16):
        x=1000-i*61.3;g.line(seg(x,G+48,x,G+68),LN,2.4,a*cl((e*16-i)))
def s5(s,g,t,a):       # the real mark; only the W is asked about
    a0,w,b0=s.c(13),s.wd(13,1),s.c(14);cy=790;W_=760;sc=W_/3326;y0=cy-810*sc
    markline(g,540,cy,W_,a,E(t,a0-.12,a0+.75),DEAD,2.6,which=range(len(MARK)-2))
    k=E(t,w-.1,w+1.0);f=E(t,b0-.1,b0+.7)
    markline(g,540,cy,W_,a,k,GD,4.2,which=(len(MARK)-2,len(MARK)-1),fill=.22*f)
    z=E(t,b0-.05,b0+.85)     # its straight edges run on past the letter
    for c in MARK[-2:]:
        for side in(np.min,np.max):
            x1,x2=[side(c[abs(c[:,1]-v)<9][:,0]) for v in(700,1150)];X=lambda v:540-W_/2+(x1+(x2-x1)*(v-700)/450)*sc
            for v,s_ in((-30,-1),(1650,1)):
                e=v+s_*620*z;dash(g,seg(X(v),y0+v*sc,X(e),y0+e*sc),LN,1.8,a*.8*cl(z*3))
EP=Ep(3,CH,[(0,1,s1),(1,3,s2),(3,9,s3),(9,13,s4),(13,15,s5)],('الحلقة الجاية','العلامة','بكرة، الساعة 9 بالليل'))
if __name__=='__main__':run(EP,sys.argv[1:])
