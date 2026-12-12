import sys
from PIL import Image
n=sys.argv[1]; ts=sys.argv[2:]
ims=[Image.open(f'out/preview_{n}_{t}.jpg').resize((360,640)) for t in ts]
s=Image.new('RGB',(367*len(ims)-7,640),'white')
for i,im in enumerate(ims): s.paste(im,(i*367,0))
s.save(f'out/sheet{n}.jpg')
