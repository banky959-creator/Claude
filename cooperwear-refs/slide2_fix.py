import cv2, numpy as np, cairosvg, io
from PIL import Image, ImageDraw, ImageFont
SRC='/tmp/claude-0/s/128471842897/scratchpad/ig/black_orig.png'
SVG='/root/.claude/projects/-home-user-Claude/5c3be8bb-c249-5c5f-b1a9-a82567aaa6ee/tool-results/mcp-Google_Drive-blob-1797114011417-tbx0fw.svg'
F='/tmp/claude-0/s/128471842897/scratchpad/fonts/'
W,H=1080,1350; s=W/832
src=np.array(Image.open(SRC).convert('RGB'))
# 1) remove baked-in sans text at source res (cleaner inpaint), then upscale
g=cv2.cvtColor(src,cv2.COLOR_RGB2GRAY)
bgm=cv2.medianBlur(g,41).astype(int)
tm=np.zeros_like(g)
band=(slice(100,206),slice(160,676))
tm[band]=((g[band].astype(int)-bgm[band])>10).astype(np.uint8)*255
tm=cv2.dilate(tm,np.ones((5,5),np.uint8),iterations=4)
bgr=cv2.cvtColor(src,cv2.COLOR_RGB2BGR)
den=cv2.bilateralFilter(bgr,9,40,9)
fillc=cv2.inpaint(den,tm,15,cv2.INPAINT_TELEA).astype(np.float32)
fillc+=np.random.default_rng(1).normal(0,3.0,fillc.shape).astype(np.float32)
clean=np.where(tm[...,None]>0,fillc,bgr.astype(np.float32)).clip(0,255).astype(np.uint8)
# 2) monogram: clone fabric texture from the left, feathered, brightness matched
x0,y0,x1,y1=558,575,640,625; dx=-95
patch=clean[y0:y1,x0+dx:x1+dx].astype(np.float32)
ring=np.ones((y1-y0+16,x1-x0+16),bool); ring[8:-8,8:-8]=False
tgt=clean[y0-8:y1+8,x0-8:x1+8].astype(np.float32)[ring].mean(0)
srcring=clean[y0-8:y1+8,x0+dx-8:x1+dx+8].astype(np.float32)[ring].mean(0)
patch=patch+(tgt-srcring)
fm=np.zeros((y1-y0,x1-x0),np.float32); fm[6:-6,6:-6]=1; fm=cv2.GaussianBlur(fm,(0,0),3)[...,None]
clean=clean.astype(np.float32); clean[y0:y1,x0:x1]=clean[y0:y1,x0:x1]*(1-fm)+patch*fm
clean=clean.clip(0,255).astype(np.uint8)
# re-grain the patched areas so they don't look smeared
noise=(np.random.default_rng(3).normal(0,2.2,clean.shape)).astype(np.float32)
mf=(cv2.GaussianBlur(tm,(0,0),3)/255.)[...,None]
clean=np.clip(clean.astype(np.float32)+noise*mf,0,255).astype(np.uint8)
clean=cv2.cvtColor(clean,cv2.COLOR_BGR2RGB)
img=np.array(Image.fromarray(clean).resize((W,H),Image.LANCZOS)).astype(np.float32)
# 3) real CW logo, tonal black embroidery with relief
svg=open(SVG,'rb').read()
def logo_mask(w):
    big=np.array(Image.open(io.BytesIO(cairosvg.svg2png(bytestring=svg,output_width=w*8))).convert('RGBA'))[...,3]
    m=cv2.resize(big,(w,big.shape[0]//8),interpolation=cv2.INTER_AREA).astype(np.float32)/255.
    return np.pad(m,4)
lw=int(round(66*s)); m=logo_mask(lw); h,w=m.shape
cx,cy=598*s,600*s; X,Y=int(cx-w/2),int(cy-h/2)
reg=img[Y:Y+h,X:X+w]
hi=np.clip(np.roll(np.roll(m,-1,0),-1,1)-m,0,1)[...,None]
sh=np.clip(np.roll(np.roll(m,2,0),2,1)-m,0,1)[...,None]
M=m[...,None]
img[Y:Y+h,X:X+w]=reg+M*12+hi*34-sh*10
base=Image.fromarray(img.clip(0,255).astype(np.uint8))
base.save('slide2_clean.jpg',quality=95)
# 4) typography matching the cover
K=3; ov=Image.new('RGBA',(W*K,H*K),(0,0,0,0)); d=ImageDraw.Draw(ov)
IVORY=(237,230,218); TRAV=(168,151,127)
def font(file,size,wght,opsz=None):
    f=ImageFont.truetype(F+file,size*K); axes=[]
    for a in f.get_variation_axes():
        n=a['name'] if isinstance(a['name'],str) else a['name'].decode()
        axes.append(opsz if (n.lower().startswith('optical') and opsz) else wght if n.lower().startswith('weight') else a['default'])
    f.set_variation_by_axes(axes); return f
def tracked(text,f,y,track,fill,cx=W/2):
    ws=[d.textlength(c,font=f) for c in text]; sp=track*f.size
    tot=sum(ws)+sp*(len(text)-1); x=cx*K-tot/2
    for c,wd in zip(text,ws): d.text((x,y*K),c,font=f,fill=fill,anchor='ls'); x+=wd+sp
    return tot/K
tw=tracked('BUILT HEAVY. WORN DAILY.',font('BodoniModa.ttf',31,500,28),182,0.30,IVORY+(255,))
sw=tracked('COOPER WEAR  ·  BLACK',font('Jost.ttf',13,420),232,0.42,TRAV+(255,))
for side in (-1,1):
    x0=W/2+side*(sw/2+22); x1=x0+side*44
    d.line([(min(x0,x1)*K,227.5*K),(max(x0,x1)*K,227.5*K)],fill=TRAV+(200,),width=K)
ov=ov.resize((W,H),Image.LANCZOS)
out=base.convert('RGBA'); out.alpha_composite(ov)
out.convert('RGB').save('/home/user/Claude/cooperwear-refs/drop01_slide2_black.jpg',quality=95)
z=out.convert('RGB').crop((X-60,Y-50,X+w+60,Y+h+50)).resize((480,int(480*(h+100)/(w+120))),Image.LANCZOS); z.save('zoom2.png')
print(tw,sw)
