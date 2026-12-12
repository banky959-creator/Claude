import cv2, numpy as np, cairosvg, io
from PIL import Image
SRC='/root/.claude/uploads/5c3be8bb-c249-5c5f-b1a9-a82567aaa6ee/db8fcbc0-image.jpg'
SVG='/root/.claude/projects/-home-user-Claude/5c3be8bb-c249-5c5f-b1a9-a82567aaa6ee/tool-results/mcp-Google_Drive-blob-1797114011417-tbx0fw.svg'
OUT_W,OUT_H=1080,1350; s=OUT_W/895
img=np.array(Image.open(SRC).convert('RGB').resize((OUT_W,OUT_H),Image.LANCZOS)).astype(np.float32)
# gemini monogram boxes in source px (x0,y0,x1,y1)
boxes={'black':(241,632,276,648),'white':(506,633,537,648),'blue':(770,632,802,648)}
# remove old monograms
u8=img.clip(0,255).astype(np.uint8); mask=np.zeros(u8.shape[:2],np.uint8)
for x0,y0,x1,y1 in boxes.values():
    cv2.rectangle(mask,(int((x0-3)*s),int((y0-3)*s)),(int((x1+3)*s),int((y1+3)*s)),255,-1)
clean=cv2.inpaint(cv2.cvtColor(u8,cv2.COLOR_RGB2BGR),mask,7,cv2.INPAINT_TELEA)
clean=cv2.cvtColor(clean,cv2.COLOR_BGR2RGB).astype(np.float32)
# soften inpaint patch so it blends with fabric texture
blur=cv2.GaussianBlur(clean,(0,0),1.2); m3=(cv2.GaussianBlur(mask,(0,0),2)/255.)[...,None]
clean=clean*(1-m3)+blur*m3
svg=open(SVG,'rb').read()
def logo_mask(w):
    big=np.array(Image.open(io.BytesIO(cairosvg.svg2png(bytestring=svg,output_width=w*8))).convert('RGBA'))[...,3]
    h=big.shape[0]//8
    m=cv2.resize(big,(w,h),interpolation=cv2.INTER_AREA).astype(np.float32)/255.
    return np.pad(m,3)
out=clean.copy()
for name,(x0,y0,x1,y1) in boxes.items():
    w0=int(round((x1-x0)*s*1.05)); m=logo_mask(w0); h,w=m.shape
    cx=(x0+x1)/2*s; cy=(y0+y1)/2*s; X=int(cx-w/2); Y=int(cy-h/2)
    region=out[Y:Y+h,X:X+w]
    hi=np.clip(np.roll(np.roll(m,-1,0),-1,1)-m,0,1)[...,None]   # top-left rim catches light
    sh=np.clip(np.roll(np.roll(m,1,0),1,1)-m,0,1)[...,None]     # bottom-right rim shadow
    M=m[...,None]
    if name=='black':
        r=region+M*14+hi*22-sh*4          # tonal black thread, faint sheen
    else:
        r=region*(1-0.13*M)                 # thread a shade darker than fabric
        r=r*(1-0.30*sh)+hi*(255-r)*0.35     # stitched relief
    out[Y:Y+h,X:X+w]=r
Image.fromarray(out.clip(0,255).astype(np.uint8)).save('cooperwear_crewnecks_final.jpg',quality=95)
# zoom sheet for checking
o=Image.fromarray(out.clip(0,255).astype(np.uint8))
z=[o.crop((int((x0-12)*s),int((y0-10)*s),int((x1+12)*s),int((y1+10)*s))).resize((480,300),Image.LANCZOS) for x0,y0,x1,y1 in boxes.values()]
sh_=Image.new('RGB',(1460,300),'red')
for i,c in enumerate(z): sh_.paste(c,(i*490,0))
sh_.save('zoom.png')
