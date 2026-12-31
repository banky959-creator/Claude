"""python3 fixword.py out.wav : ep 5, first word. Two takes said «mahel» for the first محل.
The word is replaced by «mahal», untouched, from «محلات» (3.592-3.868 s) of the same take; then encode to vo/05.mp3."""
import sys,subprocess,numpy as np,soundfile as sf
SR=44100;o=np.frombuffer(subprocess.run(['ffmpeg','-v','error','-i','vo/05_take.mp3','-ac','1','-ar','44100','-f','f64le','-'],capture_output=True,check=True).stdout,'f8')
seg=o[int(3.592*SR):int(3.868*SR)].copy();n=int(.014*SR);c0=int(.478*SR)
c=max(range(c0-250,c0+250),key=lambda c:np.dot(seg[-n:],o[c:c+n])/np.linalg.norm(o[c:c+n]))   # join in phase, inside the l
f=int(.012*SR);seg[:f]*=np.linspace(0,1,f)**2;w=np.cos(np.linspace(0,1,n)*np.pi/2)**2
r=np.r_[seg[:-n],seg[-n:]*w+o[c:c+n]*(1-w),o[c+n:]];r=np.r_[np.zeros(len(o)-len(r)),r];sf.write(sys.argv[1],r,SR,subtype='PCM_24')
