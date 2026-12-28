import sys
from lib import *
CH=[('H','ليه اللبس ما بيتبنيش|زي المباني؟'),
('S','المبنى ليه أساس،'),('S','وأعمدة،'),('S','وحسابات'),
('S','واللبس؟'),('H','بيتعمل عشان يتباع…|مش عشان يعيش'),
('S','قررت أعمل قطعة'),('S','تتبني بنفس المنطق:'),('S','من الأساس،'),('S','وبالحساب'),
('S','بس أي حاجة بتتبني'),('S','محتاجة اسم يشيلها…'),
('H','والاسم جه من حرفة|عمرها ميّات السنين')]
def foot(g,x,G,w,h,a,k,col=LN):   # pad footing, drawn from the column down
    n=w*.24;g.line(np.array([(x-n,G),(x-n,G+h*.4),(x-w,G+h*.7),(x-w,G+h),(x+w,G+h),(x+w,G+h*.7),(x+n,G+h*.4),(x+n,G)],float),col,2.8,a,0,k)
def s1(s,g,t,a):       # the building's floor lines reach for the hoodie and stop short
    G=1130;x0,x1=590,930;ground(g,G,a,.6+.4*E(t,0,.5),550,1000);building(g,x0,x1,490,G,a,.5+.5*E(t,-.2,1.3))
    hood(g,285,770,1.02,a,.55+.45*E(t,-.2,1.1))
    ry=np.linspace(504,G,8)
    for i,y in enumerate(ry[2:7]):
        k=E(t,.35+i*.12,1.25+i*.12);dash(g,seg(x0-20,y,494,y),GD,2.4,a,k)
def s2(s,g,t,a):       # footings, then columns and slabs, then the numbers
    a0,b0,c0=s.wd(1,2),s.c(2),s.c(3);G=1010;xs=[240,440,640,840];sl=[520,680,840]
    ground(g,G,a,E(t,s.c(1)-.12,s.c(1)+.4))
    for i,x in enumerate(xs):
        foot(g,x,G,60,130,a,E(t,a0-.8+i*.09,a0-.05+i*.09))
        k=E(t,b0-.15+i*.07,b0+.5+i*.07)
        for d in(-14,14):g.line(seg(x+d,G,x+d,sl[0]),LN,3,a,0,k)
    for i,y in enumerate(sl[::-1]):
        k=E(t,b0+.2+i*.1,b0+.8+i*.1)
        for d in(-9,9):g.line(seg(900,y+d,180,y+d),LN,2.4,a,0,k)
    dimv(g,126,sl[0],G,a,E(t,c0-.15,c0+.5))
    for i in range(3):dimh(g,xs[i],xs[i+1],1196,a,E(t,c0+i*.12,c0+.55+i*.12))
def s3(s,g,t,a):       # on a shop rail: sold, slides away, the hanger is left empty
    a0=s.c(4);w=s.wd(5,2);RY=446;k=E(t,a0-.12,a0+.6);sc=1.3;y=606
    g.line(seg(1000,RY,80,RY),LN,3,a,0,k)
    go=E(t,w-.05,w+1.0);x=540-900*go;u=t-w-.35
    sw=.2*math.exp(-u*.7)*math.sin(u*5) if u>0 else 0
    def R(p):          # hanger swings from the rail
        q=np.asarray(p,float);c_,s_=math.cos(sw),math.sin(sw);d=q-(540,RY);return np.c_[540+d[:,0]*c_-d[:,1]*s_,RY+d[:,0]*s_+d[:,1]*c_]
    g.line(R(np.r_[arc(540,RY+4,17,20,-180,30),[(536,RY+30),(540,RY+62)]]),LN,3,a,0,k)
    em=E(t,w+.05,w+.6)
    if em>0:g.line(R([(540,RY+62),(735,RY+170),(735,RY+186),(345,RY+186),(345,RY+170),(540,RY+62)]),LN,3,a*em)
    if go<1:
        hood(g,x,y,sc,a,k,col=mix(LN,DEAD,E(t,s.c(5)-.1,s.c(5)+.6)),mark=False)
        q=E(t,s.c(5)-.25,s.c(5)+.35);an=.22*math.sin(t*4.2)*(1-.3*go)+.35*math.sin(go*math.pi)   # blank tag on the cuff
        px,py=x+165*sc,y+300*sc;c=g.c;c.save();c.translate(px,py);c.rotate(an)
        g.line(seg(0,0,0,46),GD,2,a,0,q);g.line(np.array([(0,46),(30,68),(30,150),(-30,150),(-30,68),(0,46)],float),GD,3,a,0,q);g.line(arc(0,70,6,0,360,30),GD,2,a,0,q);c.restore()
def s4(s,g,t,a):       # the piece set out like a building: axes, footings, gold numbers
    a0,b0,c0,d0=s.c(6),s.c(7),s.c(8),s.c(9);G=1092;S=1.35;xs=[308,397,683,772]
    hood(g,540,G-352*S,S,a,E(t,a0-.12,a0+1.0))
    axes(g,xs,508,G+100,a,E(t,b0-.1,b0+.8))
    ground(g,G+6,a,E(t,c0-.25,c0+.3),190,890)
    for i,x in enumerate(xs):foot(g,x,G+6,33,92,a,E(t,c0-.1+i*.08,c0+.6+i*.08))
    dimv(g,170,G-352*S-66*S,G,a,E(t,d0-.1,d0+.55));dimv(g,920,G-352*S+104*S,G,a,E(t,d0+.1,d0+.75))
    dimh(g,397,683,1226,a,E(t,d0+.2,d0+.8))
def s5(s,g,t,a):       # building and hoodie wait on an empty nameplate that has to carry them
    a0,b0=s.c(10),s.c(11);n=s.wd(11,1);up=46*E(t,s.wd(11,2)-.1,s.wd(11,2)+.6);G=930
    building(g,590,860,520-up,G-up,a,E(t,a0-.12,a0+1.0),4,6)
    hood(g,345,G-352*1.02-up,1.02,a,E(t,a0,a0+1.1))
    if t<n+.4:ground(g,G,a*(1-E(t,n-.1,n+.3)),E(t,a0-.12,a0+.5))
    k=E(t,b0-.1,b0+.7);dash(g,rect(150,G-up,930,G+190-up),LN,3,a,k,(20,12))
    if t>n-.15 and (t-n)%.7<.45:g.line(seg(540,G+52-up,540,G+138-up),GD,5,a*O(t,n-.15,n+.05))
def s6(s,g,t,a):       # old craft: loose planks come together and begin to bend
    a0=s.c(12);cl_=E(t,s.wd(12,2)-.2,s.wd(12,4)+.3);bd=.9*E(t,s.wd(12,4)-.1,s.end+.35);N=9;W_=430;hh=600;cy=800;gap=lerp(34,0,cl_)
    ys=np.linspace(-1,1,31)
    def ed(u):          # one stave edge, flat -> round
        return lerp(u,math.sin(u*math.pi/2),bd)*W_/2*(1+.20*bd*(1-ys**2)-.10*bd)
    for i in sorted(range(N),key=lambda q:q==5):   # gold stave last, on top
        off=(i-(N-1)/2)*gap;dy=(1-cl_)*(26 if i%2 else -26);cu=.03*hh*bd
        L=540+ed(-1+2*i/N)+off;R=540+ed(-1+2*(i+1)/N)+off
        end=lambda u:cu*math.sqrt(max(0,1-u*u))
        yl=cy+dy+ys*hh/2+end(-1+2*i/N);yr=cy+dy+ys*hh/2+end(-1+2*(i+1)/N)
        p=np.r_[np.c_[L,yl][::-1],np.c_[R,yr],[[L[-1],yl[-1]]]]
        j=N-1-i;k=E(t,a0-.12+j*.09,a0+.75+j*.09);g.line(p,GD if i==5 else LN,3 if i==5 else 2.4,a,0,k)
        if k>.6:        # wood grain
            for f in(.35,.68):g.line(np.c_[lerp(L,R,f),lerp(yl,yr,f)][4:-6],DM,1.4,a*(k-.6)/.4)
EP=Ep(2,CH,[(0,1,s1),(1,4,s2),(4,6,s3),(6,10,s4),(10,12,s5),(12,13,s6)],('الحلقة الجاية','كوبر','بكرة، الساعة 9 بالليل'))
if __name__=='__main__':run(EP,sys.argv[1:])
