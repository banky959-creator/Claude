import sys
from lib import *
CH=[('H','مبنى بيعيش خمسين سنة…|وهودي مات في كام غسلة'),
('S','من سنة، كنت واقف قدام هودي بايظ'),
('S','أنا مهندس معماري،'),('S','شغلي إني أصمم مباني'),('S','تفضل واقفة خمسين سنة'),
('S','كل عمود محسوب،'),('S','وكل أساس متحسب حمله'),
('S','والهودي ده؟'),('S','بعد كام غسلة…'),('S','اتمطّ، وبهت، وخلص'),
('S','ساعتها سألت نفسي سؤال واحد،'),('S','غيّر كل حاجة…'),
('H','ليه اللبس ما بيتبنيش|زي المباني؟')]
def s1(s,g,t,a):       # approved look: 50-year building beside a dead hoodie
    G=1130;ground(g,G,a,.55+.45*E(t,0,.6));building(g,150,510,500,G,a,.42+.58*E(t,-.2,1.9))
    dimv(g,96,500,G,a,E(t,.7,1.7),'50')
    x=s.wd(0,4)          # «وهودي»
    hood(g,775,742,1,a,E(t,x-.9,x+.35),sag=1,col=DEAD)
def s2(s,g,t,a):       # the ruined hoodie alone, sinking a little
    u=t-s.c(1);z=lerp(1.0,1.62,E(t,s.c(1)-.12,s.c(1)+.9));x=lerp(775,540,E(t,s.c(1)-.12,s.c(1)+.9));y=lerp(742,530,E(t,s.c(1)-.12,s.c(1)+.9))
    hood(g,x,y,z,a,1,sag=1,col=DEAD);ground(g,1130,a,1)
    w=s.wd(1,5)          # «بايظ»: gold ring finds the drooping hem
    k=E(t,w-.5,w+.2);g.line(arc(540+118*1.62,530+366*1.62,54,-90,270),GD,3,a,0,k)
def s3(s,g,t,a):       # architect: a tower draws itself, the years count up
    G=1130;a0=s.c(2);ground(g,G,a,E(t,a0-.1,a0+.5));building(g,330,750,452,G,a,E(t,a0-.1,s.e(3)),5,8)
    k=E(t,s.c(4)-.2,s.e(4));dimv(g,236,452,G,a,E(t,s.c(3)-.1,s.c(3)+.9),None)
    n=max(1,round(50*k));g.text(str(n),150,790,BM,78,GD,a*E(t,s.c(3)+.2,s.c(3)+.6),N2,False);g.text('سنة',150,850,RP,36,GD,a*E(t,s.c(3)+.2,s.c(3)+.6),LT)
def s4(s,g,t,a):       # section: columns, then footings carrying the load
    a0=s.c(5);b0=s.c(6);G=960;xs=[270,450,630,810];sl=[480,640,800,G]
    for i,x in enumerate(xs):
        k=E(t,a0-.1+i*.1,a0+.6+i*.1)
        for d in(-13,13):g.line(seg(x+d,G,x+d,480),LN,3,a,0,k)
        f=E(t,b0-.15+i*.07,b0+.4+i*.07)
        g.line(np.array([(x-13,G),(x-13,G+70),(x-62,G+104),(x-62,G+138),(x+62,G+138),(x+62,G+104),(x+13,G+70),(x+13,G)],float),LN,3,a,0,f)
        for j in range(3):   # load running down each column, gold
            q=(t-b0)*.75-j*.22-i*.04;q=q%1 if q>0 else -1
            if q>=0:
                y=lerp(500,G+60,q);v=a*math.sin(q*math.pi);g.line(seg(x,y,x,y+34),GD,4,v);g.line(np.array([(x-8,y+24),(x,y+36),(x+8,y+24)],float),GD,4,v)
    for i,y in enumerate(sl):
        k=E(t,a0+.15+i*.1,a0+.8+i*.1)
        for d in(-9,9):g.line(seg(880,y+d,200,y+d),LN,2.4,a,0,k)
    ground(g,G+18,a*.9,E(t,b0-.2,b0+.4))
def s5(s,g,t,a):       # wash after wash: stretched, faded, gone
    c7,c8=s.c(7),s.c(8);w=[s.wd(9,i) for i in range(3)]
    sg=.35*E(t,c8,s.e(8))+.65*E(t,w[0]-.1,w[0]+.55);fd=E(t,w[1]-.1,w[1]+.5);go=E(t,w[2]-.05,w[2]+.6)
    d=O(t,c8-.2,c8+.4)*(1-E(t,w[0]-.35,w[0]))
    drum(g,540,790,330,t*1.6,a*d,1)
    hood(g,540,790-150*1.5+26*sg,1.5,a*(1-.62*go),E(t,c7-.1,c7+.8),sag=sg,col=mix(LN,DEAD,fd),mark=False)
    k=E(t,w[0],w[0]+.5)*(1-go);x=540+190*1.5  # gold: how far it stretched
    dimv(g,x+40,790-150*1.5+322*1.5,790-150*1.5+322*1.5+22+58*E(t,w[0],w[0]+.7),a*(1-go),k)
def s6(s,g,t,a):       # one question: the building's grid moves onto the hoodie
    a0=s.c(10);h=s.c(12);mv=E(t,h-.5,h+.6);G=1130
    xs=np.array([lerp(p,q,mv) for p,q in zip((300,460,620,780),(361,433,647,719))])
    col=mix(LN,GD,mv);k=E(t,a0-.1,a0+.9)
    for i,x in enumerate(xs):g.line(seg(x,G,x,lerp(520,470,mv)),col,lerp(3,2.4,mv),a,0,k)
    for i,y in enumerate((520,672,824,976)):g.line(seg(780,y,300,y),LN,2.4,a*(1-mv),0,E(t,a0+.1+i*.08,a0+.9+i*.08))
    one=s.wd(10,4);al=s.c(11)          # one window lights («سؤال واحد»), then every other one
    for r in range(4):
        for c in range(3):
            me=(r,c)==(2,1);d=abs(r-2)+abs(c-1);q=E(t,one-.1,one+.35) if me else E(t,al+d*.16,al+.4+d*.16)
            v=a*q*(1-mv)
            if v>0:
                x0,y0=320+c*160,540+r*152;cc=GD if me else LN
                g.c.rectangle(x0,y0,120,112);g.c.set_source_rgba(*cc,v*(.30 if me else .12));g.c.fill();g.line(rect(x0,y0,x0+120,y0+112),cc,3 if me else 2,v)
    ground(g,G,a,k)
    hood(g,540,560,1.6,a,E(t,h-.3,h+1.2))
EP=Ep(1,CH,[(0,1,s1),(1,2,s2),(2,5,s3),(5,7,s4),(7,10,s5),(10,13,s6)],('الحلقة الجاية','الإجابة','بكرة، الساعة 9 بالليل'))
if __name__=='__main__':run(EP,sys.argv[1:])
