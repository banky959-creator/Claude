import sys
from lib import *
from ep05 import cloth,fillp,bez,J,T10,OB,R1,R2,R3
CH=[('H','طلع مش أنا لوحدي'),
('S','صاحبي معماري زيي،'),('S','وعنده نفس المشكلة بالظبط'),
('S','ولما عرف أنا بعمل إيه،'),('S','اتحمس أكتر مني. قالّي:'),
('H','معقولة مصر كلها بمصانعها|ما فيهاش حاجة عدلة؟'),('H','لأ…|فيه'),
('S','بس محتاجين ندوّر صح'),('S','قوم'),
('S','وقمنا، ورجعنا ندوّر من الأول…'),('S','المرة دي اتنين'),
('S','وفي يوم…'),('H','مسكت|قماشة مختلفة')]
def pulse(g,x,y,r,t,a,col=GD):
    q=(t*1.4)%1;g.dot(x,y,r,col,a);g.line(arc(x,y,r+30*q,0,360,50),col,2,a*(1-q))
def flat(g,x0,x1,tp,G,nc,nr,home,lit,a,k):       # the ep06 block at night, one window that matters
    cw,rh=(x1-x0)/nc,(G-tp)/nr
    g.line(np.array([(x0,G),(x0,tp),(x1,tp),(x1,G)],float),DEAD,3,a,0,k);g.line(seg(x1+12,tp-14,x0-12,tp-14),DEAD,3,a,0,k)
    for r in range(nr):
        for c in range(nc):
            X,Y=x0+(c+.5)*cw,tp+(r+.5)*rh
            if (r,c)==home:
                R=rect(X-25,Y-31,X+25,Y+31);fillp(g,R,GD,.46*a*lit);g.line(R,mix(DM,GD,lit),lerp(2,3.6,lit),a)
            elif r==nr-1 and c==1:g.line(np.array([(X-20,G),(X-20,Y-16),(X+20,Y-16),(X+20,G)]),DEAD,2.2,a*k)
            else:g.line(rect(X-25,Y-31,X+25,Y+31),DM,2,a*k)
    return x0+(home[1]+.5)*cw,tp+(home[0]+.5)*rh
def s1(s,g,t,a):       # his lit window from last night, and across the street another one goes on
    G=1130;on=s.wd(0,1);lit=O(t,on-.03,on+.2);ground(g,G,a,1)
    A=flat(g,620,920,640,G,4,5,(1,1),1,a,1);B=flat(g,160,460,542,G,4,6,(2,2),lit,a,1)
    g.line(path([(872,470),((840,488),(840,544),(872,562)),((824,560),(810,484),(872,470))]),LN,2.6,a)
    for i,(x,y) in enumerate(((560,500),(980,610),(660,540),(540,640),(100,560),(740,470))):g.dot(x,y,2.6,LN,a*(.5+.4*math.sin(t*3+i*2)))
    for (x,y),u in((A,-.25),(B,on)):                     # light spreading off each window
        q=cl((t-u)/.8)
        if 0<q<1:g.line(rect(x-25-46*q,y-31-46*q,x+25+46*q,y+31+46*q),GD,2.4,a*(1-q))
    k=E(t,on+.12,s.e(0)+.15);g.line(seg(A[0]-25,A[1],B[0]+25,B[1]),GD,3.4,a,0,k)
def square(g,cx,y,sg,a,k):                              # 45/60 set square, the architect's tool
    P=lambda l:np.array([(cx+sg*u,y+v) for u,v in l],float)
    g.line(P([(-120,0),(-120,236),(120,236),(-120,0)]),LN,3.2,a,0,cl(k*1.4))
    g.line(P([(-80,96),(-80,196),(22,196),(-80,96)]),LN,2.4,a,0,cl(k*1.6-.5))
    for i in range(13):g.line(P([(-120+i*16,236),(-120+i*16,236-(16 if i%4==0 else 9))]),DEAD,1.8,a*cl(k*3-1.2-i*.08))
def s2(s,g,t,a):       # two architects, two set squares; then two ruined pieces, and an equals sign
    a0,z,b0,sm,ex=s.c(1),s.wd(1,2),s.c(2),s.wd(2,1),s.wd(2,3);G=1142;mv=E(t,b0-.3,b0+.3)
    y=lerp(640,448,mv)
    square(g,790,y,1,a,E(t,a0-.3,a0+.55));square(g,290,y,-1,a,E(t,z-.45,z+.35))
    for x,u in((790,a0-.15),(290,z-.5)):
        if t<b0-.05:pulse(g,x,y-52,12,t,a*O(t,u,u+.25)*(1-E(t,b0-.3,b0-.05)))
    ground(g,G,a,E(t,b0-.25,b0+.3))
    for x,u in((790,b0-.3),(290,sm-.25)):
        sg=E(t,u+.35,u+1.1);hood(g,x,G-370*.98+1,.98,a,E(t,u,u+.7),sag=max(.03,sg),col=mix(LN,DEAD,sg),mark=False)
    for i,d in enumerate((-15,15)):g.line(seg(582,965+d,498,965+d),GD,6,a,0,E(t,ex-.05+i*.12,ex+.3+i*.12))
def half(g,side,tf,a,k,col):                            # right or left half of the piece
    x=540 if side>0 else 0
    g.c.save();g.c.rectangle(x,300,540,900);g.c.clip();g.garment(HOOD,tf,a,k,col);g.c.restore()
def s3(s,g,t,a):       # my half was slow and careful; he picks up the other half and runs past it
    a0,kn,w,ex,mn,sy=s.c(3),s.wd(3,4),s.c(4),s.wd(4,1),s.wd(4,2),s.wd(4,3);tf=(540,560,1.5)
    dash(g,seg(540,425,540,1165),DEAD,1.8,a,E(t,a0-.3,a0+.2))
    half(g,1,tf,a,E(t,a0-.3,kn+.45),LN);g.img('mark',540+58*1.5,560+118*1.5,42,LN,a*E(t,kn,kn+.4))
    k=E(t,w-.15,ex+.1);half(g,-1,tf,a,k,GD)
    sp=lambda u,l=.35:E(t,u,u+l)
    # «أكتر مني»: he keeps going, past the piece itself
    for i,y in enumerate((461,716,1088)):dash(g,seg(500,y,96,y),GD,2,a*.85,sp(ex-.05+i*.07),(22,8,4,8))
    dimv(g,136,461,1088,a,sp(ex+.1),None);dimh(g,282,540,1138,a,sp(mn-.05))
    for i,(x,y) in enumerate(((96,461),(96,716),(96,1088))):g.dot(x,y,7,GD,a*sp(ex+.25+i*.07,.2))
    for i in range(3):                                  # excitement, drawn as rays off his side
        q=cl((t-mn-i*.16)/.7)
        if 0<q<1:g.line(arc(540,770,330+150*q,140,220,70),GD,3*(1-q)+.6,a*(1-q)*.8)
    u=cl((t-a0+.3)/(kn+.45-a0+.3))
    if t<w-.1:pulse(g,540,425+300*E(u,0,1),9,t,a*.9)
# ---- a country of factories, in rows
SC=[.36,.46,.6,.78,1.];GY=[560,650,765,910,1112]
FD=[(r,540+(c-(0 if r%2 else .5))*246*SC[r]-105*SC[r]) for r in range(5) for c in range(6,-7,-1) if -150<540+(c-(0 if r%2 else .5))*246*SC[r]-105*SC[r]<1060]
TG=min(range(len(FD)),key=lambda i:abs(FD[i][0]-2)*9999+abs(FD[i][1]-300))
WALK=[i for i,(r,x) in enumerate(FD) if r==3 and 40<x<900]+[i for i,(r,x) in enumerate(FD) if r==4 and 20<x<860][::-1]
def s4(s,g,t,a):       # all of them; the doubt goes over them; then one is there; then a proper search
    q0,al,no,la,fi,b0,rt=s.c(5),s.wd(5,2),s.wd(5,4),s.c(6),s.wd(6,1),s.c(7),s.wd(7,3)
    wl=cl((t-b0+.05)/(s.e(7)+.05-b0))*(len(WALK)-1) if t>b0-.3 else -9
    gr=E(t,b0-.3,b0+.25)
    for r,y in enumerate(GY):g.line(seg(1080,y,0,y),DM,1.4+.8*SC[r],a*.9,0,E(t,q0-.3+(4-r)*.12,q0+.3+(4-r)*.14))
    if gr>0:                                            # survey grid, in the same perspective
        for i in range(-7,8):
            p=seg(540+i*246,1150,540+i*246*.30,500);dash(g,p,DEAD,1.7,a*.75,gr,(20,7,4,7))
    for i,(r,x) in enumerate(FD):
        z=SC[r];u=q0-.3+(4-r)*.17+abs(x-540)/1500;k=E(t,u,u+.5)
        if k<=0:continue
        dd=E(t,no-.1+abs(x+105*z-540)/1100,no+.35+abs(x+105*z-540)/1100);c=mix(LN,DEAD,dd);aa=a*(1-.45*dd)
        if i==TG:
            v=E(t,fi-.06,fi+.22)*(1-.0*gr);c=mix(c,GD,v*(1-E(t,b0-.2,b0+.15)));aa=lerp(aa,a,v)
            if v>0 and gr<1:fillp(g,[(x,GY[r]),(x,GY[r]-90*z)]+[p for m in range(3) for p in((x+60*z*m,GY[r]-132*z),(x+60*z*(m+1),GY[r]-90*z))]+[(x+180*z,GY[r])],GD,a*.30*v*(1-gr))
        if i in WALK and wl>-1:
            n=WALK.index(i);h=cl(wl-n+1);c=mix(c,IV,h);aa=lerp(aa,a,h)
        factory(g,x,GY[r],z,aa,k,c)
    r,x=FD[TG];X,Y=x+105*SC[r],GY[r]-62
    for i in range(3):                                  # «فيه»
        q=cl((t-fi-i*.2)/.8)
        if 0<q<1:g.line(arc(X,Y,60+150*q,0,360,90),GD,3.4*(1-q)+.6,a*(1-q))
    if wl>-1:                                           # one by one, in order
        n=min(len(WALK)-2,int(wl));f=wl-n;f=f*f*(3-2*f)
        P=lambda i:(FD[i][1]+105*SC[FD[i][0]],GY[FD[i][0]]-90*SC[FD[i][0]],SC[FD[i][0]])
        A,B=P(WALK[n]),P(WALK[n+1]);cx,cy,z=(lerp(p,q,f) for p,q in zip(A,B));w,h,l=124*z,122*z,40*z;v=a*gr
        for sx in(-1,1):
            for sy in(-1,1):g.line(np.array([(cx+sx*(w-l),cy+sy*h),(cx+sx*w,cy+sy*h),(cx+sx*w,cy+sy*(h-l))],float),GD,4.6,v)
def s5(s,g,t,a):       # one word, and both of them are on their feet
    u=s.c(8);G=1085;k=O(t,u-.1,u+.16);g.line(seg(1000,G,80,G),LN,3.4,a)
    for i in range(41):g.line(seg(92+i*22,G+4,80+i*22,G+18),DM,1.5,a)
    for x,d in((890,0),(190,.07)):
        q=O(t,u+d,u+.42+d);y=G-17-430*q;g.line(seg(x,G,x,y),GD,5,a*(q>0));g.dot(x,y,17,GD,a)
    g.text('قوم',540,900,'Amiri-Bold',330,IV,a*k,sc=1.22-.22*k+.05*E(t,u+.16,u+.8))
def offs(p,d):
    n=np.gradient(p,axis=0);n=np.c_[-n[:,1],n[:,0]]/np.hypot(n[:,0],n[:,1])[:,None];return p+n*d
R4=bez([OB,(520,960),(600,800),(470,770)]);R5=bez([(470,770),(330,740),(250,640),(210,520)])
WAY=resamp(np.r_[R1,R2[1:],R3[1:],R4[1:],R5[1:]],420)
def s6(s,g,t,a):       # the same map from the first road again, but the line is two lines now
    b,fr,c0,tw=s.c(9),s.wd(9,4),s.c(10),s.wd(10,2);en=s.c(11);a0=b-.12
    z=1+.0*t;k=.02+.98*(E(t,b+.02,fr)*.55+.45*cl((t-fr)/(en-fr))) if t>b else .02
    k1=k;k2=.02+(k-.02)*1.
    rd=[[(80,900),(300,860),(560,960),(1000,880)],[(120,560),(300,700),(420,900),(470,1150)],[(700,1150),(690,960),(560,640),(520,450)],
        [(80,700),(380,640),(700,700),(1000,640)],[(930,450),(900,700),(960,900),(900,1150)],[(80,1040),(400,1120),(700,1040),(1000,1090)]]
    for i,r in enumerate(rd):
        p=bez(r);q=E(t,a0-.35+i*.04,a0+.3+i*.04)
        for d in(-6,6):g.line(offs(p,d),DM,1.8,a*.85,0,q)
    for (x,y),nm,lx,ly,at in((J,'جسر السويس',J[0]+175,J[1]+78,.19),(T10,'العاشر من رمضان',T10[0]-20,T10[1]-212,.5),(OB,'العبور',OB[0]+4,OB[1]+84,.67)):
        v=a*E(t,a0-.1,a0+.35);hi=max(0,1-abs(k-at)/.10)        # old stops, still grey; they light as the two pass
        c=mix(DEAD,IV,hi);w=150 if nm[0]=='ج' else 158;X=x-w/2;iy=y-34;hh=170
        g.c.rectangle(X-6,iy-hh-2,w+12,hh);g.c.set_source_rgba(*BG,v);g.c.fill()
        (shop(g,X,iy,.68,v*.8,1,c) if nm[0]=='ج' else factory(g,X,iy,.78,v*.8,1,c))
        w2=spr(nm,RP,40,LT)[3]/4;g.c.rectangle(lx-w2-8,ly-40,2*w2+16,56);g.c.set_source_rgba(*BG,.85*v);g.c.fill();g.text(nm,lx,ly,RP,40,c,v,LT)
    pw=1+.5*E(t,tw-.05,tw+.3)
    for d,kk in((-15,k1),(15,k2)):
        p=offs(WAY,d);e=g.line(p,GD,4.2*pw,a*E(t,a0,a0+.3),0,kk);g.dot(*e,9+2.5*(pw-1)*2,GD,a*E(t,a0,a0+.3))
        u=(t-tw)/.7
        if 0<u<1:g.line(arc(*e,12+54*u,0,360,60),GD,2.6,a*(1-u))
def s7(s,g,t,a):       # one more row of cloth going by; a hand stops on one and it is not like the rest
    a0,m0,w1,w2=s.c(11),s.c(12),s.wd(12,1),s.wd(12,2);S=196
    st=m0+.05;mv=900*(1-(1-cl((t-a0+.4)/(st-a0+.4)))**2.2);up=E(t,m0-.12,w1+.25);dm=E(t,m0,w2+.2)
    k=O(t,a0-.3,a0+.1);pick=None
    for row,y in enumerate((560,790,1020)):
        sgn=1 if row%2==0 else -1
        for i in range(-9,10):
            x=540+i*228+sgn*(mv-900)
            if row==1 and i==0:pick=x;continue
            if -130<x<1210:cloth(g,x,y,S,a*k*(1-.72*dm),1,(i*2+row*3)%6,DEAD,DM)
    # the one
    z=lerp(S,500,up);y=790+6*math.sin((t-w1)*2.4)*up;h=z/2;x=pick
    fillp(g,rect(x-h-14,y-h-14,x+h+14,y+h+14),BG,a*up)
    amp=15*E(t,w1,w1+.5)
    def W_(p):                                          # it moves like cloth, the others were flat paper
        p=np.asarray(p,float);u=(p[:,0]-x)/h;v=(p[:,1]-y)/h
        return np.c_[p[:,0]+amp*.55*np.sin(v*2.6+t*3.1),p[:,1]+amp*np.sin(u*2.9+t*3.4+v*.8)]
    n=11;pe=[]
    for (ax,ay,bx,by) in((h,-h,-h,-h),(-h,-h,-h,h),(-h,h,h,h),(h,h,h,-h)):
        for j in range(n*2):
            f=j/(n*2);o=(-z*.022 if j%2 else 0);nx,ny=(by-ay)/z,-(bx-ax)/z;pe.append((x+ax+(bx-ax)*f+nx*o,y+ay+(by-ay)*f+ny*o))
    pe.append(pe[0]);pe=W_(pe);col=mix(DEAD,LN,up)
    fillp(g,pe,GD,a*.10*E(t,w1,w2+.2))
    q=h*.88;N=14
    for i in range(N):                                  # dense, even knit: columns of small v's
        xx=x-q+2*q*(i+.5)/N;M=22;cw=q/N*.72
        for sg in(-1,1):
            for j in range(M):
                y0=y-q+2*q*j/M;g.line(W_([(xx+sg*cw,y0),(xx+sg*cw*.16,y0+2*q/M*.95)]),mix(DM,LN,.5*up),lerp(1.3,2.6,up),a*k*lerp(.35,.9,up))
    g.line(pe,col,2.6,a*k);g.line(pe,GD,5,a,0,E(t,w1-.1,w2+.35))
EP=Ep(7,CH,[(0,1,s1),(1,3,s2),(3,5,s3),(5,8,s4),(8,9,s5),(9,11,s6),(11,13,s7)],('الحلقة الجاية','لقيتها','بكرة، الساعة 9 بالليل'))
EP.ch[8][1]=' '          # «قوم» is drawn huge in the scene itself
if __name__=='__main__':run(EP,sys.argv[1:])
