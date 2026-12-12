from PIL import Image, ImageDraw, ImageFont
import cairosvg, io, numpy as np
F='/tmp/claude-0/s/128471842897/scratchpad/fonts/'
SVG='/root/.claude/projects/-home-user-Claude/5c3be8bb-c249-5c5f-b1a9-a82567aaa6ee/tool-results/mcp-Google_Drive-blob-1797114011417-tbx0fw.svg'
base=Image.open('cooperwear_crewnecks_final.jpg').convert('RGB'); W,H=base.size; K=3
ov=Image.new('RGBA',(W*K,H*K),(0,0,0,0)); d=ImageDraw.Draw(ov)
IVORY=(237,230,218); TRAV=(168,151,127)
def font(file,size,wght,opsz=None):
    f=ImageFont.truetype(F+file,size*K)
    axes=[]
    for a in f.get_variation_axes():
        n=a['name'] if isinstance(a['name'],str) else a['name'].decode()
        axes.append(opsz if (n.lower().startswith('optical') and opsz) else wght if n.lower().startswith('weight') else a['default'])
    f.set_variation_by_axes(axes); return f
def tracked(text,f,y,track,fill,cx=W/2):
    ws=[d.textlength(c,font=f) for c in text]; sp=track*f.size
    total=sum(ws)+sp*(len(text)-1); x=cx*K-total/2
    for c,w in zip(text,ws):
        d.text((x,y*K),c,font=f,fill=fill,anchor='ls'); x+=w+sp
    return total/K
# top mark
svg=open(SVG,'rb').read()
lw=58; logo=Image.open(io.BytesIO(cairosvg.svg2png(bytestring=svg,output_width=lw*K))).convert('RGBA')
a=np.array(logo)[...,3]; col=Image.new('RGBA',logo.size,IVORY+(0,)); col.putalpha(Image.fromarray((a*0.92).astype('uint8')))
ov.alpha_composite(col,(int((W/2-lw/2)*K),int(52*K)))
tracked('COOPER WEAR',font('BodoniModa.ttf',13,500,11),112,0.55,IVORY+(220,))
# bottom block
tw=tracked('THE CREWNECK COLLECTION',font('BodoniModa.ttf',31,500,28),1196,0.30,IVORY+(255,))
sub='BLACK  ·  ICE WHITE  ·  BABY BLUE'
sw=tracked(sub,font('Jost.ttf',13,420),1246,0.42,TRAV+(255,))
gap=22; L=44; y=1241.5
for side in (-1,1):
    x0=W/2+side*(sw/2+gap); x1=x0+side*L
    d.line([(min(x0,x1)*K,y*K),(max(x0,x1)*K,y*K)],fill=TRAV+(200,),width=K)
ov=ov.resize((W,H),Image.LANCZOS)
out=base.convert('RGBA'); out.alpha_composite(ov); out.convert('RGB').save('cooperwear_crewneck_collection_post.jpg',quality=95)
print('ok',tw,sw)
