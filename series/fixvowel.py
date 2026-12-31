"""python3 fixvowel.py vo/05_take.mp3 out.wav (then encode to vo/05.mp3) : ep 5, first word. The take said «mahel»; it must be «mahall».
Only the vowel (0.25-0.41 s) is rebuilt: Omda's own /a/ from «لحد» in vo/03.mp3, on the pitch of this take."""
import sys,subprocess,numpy as np,pyworld as pw,soundfile as sf
def rd(f):return np.frombuffer(subprocess.run(['ffmpeg','-v','error','-i',f,'-ac','1','-ar','44100','-f','f64le','-'],capture_output=True,check=True).stdout,'f8').copy()
P=[float(v) for v in(sys.argv[3:] or (.245,.27,.38,.41,.352,.372,1.1))]
SR=44100;x=rd(sys.argv[1]);d=rd('vo/03.mp3')[int(9.8*SR):int(10.5*SR)]
n=int(1.0*SR);h=x[:n].copy()
def an(y):
    f,t=pw.harvest(y,SR,f0_floor=70,f0_ceil=320,frame_period=1.0);f=pw.stonemask(y,f,t,SR);return f,pw.cheaptrick(y,f,t,SR),pw.d4c(y,f,t,SR)
f,sp,ap=an(h);fd,sd,ad=an(d)
A,B,C,D=[int(v*1000) for v in P[:4]]      # fade in, hold, fade out
g0,g1=P[4]*1000,P[5]*1000                                        # donor frames 10.152-10.172
out=sp.copy();oa=ap.copy();e=lambda s:np.log(s[:,3:400].mean(1))
for i in range(A,D):
    k=min(1,(i-A)/(B-A),(D-i)/(D-C));k=k*k*(3-2*k);u=(i-A)/(D-A);j=int(round(g0+u*(g1-g0)))
    s=sd[j-3:j+4].mean(0);F=np.arange(len(s))*SR/2/(len(s)-1);s=np.interp(np.interp(F,[0,900,1700/P[6],3200,SR/2],[0,900,1700,3200,SR/2]),F,s);s=s*sp[i,3:400].mean()/s[3:400].mean()
    out[i]=np.exp((1-k)*np.log(sp[i])+k*np.log(s));oa[i]=(1-k)*ap[i]+k*ad[j]
on=np.where(f[A:C]>0)[0]
y=pw.synthesize(f,out,oa,SR,1.0);y0=pw.synthesize(f,sp,ap,SR,1.0)
m=min(len(y),n);w=np.interp(np.arange(m)/SR,[P[0],P[0]+.02,P[3]-.018,P[3]+.002],[0,1,1,0])
# line the rebuilt part up with the original wave, so the joins are clean
a,b=int(.385*SR),int(.45*SR);best=max(range(-330,331),key=lambda q:float(np.dot(h[a:b],y0[a+q:b+q])))
y=np.roll(y,-best)[:m];r=h[int(.29*SR):int(.37*SR)].std()/y[int(.29*SR):int(.37*SR)].std()
z=x.copy();z[:m]=h[:m]*(1-w)+y*r*w;sf.write(sys.argv[2],z,SR,subtype='PCM_24');print('shift',best,'gain',round(r,2))
