import cairo,cv2,numpy as np,subprocess,sys,math
from PIL import Image,ImageDraw,ImageFont
W,H,FPS,_=1080,1920,30,0
hexc=lambda s:tuple(int(s[i:i+2],16)/255 for i in(0,2,4))
BG,IV,LN,GD,DEAD,DM=map(hexc,('151515','F1EAD9','D6D0C1','B9A37E','867E70','4A4743'))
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
MARK=contours();None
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

import json,functools
RNG=np.random.default_rng(1);GR=[RNG.normal(0,1.1,(H,W,1)).astype('float32') for _ in range(6)]
def bgr(g,i):
    g.sf.flush();return (g.b[:,:,:3].astype('float32')+1.4+GR[i%6]).clip(0,255).astype('uint8')
N1=[500,11];N2=[400,30]
def dash(g,p,col,w,a,k=1.,pat=(26,7,4,7)):
    g.c.save();g.c.set_dash(list(pat));g.line(p,col,w,a,0,k);g.c.restore()
def seg(x0,y0,x1,y1):return np.array([(x0,y0),(x1,y1)],float)
def rect(x0,y0,x1,y1):return np.array([(x1,y0),(x0,y0),(x0,y1),(x1,y1),(x1,y0)],float)
def fit(s,n,size,mx=900):
    while spr(s,n,size)[3]/2>mx:size-=2
    return size
def ground(g,y,a,k,x0=80,x1=1000):
    g.line(seg(x0,y,x1,y),LN,3,a,0,k)
    for i,x in enumerate(range(int(x0),int(x1),23)):g.line(seg(x+12,y+4,x,y+18),DM,1.5,a*cl(k*3-1-i/45))
def dimv(g,x,y0,y1,a,k,txt=None,col=GD,size=54,gap=46):
    m=(y0+y1)/2
    if txt:
        g.line(seg(x,m-gap,x,y0),col,2.4,a,0,k);g.line(seg(x,m+gap,x,y1),col,2.4,a,0,k);g.text(txt,x,m+size*.33,BM,size,col,a*cl(k*2),N2,False)
    else:g.line(seg(x,y0,x,y1),col,2.4,a,0,k)
    for y in(y0,y1):g.line(seg(x-9,y+9,x+9,y-9),col,2.6,a*cl(k*3-2));g.line(seg(x-14,y,x+30,y),col,2,a*cl(k*3-2))
def dimh(g,x0,x1,y,a,k,col=GD):
    g.line(seg(x1,y,x0,y),col,2.4,a,0,k)
    for x in(x0,x1):g.line(seg(x-9,y+9,x+9,y-9),col,2.6,a*cl(k*3-2));g.line(seg(x,y-16,x,y+34),col,2,a*cl(k*3-2))
def building(g,x0,x1,top,G,a,k,cols=5,rows=7,col=LN,win=1.,w=1.):
    """approved ep01 facade, drawing itself bottom up"""
    cx=np.linspace(x0,x1,cols+1);ry=np.linspace(top+14,G,rows+1)
    for i,x in enumerate(cx):g.line(seg(x,G,x,top+14),col,3*w,a,0,cl(k*1.6-i*.06))
    for j,y in enumerate(ry[1:-1][::-1]):g.line(seg(x1,y,x0,y),col,2*w,a,0,cl(k*2-.5-j*.1))
    for d,ww in((0,3),(14,2)):g.line(seg(x1+14,top+d,x0-14,top+d),col,ww*w,a,0,cl(k*3-2))
    for r in range(rows):
        for c in range(cols):
            p=cl(k*2.4-.9-(rows-1-r)*.12-c*.03)*win
            if p<=0:continue
            m=(cx[1]-cx[0])*.165;L=cx[c]+m;R=cx[c+1]-m
            if r==rows-1 and c==cols//2:g.line(np.array([(L,ry[r+1]),(L,ry[r]+m*1.2),(R,ry[r]+m*1.2),(R,ry[r+1])]),col,2*w,a*p);g.line(seg((L+R)/2,ry[r]+m*1.2,(L+R)/2,ry[r+1]),col,1.5*w,a*p)
            else:g.line(rect(L,ry[r]+m,R,ry[r+1]-m),DM,2*w,a*p)
def axes(g,xs,y0,y1,a,k,lab=True):
    for i,x in enumerate(xs):
        q=cl(k*1.5-i*.12);dash(g,seg(x,y0,x,y1),DEAD,1.5,.8*a,q)
        if lab:g.line(arc(x,y0-24,23,90,450,60),LN,1.8,a,0,q);g.text('ABCDEFGH'[i],x,y0-15,BM,26,LN,a*q,N1,False)
def hood(g,x,y,s,a,k=1.,sag=0.,col=LN,mark=True,kind='hoodie',det=1.):
    G_=garment(round(sag,2),kind) if sag>0 else (HOOD if kind=='hoodie' else CREW)
    g.garment(G_,(x,y,s),a,k,col,det)
    if mark and sag<.05:g.img('mark',x+58*s,y+120*s,max(12,round(26*s)),col,a*cl(k*3-2))
def plate(g,p,col,a,edge=LN,w=2.4,k=1.):
    p=np.asarray(p,float)
    if a<=.004:return
    if k>.99:
        g.c.new_path();g.c.move_to(*p[0])
        for q in p[1:]:g.c.line_to(*q)
        g.c.close_path();g.c.set_source_rgba(*col,a);g.c.fill()
    g.line(np.r_[p,p[:1]],edge,w,a,0,k)
# barrel: n staves, bend 0 straight planks -> 1 bent, seen from the front
def barrel(g,cx,cy,h,w,a,k=1.,bend=1.,spread=0.,hoops=0.,gold=None,col=LN,hi=None):
    n=9;ys=np.linspace(-1,1,41)
    for i in range(n+1):
        u=-1+2*i/n;prof=1+.20*bend*(1-ys**2)-.10*bend
        f=lerp(u,math.sin(u*math.pi/2),bend)
        x=cx+f*w/2*prof+u*spread;p=np.c_[x,cy+ys*h/2]
        c=col if hi is None or i not in hi else GD
        g.line(p[::-1],c,3 if i in(0,n) else 2.2,a,0,cl(k*1.6-i*.06))
    ry=.09*h*bend
    if bend>.02:
        for sy,full in((-1,1),(1,0)):
            r=w/2*(1-.10*bend);e=arc(0,0,1,0,360 if full else 180,90);g.line(np.c_[cx+e[:,0]*r,cy+sy*h/2+e[:,1]*ry],col,3,a*bend,0,cl(k*2-1))
    else:
        for sy in(-1,1):g.line(seg(cx-w/2-spread,cy+sy*h/2,cx+w/2+spread,cy+sy*h/2),col,2.6,a,0,cl(k*2-1))
    for j,yy in enumerate((-.72,-.38,.38,.72)):
        q=cl(hoops*4-j)
        if q<=0:continue
        q=1-(1-q)**3;yp=lerp(-1.35,yy,q);pr=1+.20*(1-yy**2)-.10;r=w/2*pr
        e=arc(0,0,1,0,180,60);c=GD if gold==j else LN
        for d in(0,.055):g.line(np.c_[cx+e[:,0]*r,cy+(yp+d)*h/2+e[:,1]*ry*1.1],c,3.4,a*q)
def factory(g,x,G,s,a,k,col=LN,n=3):
    w=60*s;h=90*s;p=[(x,G),(x,G-h)]
    for i in range(n):p+=[(x+i*w,G-h-42*s),(x+(i+1)*w,G-h)]
    p+=[(x+n*w,G)];g.line(np.array(p,float),col,2.6*max(.7,s),a,0,k)
    g.line(np.array([(x+n*w+10*s,G),(x+n*w+10*s,G-190*s),(x+n*w+30*s,G-190*s),(x+n*w+30*s,G)]),col,2.4*max(.7,s),a,0,cl(k*1.4-.4))
    for i in range(n):g.line(rect(x+i*w+14*s,G-60*s,x+(i+1)*w-14*s,G-26*s),DM,1.8,a*cl(k*3-2))
def shop(g,x,G,s,a,k,col=LN):
    w,h=220*s,250*s;g.line(np.array([(x,G),(x,G-h),(x+w,G-h),(x+w,G)]),col,2.8,a,0,k)
    n=6
    for i in range(n):
        u=x+i*w/n;g.line(np.array([(u,G-h+44*s),(u,G-h+74*s),*[(u+w/n/2-math.cos(q)*w/n/2,G-h+74*s+math.sin(q)*w/n/2) for q in np.linspace(0,math.pi,12)],(u+w/n,G-h+44*s)]),col,1.9,a,0,cl(k*2-1))
    g.line(seg(x,G-h+44*s,x+w,G-h+44*s),col,2.2,a,0,cl(k*2-.6))
    for i in range(3):
        rx=x+(26+i*42)*s;g.line(rect(rx,G-130*s,rx+30*s,G-24*s),DM,2,a*cl(k*3-2))
    g.line(np.array([(x+w-62*s,G),(x+w-62*s,G-140*s),(x+w-18*s,G-140*s),(x+w-18*s,G)]),col,2,a,0,cl(k*2-1))
def swatch(g,x,y,s,a,k=1.,col=LN,edge=None):
    """pinked fabric swatch with weave"""
    n=8;h=s/2;p=[]
    for (ax,ay,bx,by) in((-h,-h,h,-h),(h,-h,h,h),(h,h,-h,h),(-h,h,-h,-h)):
        for i in range(n*2):
            f=i/(n*2);o=(s*.03 if i%2 else 0);nx,ny=(by-ay)/s,-(bx-ax)/s
            p.append((x+ax+(bx-ax)*f+nx*o,y+ay+(by-ay)*f+ny*o))
    p.append(p[0]);g.line(np.array(p),edge or col,2.2,a,0,k)
    for i in range(1,7):
        v=-h+s*i/7;g.line(seg(x-h*.86,y+v,x+h*.86,y+v),DM,1.4,a*cl(k*2-1));g.line(seg(x+v,y-h*.86,x+v,y+h*.86),DM,1.4,a*cl(k*2-1)*.6)
def drum(g,cx,cy,r,t,a,k,col=LN):
    g.line(arc(cx,cy,r,-90,270,200),col,3,a,0,k);g.line(arc(cx,cy,r+22,-90,-450,200),DM,2,a,0,k)
    for i in range(3):
        b=t*150+i*120;g.line(arc(cx,cy,r-26,b,b+58,40),DEAD,2.6,a*k)
MT=[np.hypot(*np.diff(c,axis=0).T).sum() for c in MARK]
def markline(g,cx,cy,w,a,k,col=LN,lw=3.4,which=None,colW=None,fill=0.):
    sc=w/3326;o=(cx-w/2,cy-1620*sc/2,sc);P=k*sum(l for i,l in enumerate(MT) if which is None or i in which);tip=None
    for i,c in enumerate(MARK):
        if which is not None and i not in which:continue
        q=cl(P/MT[i]);P-=MT[i];cc=colW if (colW and i>=len(MARK)-2) else col
        if fill>0:
            p=c*sc+np.array(o[:2]);g.c.new_path();g.c.move_to(*p[0])
            for z in p[1:]:g.c.line_to(*z)
            g.c.close_path();g.c.set_source_rgba(*cc,a*fill);g.c.fill()
        if q>0:
            e=g.line(c,cc,lw,a,0,q,o)
            if q<1 and tip is None:tip=e
        if P<=0:break
    return tip
def box(g,cx,cy,s,a,k,lid=0.,col=LN):
    """carton in cabinet view; lid 0 shut .. 1 open"""
    w,h,d=300*s,210*s,110*s;x0,x1=cx-w/2-d*.35,cx+w/2-d*.35;y0,y1=cy-h/2,cy+h/2;dx,dy=d*.75,-d*.55
    L=lambda p,q,ww=3:g.line(np.array(p,float),col,ww,a,0,q)
    L([(x1,y0),(x0,y0),(x0,y1),(x1,y1),(x1,y0)],cl(k*1.5));L([(x1,y1),(x1+dx,y1+dy),(x1+dx,y0+dy),(x1,y0)],cl(k*1.6-.4));L([(x0,y0),(x0+dx,y0+dy),(x1+dx,y0+dy)],cl(k*2-1))
    th=lid*2.2;f=d*.62
    for (hx,sg) in((x0,-1),(x1,1)):
        ex=hx-sg*math.cos(th)*f*1.05;ey=y0-math.sin(th)*f
        if lid>.02:L([(hx,y0),(ex,ey),(ex+dx,ey+dy),(hx+dx,y0+dy)],1,2.4)
    if lid<=.3:
        q=cl(k*3-2)*(1-lid/.3);g.line(seg((x0+x1)/2,y0,(x0+x1)/2+dx,y0+dy),col,2,a*q)
        g.line(rect((x0+x1)/2-16*s,y0,(x0+x1)/2+16*s,y0+58*s),DM,2,a*q)
    g.img('mark',(x0+x1)/2,y0+h*.62,round(84*s),col,a*cl(k*3-2));return x0,x1,y0,dx,dy
# facade = the 12 episodes; done windows filled, current one gold
def tower(g,n,x0,x1,top,G,a,k,nums=True,cur=1.,extra=0.):
    fx=np.linspace(x0,x1,4);fy=np.linspace(top,G,5);w=(x1-x0)/480
    for x in fx:g.line(seg(x,G,x,top),LN,3,a,0,k)
    for j,y in enumerate(fy[::-1]):g.line(seg(x1,y,x0,y),LN,2.4,a,0,cl(k*2-j*.2))
    g.line(seg(x1+16*w,top-14*w,x0-16*w,top-14*w),LN,3,a*(1-extra),0,cl(k*2-1))
    for m in range(1,13):
        r=3-(m-1)//3;c=2-(m-1)%3;i=16*w;q=cl(k*2.2-.8-m*.03)
        R=rect(fx[c]+i,fy[r]+i,fx[c+1]-i,fy[r+1]-i);cc=LN if m<n else GD if m==n else DM
        if m<n or m==n:
            g.c.save();g.c.rectangle(fx[c]+i,fy[r]+i,fx[c+1]-fx[c]-2*i,fy[r+1]-fy[r]-2*i);g.c.set_source_rgba(*cc,a*q*(.13 if m<n else .22*cur));g.c.fill();g.c.restore()
        g.line(R,cc,3 if m==n else 2,a*q*(1 if m!=n else max(cur,.25)))
        if nums:g.text(str(m),(fx[c]+fx[c+1])/2,(fy[r]+fy[r+1])/2+17*w,BM,max(18,int(50*w)),GD if m==n else (LN if m<n else DEAD),a*q,N1,False)
_ph={}
def photo(g,name,a,z=1.,cx=.5,cy=.5,y0=395,y1=1225,gain=1.12,focus=1.):
    """close-up melted into the charcoal, same recipe as the approved ep08 look"""
    if a<=.004:return None
    key=(name,cx,cy,y0,y1,focus,gain)
    hh=y1-y0
    if key not in _ph:
        im=Image.open(name).convert('RGB');s=1.12*W/im.width*focus;im=im.resize((round(im.width*s),round(im.height*s)),Image.LANCZOS)
        w2,h2=round(W*1.1),round(hh*1.1);X=round(cl(cx)*(im.width-w2));Y=round(cl(cy)*(im.height-h2))
        A=np.asarray(im.crop((X,Y,X+w2,Y+h2))).astype(float)/255;A=np.clip(A*gain,0,1)**.93
        b=np.array(BG);A=np.maximum(1-(1-A)*(1-b*.9),b);B=np.zeros((h2,w2,4),'uint8');B[:,:,:3]=(A[:,:,::-1]*255).clip(0,255);B[:,:,3]=255
        _ph[key]=(cairo.ImageSurface.create_for_data(B.copy(),cairo.FORMAT_RGB24,w2,h2),w2,h2)
    sf,w2,h2=_ph[key];c=g.c;c.save();c.rectangle(0,y0,W,hh);c.clip();c.push_group()
    c.translate(W/2,(y0+y1)/2);c.scale(z,z);c.translate(-w2/2,-h2/2);c.set_source_surface(sf,0,0);c.paint();c.pop_group_to_source()
    m=cairo.LinearGradient(0,y0,0,y1)
    for q,v in((0,0),(.05,.12),(.14,.75),(.2,1),(.72,1),(.84,.7),(.95,.12),(1,0)):m.add_color_stop_rgba(q,0,0,0,v*a)
    c.mask(m);c.restore()
ORD=['','الأولى','الثانية','الثالثة','الرابعة','الخامسة','السادسة','السابعة','الثامنة','التاسعة','العاشرة','الحادية عشرة','الأخيرة']
class Ep:
    def __init__(s,n,chunks,scenes,nxt,photo=False):
        s.n,s.nxt=n,nxt;s.w=json.load(open(f'vo/{n:02d}.json'))
        s.ch=[];i=0
        for kind,txt in chunks:
            m=len(txt.replace('|',' ').split());a=s.w[i][0]+.08;b=s.w[i+m-1][1]+.08
            s.ch.append([kind,txt,a,b,[q[0]+.08 for q in s.w[i:i+m]]]);i+=m
        assert i==len(s.w),(n,i,len(s.w),[q[2] for q in s.w][-6:])
        s.end=s.w[-1][1]+.08;s.card=s.end+.35;s.dur=round((s.card+2.45)*FPS)/FPS;s.scenes=scenes
    def c(s,k):return s.ch[k][2]
    def e(s,k):return s.ch[k][3]
    def wd(s,k,j):return s.ch[k][4][j]
    def frame(s,g,t):
        g.clear();out=1-E(t,s.card-.25,s.card+.1)
        for i,(k0,k1,fn) in enumerate(s.scenes):
            a=s.c(k0)-.12 if i else -1;b=(s.c(k1)-.12) if k1<len(s.ch) else s.card
            if a-.02<t<b+.3:fn(s,g,t,(O(t,a,a+.3) if i else 1)*(1-E(t,b-.02,b+.28) if k1<len(s.ch) else out))
        g.text('من البداية',540,278,'Amiri-Regular',50,IV,out);g.line(seg(505,318,575,318),LN,2,out);g.text('الحلقة '+ORD[s.n],540,372,RP,34,LN,out,LT)
        g.img('mark',540,1590,118,IV,out)
        for i,(kind,txt,a,b,ws) in enumerate(s.ch):
            nx=s.ch[i+1][2] if i+1<len(s.ch) else s.card+.2
            if kind=='S':
                b=min(max(b+.35,a+.7),nx-.02)
                if a-.1<t<b+.2:
                    k=O(t,a-.05,a+.25)*(1-E(t,b-.15,b+.02));g.text(txt,540,1330+10*(1-O(t,a-.05,a+.35)),RP,fit(txt,RP,54),IV,k,LT)
            else:
                rows=txt.split('|');vis=1-E(t,min(b+.55,nx-.02)-.2,min(b+.55,nx-.02))
                if t<a-.3 and i>0 or vis<=0:continue
                j=0
                for r,row in enumerate(rows):
                    m=len(row.split());u0=ws[j];u1=ws[j+m-1]+.25;j+=m
                    wp=1. if (i==0 and r==0) else E(t,u0-.1,max(u1,u0+.4))
                    fn='Amiri-Bold' if (r==len(rows)-1)==(kind=='H') else 'Amiri-Regular'
                    if len(rows)==1:fn='Amiri-Bold'
                    y=1262+r*128 if len(rows)>1 else 1330
                    g.text(row,540,y,fn,fit(row,fn,98),IV,vis,wipe=wp)
        a=s.card
        if t>a-.1:
            k=E(t,a,a+.8);tower(g,s.n,360,720,470,960,O(t,a-.05,a+.3),k,cur=.6+.4*math.sin((t-a)*5) if s.n<12 else 1)
            g.img('mark',540,1590,118,IV,O(t,a,a+.3))
            g.text(s.nxt[0],540,1130,RP,44,LN,E(t,a+.35,a+.75),LT);g.text(s.nxt[1],540,1262,'Amiri-Bold',fit(s.nxt[1],'Amiri-Bold',104),IV,1,wipe=E(t,a+.45,a+1.05))
            g.text(s.nxt[2],540,1375,RP,46,LN,E(t,a+.8,a+1.2),LT)
def run(ep,argv):
    g=C()
    if argv[0]=='sheet':
        ts=[float(x) for x in argv[2:]] or list(np.arange(.4,ep.dur,ep.dur/20));ims=[]
        for t in ts:ep.frame(g,t);ims.append(Image.fromarray(bgr(g,0)[:,:,::-1]).resize((324,576),Image.LANCZOS))
        n=7;sh=Image.new('RGB',(n*330,((len(ims)+n-1)//n)*582),'#555')
        for i,m in enumerate(ims):sh.paste(m,(i%n*330,i//n*582))
        sh.save(argv[1])
    elif argv[0]=='still':ep.frame(g,float(argv[2]));Image.fromarray(bgr(g,0)[:,:,::-1]).save(argv[1],quality=93)
    else:
        a,b=int(argv[2]),int(argv[3])
        p=subprocess.Popen(['ffmpeg','-v','error','-y','-f','rawvideo','-pix_fmt','bgr24','-s',f'{W}x{H}','-r',str(FPS),'-i','-','-vf','scale=out_color_matrix=bt709:out_range=tv:flags=accurate_rnd+full_chroma_int+lanczos,format=yuv420p','-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709','-color_range','tv','-c:v','libx264','-preset','veryfast','-crf','17','-maxrate','11M','-bufsize','16M',argv[1]],stdin=subprocess.PIPE)
        for i in range(a,b):ep.frame(g,i/FPS);p.stdin.write(bgr(g,i).tobytes())
        p.stdin.close();p.wait()
