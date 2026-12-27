import cairo,cv2,numpy as np,subprocess,sys,math
from PIL import Image,ImageDraw,ImageFont
W,H,FPS,DUR=1080,1920,30,21.3
hexc=lambda s:tuple(int(s[i:i+2],16)/255 for i in(0,2,4))
BG,IV,LN,GD,DEAD,DM=map(hexc,('151515','F1EAD9','D6D0C1','B9A37E','867E70','4A4743'))
_a=[0,3.2,3.6,6.15,6.3,7.88,7.92,9.6,9.8,10.32,11.2,11.28,12.5,13.2,13.28,14.04,14.88,15.72,16.24,16.32,16.72,17.56,18.32,18.84,19.28,29.28]
_b=[0,3.3,3.6,5.72,5.85,7.3,7.4,8.62,8.8,9.4,10.25,10.3,11.6,12.05,12.13,12.9,13.7,14.5,14.9,14.98,15.4,16.1,16.75,17.3,17.75,27.75]
def V(t):   # storyboard time -> reel time for take 2
    w=float(np.interp(t,_a,_b));return w+.08 if w<14.93 else w+.38
def cl(x):return 0. if x<0 else 1. if x>1 else x
def E(t,a,b):  # ease in-out
    x=cl((t-a)/(b-a));return x*x*x*(x*(6*x-15)+10)
def O(t,a,b):
    x=cl((t-a)/(b-a));return 1-(1-x)**3
mix=lambda a,b,k:tuple(p+(q-p)*k for p,q in zip(a,b))
lerp=lambda a,b,k:a+(b-a)*k
# ---------- geometry
def path(cmds,n=40):
    out=[]
    for c in cmds:
        if len(c)==2:out.append(c)
        else:
            a=out[-1];b,e,g=c
            for t in np.linspace(0,1,n)[1:]:
                u=1-t;out.append(tuple(u**3*a[i]+3*u*u*t*b[i]+3*u*t*t*e[i]+t**3*g[i] for i in(0,1)))
    return np.array(out,float)
def mir(p):q=p.copy();q[:,0]*=-1;return q
def resamp(p,n=120):
    d=np.r_[0,np.cumsum(np.hypot(*np.diff(p,axis=0).T))];s=np.linspace(0,d[-1],n)
    return np.c_[np.interp(s,d,p[:,0]),np.interp(s,d,p[:,1])]
def garment(sag,kind='hoodie'):
    """list of (points,width,tone) ; sag 0 healthy, 1 = approved ep01 dead hoodie"""
    L=[];k=sag
    def add(p,w=3,tone=0):L.append((p,w,tone))
    if kind=='hoodie':
        for m in(1,-1):
            f=(lambda p:p) if m==1 else mir
            add(f(path([(0,-66),((40,-66),(66,-34),(62,8)),((61,24),(57,36),(52,46))])))
            add(f(path([(0,-34),((26,-34),(38,-8),(36,18)),((34,42),(16,62),(0,74))])),2.5)
        add(path([(0,-66),(0,-34)]),1.6,1)
    else:
        for m in(1,-1):
            f=(lambda p:p) if m==1 else mir
            add(f(path([(0,30),((30,30),(48,28),(52,22))])),2.2)
            add(f(path([(0,66),((34,66),(56,46),(62,28)),(52,22)])),3)
            add(f(path([(0,48),((26,48),(45,38),(52,22))])),2.4)
            for a in np.linspace(.12,.9,8):
                q=path([(0,66),((34,66),(56,46),(62,28))]);r=path([(0,48),((26,48),(45,38),(52,22))])
                i=int(a*39);add(np.array([q[i],r[i]]),1.2,1)
    for m in(1,-1):
        f=(lambda p:p) if m==1 else mir
        sl=lerp(330,352 if m==1 else 322,k);cu=lerp(-14,4 if m==1 else -4,k);hem=lerp(352,366 if m==1 else 348,k)
        nk=(52,46) if kind=='hoodie' else (62,28)
        add(f(path([nk,((92,lerp(56,58,k)),(lerp(126,128,k),lerp(64,70,k)),(142,104)),((lerp(156,160,k),170),(168+cu,250),(172+cu,sl))])))
        add(f(path([(172+cu,sl),(122+cu,sl+8),((lerp(112,120,k),250),(lerp(110,112,k),190),(104,146))])))
        add(f(path([(170+cu,sl-26),(123+cu,sl-19)])),2)
        for a in np.linspace(.15,.85,5):
            add(f(np.array([(lerp(170,123,a)+cu,lerp(sl-26,sl-19,a)),(lerp(172,122,a)+cu,lerp(sl,sl+8,a))])),1.1,1)
        add(f(path([(104,146),((lerp(105,110,k),230),(lerp(105,100,k),290),(lerp(106,112,k),hem))])))
        add(f(path([(lerp(98,104,k),lerp(52,60,k)),((90,80),(94,120),(104,146))])),1.6,1)
    hr,hl=lerp(352,366,k),lerp(352,348,k);wR=lerp(106,112,k)
    add(path([(-wR,hl),((-60,lerp(356,384,k)),(20,lerp(356,346,k)),(wR,hr))]))
    a=path([(-wR+2,hl-30),((-60,lerp(326,352,k)),(20,lerp(326,316,k)),(wR-2,hr-30))]);b=L[-1][0]
    add(a,2)
    for i in range(2,39,3):add(np.array([a[i],b[i]]),1.1,1)
    if kind=='hoodie':
        add(path([(-50,lerp(324,322,k)),(-70,262),((-62,236),(-46,222),(-40,214)),(lerp(40,44,k),lerp(214,218,k)),((lerp(46,50,k),lerp(222,230,k)),(lerp(62,66,k),lerp(236,246,k)),(lerp(70,72,k),lerp(262,270,k))),(lerp(50,54,k),lerp(324,326,k))]),2)
        for m,l in((1,lerp(142,150,k)),(-1,lerp(142,128,k))):
            for z in(0,8):add(path([(m*(12+z),66-z*.6),((m*(16+z),95),(m*(lerp(14,10,k)+z),120),(m*(15+z),l))]),2)
            add(np.array([(m*15,l),(m*23,l)],float),2)
    if k>.02:
        for p in([(-80,150),((-50,170),(-30,168),(-10,158))],[(84,184),((50,204),(30,202),(14,192))],[(-92,300),((-86,290),(-84,280),(-86,268))]):
            add(path(p),2,2)
    return L
HOOD=garment(0);CREW=garment(0,'crew')
# real logo -> outline, straight from mark.png
def contours():
    m=cv2.imread('mark.png',0);m=cv2.GaussianBlur(cv2.copyMakeBorder(m,20,20,20,20,cv2.BORDER_CONSTANT),(0,0),2)
    cs,_=cv2.findContours((m>127).astype('uint8'),cv2.RETR_LIST,cv2.CHAIN_APPROX_NONE)
    cs=[c[:,0,:].astype(float)-20 for c in cs if len(c)>200];cs.sort(key=lambda c:c[:,0].min())
    out=[]
    for c in cs:
        c=c[::4];i=np.argmin(c[:,1]+c[:,0]*.2);c=np.roll(c,-i,0);out.append(np.r_[c,c[:1]])
    return out
MARK=contours();print(len(MARK),'contours')
# ---------- text / image sprites (raqm shaping via PIL)
def font(n,s,ax=None):
    f=ImageFont.truetype(f'fonts/{n}.ttf',s)
    if ax:f.set_variation_by_axes(ax)
    return f
def toA8(a):
    h,w=a.shape;st=cairo.ImageSurface.format_stride_for_width(cairo.FORMAT_A8,w)
    b=np.zeros((h,st),'uint8');b[:,:w]=a;return cairo.ImageSurface.create_for_data(b,cairo.FORMAT_A8,w,h,st)
_c={}
def spr(s,n,size,ax=None,ar=True):
    key=(s,n,size,str(ax))
    if key not in _c:
        f=font(n,size*2,ax);k=dict(direction='rtl',language='ar') if ar else {}
        x0,y0,x1,y1=f.getbbox(s,anchor='ms',**k);p=8
        im=Image.new('L',(int(x1-x0)+2*p,int(y1-y0)+2*p));ImageDraw.Draw(im).text((p-x0,p-y0),s,font=f,fill=255,anchor='ms',**k)
        _c[key]=(toA8(np.asarray(im)),x0-p,y0-p,im.width,im.height)
    return _c[key]
_l={}
def limg(n,w):
    if (n,w) not in _l:
        m=Image.open(n+'.png').convert('L');m=m.resize((w*2,round(w*2*m.height/m.width)),Image.LANCZOS);_l[n,w]=(toA8(np.asarray(m)),m.width,m.height)
    return _l[n,w]
class C:
    def __init__(s):
        s.b=np.zeros((H,W,4),'uint8');s.sf=cairo.ImageSurface.create_for_data(s.b,cairo.FORMAT_RGB24,W,H);s.c=cairo.Context(s.sf)
        s.c.set_line_cap(cairo.LINE_CAP_ROUND);s.c.set_line_join(cairo.LINE_JOIN_ROUND)
    def clear(s):s.c.identity_matrix();s.c.reset_clip();s.c.set_source_rgb(*BG);s.c.paint()
    def line(s,p,col,w=2,a=1,k0=0.,k1=1.,tf=(0,0,1)):
        if k1<=k0:return None
        p=np.asarray(p,float)*tf[2]+np.array(tf[:2])
        if k0>0 or k1<1:
            d=np.r_[0,np.cumsum(np.hypot(*np.diff(p,axis=0).T))];A,B=k0*d[-1],k1*d[-1]
            pt=lambda q:(np.interp(q,d,p[:,0]),np.interp(q,d,p[:,1]))
            p=np.array([pt(A),*p[(d>A)&(d<B)],pt(B)])
        c=s.c;c.move_to(*p[0])
        for q in p[1:]:c.line_to(*q)
        c.set_source_rgba(*col,a);c.set_line_width(w*1.3);c.stroke();return p[-1]
    def dot(s,x,y,r,col,a=1):s.c.new_path();s.c.arc(x,y,r,0,7);s.c.set_source_rgba(*col,a);s.c.fill()
    def text(s,t,x,y,n,size,col,a=1,ax=None,ar=True,sc=1.,wipe=None):
        if a<=.004:return
        sf,ox,oy,w,h=spr(t,n,size,ax,ar);c=s.c;c.save();c.translate(x,y);c.scale(sc/2,sc/2)
        c.set_source_rgba(*col,a)
        if wipe is not None:   # reveal right -> left, soft edge
            if wipe<=0:c.restore();return
            e=ox+w-(w+160)*wipe;g=cairo.LinearGradient(e,0,e+160,0);g.add_color_stop_rgba(0,*col,0);g.add_color_stop_rgba(1,*col,a);c.set_source(g)
        c.mask_surface(sf,ox,oy);c.restore()
    def img(s,n,x,y,w,col,a=1):
        if a<=.004:return
        sf,iw,ih=limg(n,w);c=s.c;c.save();c.translate(x-w/2,y-ih/4);c.scale(.5,.5);c.set_source_rgba(*col,a);c.mask_surface(sf,0,0);c.restore()
    def garment(s,g,tf,a,p,col=LN,det=1.):
        n=len(g)
        for i,(q,w,tone) in enumerate(g):
            st=.35*i/n;k=cl((p-st)/.65);k=k*k*(3-2*k)
            c=col if tone==0 else DM;al=a if tone==0 else a*(det if tone==1 else 1)
            s.line(q,c,max(1.3,w*min(1.25,tf[2]**.35)),al,0,k,tf)
RP='ReadexPro';LT=[300,0];BM='BodoniModa'
def arc(cx,cy,r,a0,a1,n=120):
    t=np.radians(np.linspace(a0,a1,n));return np.c_[cx+r*np.cos(t),cy+r*np.sin(t)]
def sub(g,t,s,a,b,y=1330):
    k=O(t,a,a+.35)*(1-E(t,b-.18,b));g.text(s,540,y+10*(1-O(t,a,a+.45)),RP,52,IV,k,LT)
# facade for S6
FX0,FX1,FT,FB=300,780,520,1140
fcol=np.linspace(FX0,FX1,4);frow=np.linspace(FT,FB,5)
def cell(n):   # episode n(1..12): bottom floor first, right to left
    r=3-(n-1)//3;c=2-(n-1)%3;return fcol[c],frow[r],fcol[c+1],frow[r+1]
def rect(x0,y0,x1,y1):return np.array([(x1,y0),(x0,y0),(x0,y1),(x1,y1),(x1,y0)],float)
def frame(g,t):
    g.clear();L=g.line
    # ---- header
    hx=E(t,V(13.0),V(13.7));ho=1-E(t,V(15.72),V(16.02))
    if t<V(16.5):
        g.text('من البداية',540,lerp(278,400,hx),'Amiri-Regular',150,IV,ho,sc=lerp(50/150,1,hx))
        ln=cl(1-hx*4);L([(540-35*ln,318),(540+35*ln,318)],LN,2,ln)
        g.text('حكاية كوبر وير',540,372,RP,34,LN,1-E(t,V(12.9),V(13.2)),LT)
    g.img('mark',540,1590,118,IV,E(t,3.5,4.1)*(1-E(t,V(19.2),V(19.6))))
    # ---- S1 the logo that almost never got finished
    if t<4.3:
        out=E(t,3.15,3.75);w=560;sc=w/3326;ox,oy=540-w/2,620;h=1620*sc;al=1-out
        for i,(a,b) in enumerate([((110,oy),(970,oy)),((110,oy+h),(970,oy+h)),((ox,480),(ox,1040)),((ox+w,480),(ox+w,1040))]):
            L([a,b],DM,1.6,al*.9,0,.35+.65*O(t,-.1+i*.08,.8+i*.08))
        tot=sum(np.hypot(*np.diff(c,axis=0).T).sum() for c in MARK)
        x=cl((t+.25)/2.2);P=(1-(1-x)**1.7)*STOP*tot
        die=E(t,2.0,2.9);col=mix(LN,DEAD,die);tip=None
        for c in MARK:
            l=np.hypot(*np.diff(c,axis=0).T).sum();k=cl(P/l);P-=l
            if k>0:
                e=L(c,col,3.9,al*lerp(1,.8,die),0,k,(ox,oy,sc))
                if k<1:tip=e
            if P<=0:break
        if tip is None:tip=e
        # gold pen point: stops, then leaves to become the clock centre
        q=E(t,3.1,3.7);tx,ty=lerp(tip[0],540,q),lerp(tip[1],790,q)
        g.dot(tx,ty,9+2.5*math.sin(t*9)*(t>2),GD,1-E(t,3.95,4.25))
        ha=1-E(t,3.1,3.45)
        g.text('كنت هقفل كوبر وير',540,1262,'Amiri-Bold',98,IV,ha)
        g.text('قبل ما تتولد',540,1388,'Amiri-Regular',98,IV,ha,wipe=E(t,V(2.06),V(2.75)))
    # ---- S2 we're late: clock, hands sweep to nine
    a,b=3.45,V(6.15)
    if a<t<b+.5:
        al=1-E(t,b-.05,b+.4);cx,cy,r=540,790,250;p=E(t,a,a+.95)
        L(arc(cx,cy,r,-90,270,240),LN,3,al,0,p);L(arc(cx,cy,r+16,-90,-450,240),DM,1.6,al,0,p)
        for i in range(60):
            k=O(t,a+.25+i*.01,a+.55+i*.01);th=math.radians(i*6-90);big=i%5==0;r1=r-14;r2=r-(44 if big else 24)
            L([(cx+r1*math.cos(th),cy+r1*math.sin(th)),(cx+r2*math.cos(th),cy+r2*math.sin(th))],LN if big else DM,2.6 if big else 1.6,al,0,k)
        k=E(t,a+.3,b-.35);m=lerp(-3*360,0,k);hh=270+m/12;g1=O(t,a+.15,a+.6)
        for ang,ln_,w,c in((hh,140,5,LN),(m,205,3.4,GD)):
            th=math.radians(ang-90);L([(cx-22*g1*math.cos(th),cy-22*g1*math.sin(th)),(cx+ln_*g1*math.cos(th),cy+ln_*g1*math.sin(th))],c,w,al)
        g.dot(cx,cy,8,GD,al if t>3.7 else 0)
    sub(g,t,'ومعلش، اتأخرنا عليكم',V(3.62),V(6.25))
    # ---- S3 you saw these  -> S4 pull back: the year before them
    a=V(6.2)
    if a-.1<t<V(10.4):
        z=E(t,V(7.75),V(8.6));push=E(t,V(9.45),V(10.25))
        G=1080
        hs=lerp(1.32,.52,z);hxp,hyp=lerp(300,170,z),lerp(G-360*1.32,G-360*.52,z)
        zy=E(t,V(7.72),V(8.3));zx=E(t,V(7.95),V(8.6));cxp,cyp=lerp(770,170,zx),lerp(G-360*1.32,G-360*.52-275,zy)
        # push into the hoodie -> S5 blueprint position
        fs,fx,fy=1.72,540,560
        hs=lerp(hs,fs,push);hxp=lerp(hxp,fx,push);hyp=lerp(hyp,fy,push);rest=1-E(t,V(9.4),V(9.8))
        L([(70,G),(1010,G)],LN,3,rest,0,E(t,a,a+.6))
        for i,x in enumerate(range(70,1005,23)):L([(x+12,G+4),(x,G+18)],DM,1.5,rest*O(t,a+.1+i*.012,a+.4+i*.012))
        g.garment(HOOD,(hxp,hyp,hs),1 if t<V(10.35) else 0,cl((t-V(6.25))/.95),det=1)
        g.img('mark',hxp+58*hs,hyp+120*hs,max(12,round(26*hs)),LN,E(t,V(7.0),V(7.4)))
        g.garment(CREW,(cxp,cyp,lerp(1.32,.52,z)),rest,cl((t-V(6.75))/.95))
        g.img('mark',cxp+58*lerp(1.32,.52,z),cyp+120*lerp(1.32,.52,z),max(12,round(26*lerp(1.32,.52,z))),LN,rest*E(t,V(7.4),V(7.7)))
        if t>V(7.9):
            X0,X1=300,1000;xs=np.linspace(X1,X0,13)     # time runs right -> left, ending at the clothes
            for i,x in enumerate(xs):
                k=O(t,V(8.1)+i*.055,V(8.4)+i*.055);L([(x,G),(x,G-(150 if i%3==0 else 90)*k)],DM if i%3 else LN,2,rest*k)
            for i in range(12):
                k=O(t,V(8.2)+i*.055,V(8.5)+i*.055);g.text(str(i+1),(xs[i]+xs[i+1])/2,G+58,BM,29,LN,rest*k*.75,[500,11],False)
            y=800;k=E(t,V(8.2),V(9.0))
            L([(X1,y),(X0,y)],GD,2.6,rest,0,k)
            for x,kk in((X1,O(t,V(8.15),V(8.35))),(X0,O(t,V(8.9),V(9.1)))):
                L([(x-10,y+10),(x+10,y-10)],GD,2.8,rest*kk);L([(x,y-20),(x,y+44)],GD,2,rest*kk)
            g.text('سنة',650,y-42,'Amiri-Regular',110,GD,rest,wipe=E(t,V(8.5),V(8.95)))
    sub(g,t,'بس ورا الهودي والكرونيك',V(6.3),V(7.88));sub(g,t,'سنة ما شفتوهاش',V(7.92),V(9.6))
    # ---- S5 an architect drafting a hoodie for 365 days
    if V(10.35)<=t<V(13.7) or V(9.7)<t<V(13.7):
        fs,fx,fy=1.72,540,560;fo=1-E(t,V(12.95),V(13.35));mv=E(t,V(13.0),V(13.7))
        ax=[fx-180*fs*.0-300,fx-104*fs,fx+104*fs,fx+300]
        ax=[540-300,540-179,540+179,540+300]
        for i,x in enumerate(ax):      # grid axes, which later slide into the facade columns
            xx=lerp(x,fcol[i],mv);k=O(t,V(9.8)+i*.1,V(10.4)+i*.1);y0=lerp(480,FT,mv);y1=lerp(1190,FB,mv)
            if mv<=0:
                g.c.save();g.c.set_dash([26,7,4,7]);L([(xx,y0),(xx,y0+(y1-y0)*k)],DEAD,1.5,.8);g.c.restore()
            else:L([(xx,y0),(xx,y1)],mix(DEAD,LN,mv),lerp(1.5,3,mv),lerp(.8,1,mv))
            k2=O(t,V(9.8)+i*.1,V(10.1)+i*.1)*fo
            L(arc(x,456,23,90,450,60),LN,1.8,k2,0,k2);g.text('ABCD'[i],x,465,BM,26,LN,k2,[500,11],False)
        for j,yy in enumerate((fy+146*fs,fy+322*fs)):
            k=O(t,V(10.2)+j*.12,V(10.9)+j*.12);g.c.save();g.c.set_dash([26,7,4,7]);L([(150,yy),(150+780*k,yy)],DM,1.5,fo);g.c.restore()
        if t>=V(10.35):
            g.garment(HOOD,(fx,fy,fs),fo,1);g.img('mark',fx+58*fs,fy+120*fs,round(26*fs),LN,fo)
        # set square gliding along the drawing
        k=E(t,V(10.3),V(11.0));sx=lerp(1250,770,k)+lerp(0,-40,E(t,V(11.3),V(12.6)));sy=lerp(0,-70,E(t,V(11.3),V(12.6)))
        for off,w in((0,2.6),(1,1.8)):
            T=np.array([(0,0),(260,0),(0,-450),(0,0)],float)
            if off:T=np.array([(34,-34),(170,-34),(34,-270),(34,-34)],float)
            L(T,LN,w,.85*fo*O(t,V(10.3),V(10.5)),0,1,(sx,1188+sy,1))
        # days counter, gold
        k=E(t,V(11.2),V(12.75));n=int(round(365*k));ca=O(t,V(11.1),V(11.4))*fo
        g.text(str(max(n,1)),170,800,BM,86,GD,ca,[500,30],False);g.text('يوم',170,866,RP,34,GD,ca,LT)
    sub(g,t,'إيه اللي يخلّي مهندس معماري',V(9.72),V(11.24));sub(g,t,'يقضي سنة كاملة ورا هودي؟',V(11.28),V(13.15))
    # ---- S6 twelve windows, one a night  -> S7 zoom into window one
    zm=E(t,V(16.0),V(17.1))
    if t>V(13.6) and t<V(19.9):
        end=1-E(t,V(19.25),V(19.6));fade=1-E(t,V(16.3),V(16.95))
        x0,y0,x1,y1=cell(1);tw=430;s1=800/(y1-y0);S=lerp(1,s1,zm)
        wcx,wcy=(x0+x1)/2,(y0+y1)/2;tx,ty=lerp(wcx,540,zm),lerp(wcy,770,zm)
        tf=(tx-wcx*S,ty-wcy*S,S);lw=1+.4*zm
        if t>=V(13.7):
            for x in fcol:L([(x,FT),(x,FB)],LN,3*lw,fade,0,1,tf)
        for i,y in enumerate(frow[::-1]):
            k=O(t,V(13.55)+i*.1,V(14.0)+i*.1);L([(FX1,y),(FX0,y)],LN,2.4*lw,fade,0,k,tf)
        k=O(t,V(14.0),V(14.4));L([(FX1+16,FT-14),(FX0-16,FT-14)],LN,3,fade,0,k,tf)
        L([(160,FB),(920,FB)],LN,3*lw,fade,0,O(t,V(13.5),V(14.0)),tf)
        for i,x in enumerate(range(160,915,23)):L([(x+12,FB+4),(x,FB+18)],DM,1.5,fade*O(t,V(13.6),V(14.1)),0,1,tf)
        for n in range(1,13):
            a0=V(14.25)+(n-1)*.115;k=O(t,a0,a0+.3);cx0,cy0,cx1,cy1=cell(n);i=16;one=n==1
            col=GD if one else DM;aa=(end if one else fade)
            wx=lerp(0,-22,zm) if one else 0
            L(rect(cx0+i-(wx and 0),cy0+i,cx1-i,cy1-i),col,(3.2 if one else 2)*(1 if one else lw),aa*k,0,k,tf)
            g.text(str(n),((cx0+cx1)/2)*tf[2]+tf[0],((cy0+cy1)/2+17)*tf[2]+tf[1],BM,50,GD if one else LN,(1-E(t,V(16.0),V(16.4)))*k,[500,11],False,sc=tf[2])
    sub(g,t,'هنحكيها لكم من البداية',V(13.25),V(14.8));sub(g,t,'حلقة كل يوم',V(14.86),V(16.1))
    # ---- S7 the hoodie dies
    if V(16.5)<t<V(19.9):
        end=1-E(t,V(19.25),V(19.6));sg=E(t,V(18.25),V(18.95));fs=1.28
        g.garment(garment(sg),(540,770-150*fs+20*sg,fs),end*lerp(1,.85,sg),cl((t-V(16.5))/1.1),mix(LN,DEAD,E(t,V(18.0),V(18.8))),det=1)
        g.text('وأول حلقة بتبدأ',540,1262,'Amiri-Regular',92,IV,end,wipe=E(t,V(16.35),V(17.2)))
        g.text('بهودي مات',540,1392,'Amiri-Bold',104,IV,end,wipe=E(t,V(18.2),V(18.8)))
    # ---- S8 end card
    a=V(19.5)
    if t>a:
        g.img('mark',540,740,330,IV,E(t,a,a+.45));g.img('word',540,905,430,IV,E(t,a+.15,a+.6))
        L([(540+60,985),(540-60,985)],GD,2.4,1,0,E(t,a+.3,a+.8))
        g.text('من البداية',540,1120,'Amiri-Regular',118,IV,1,wipe=E(t,a+.3,a+.85))
        g.text('تابعنا عشان ما تفوتكش أول حلقة',540,1245,RP,50,IV,E(t,a+.7,a+1.1),LT)
# stop the logo half way up the first W stroke
_l_=[np.hypot(*np.diff(c,axis=0).T).sum() for c in MARK]
STOP=(sum(_l_[:-2])+_l_[-2]*.62)/sum(_l_)
RNG=np.random.default_rng(1);GR=[RNG.normal(0,1.1,(H,W,1)).astype('float32') for _ in range(6)]
def bgr(g,i):
    g.sf.flush();return (g.b[:,:,:3].astype('float32')+1.4+GR[i%6]).clip(0,255).astype('uint8')
if __name__=='__main__':
    g=C()
    if sys.argv[1]=='sheet':
        ts=[float(x) for x in sys.argv[3:]];ims=[]
        for t in ts:frame(g,t);ims.append(Image.fromarray(bgr(g,0)[:,:,::-1]).resize((432,768),Image.LANCZOS))
        n=5;sh=Image.new('RGB',(n*440,((len(ims)+n-1)//n)*776),'#555')
        for i,m in enumerate(ims):sh.paste(m,(i%n*440,i//n*776))
        sh.save(sys.argv[2])
    elif sys.argv[1]=='still':frame(g,float(sys.argv[3]));Image.fromarray(bgr(g,0)[:,:,::-1]).save(sys.argv[2])
    else:
        a,b=int(sys.argv[3]),int(sys.argv[4])
        p=subprocess.Popen(['ffmpeg','-v','error','-y','-f','rawvideo','-pix_fmt','bgr24','-s',f'{W}x{H}','-r',str(FPS),'-i','-','-vf','scale=out_color_matrix=bt709:out_range=tv:flags=accurate_rnd+full_chroma_int+lanczos,format=yuv420p','-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709','-color_range','tv','-c:v','libx264','-preset','veryfast','-crf','15',sys.argv[2]],stdin=subprocess.PIPE)
        for i in range(a,b):frame(g,i/FPS);p.stdin.write(bgr(g,i).tobytes())
        p.stdin.close();p.wait()

