"""python3 cover.py NN 'title' -> out/NN-cover.jpg (safe inside the 3:4 profile crop)"""
import sys
from lib import *
def cover(n,title,out):
    g=C();g.clear();g.text('من البداية',540,430,'Amiri-Regular',84,IV);g.line(seg(490,480,590,480),LN,2.4,1)
    sf=spr(str(n),BM,420,N2,False);g.text(str(n),540,960,BM,420,GD,1,N2,False)
    rows=title.split('|')
    for i,r in enumerate(rows):g.text(r,540,1185+i*150,'Amiri-Bold',fit(r,'Amiri-Bold',124,940),IV)
    g.img('mark',540,1500,150,IV);Image.fromarray(bgr(g,0)[:,:,::-1]).save(out,quality=94)
if __name__=='__main__':cover(int(sys.argv[1]),sys.argv[2],f'out/{int(sys.argv[1]):02d}-cover.jpg')
