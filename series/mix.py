"""python3 mix.py NN  -> out/NN.wav : voice + looped theme, levels as approved in the intro"""
import sys,subprocess,importlib,re
n=int(sys.argv[1]);EP=importlib.import_module(f'ep{n:02d}').EP;D=EP.dur;c=EP.card
extra=getattr(EP,'music',"")   # optional extra ffmpeg filter for the bed, e.g. ep06 thins out
sh=lambda *a:subprocess.run(['ffmpeg','-v','error','-y',*a],check=True)
sh('-i',f'vo/{n:02d}.mp3','-af',f"aresample=48000,adelay=80,highpass=f=70,acompressor=threshold=-26dB:ratio=2.2:attack=12:release=160,loudnorm=I=-15.5:TP=-2:LRA=9,aresample=48000,apad=whole_dur={D}",'-t',str(D),'/tmp/v.wav')
sh('-i','music.mp3','-i','music.mp3','-filter_complex',f"[0]aresample=48000,atrim=0:18.6,asetpts=PTS-STARTPTS[a];[1]aresample=48000[b];[a][b]acrossfade=d=1.6:c1=qsin:c2=qsin,acompressor=threshold=-34dB:ratio=3:attack=30:release=500:makeup=6{',' + extra if extra else ''},volume='if(lt(t,{c-.1}),1,min(1+(t-{c-.1})*.6,1.6))':eval=frame,afade=t=in:d=0.1,afade=t=out:st={D-1.1}:d=1.05[m]",'-map','[m]','-t',str(D),'/tmp/m.wav')
sh('-i','/tmp/v.wav','-i','/tmp/m.wav','-filter_complex',"[0]asplit[v][k];[1]volume=2dB[m];[m][k]sidechaincompress=threshold=0.05:ratio=2:attack=80:release=600,volume=-9dB[md];[v]pan=stereo|c0=c0|c1=c0[vs];[vs][md]amix=inputs=2:normalize=0,volume=0.3dB,alimiter=limit=0.84:level=0[o]",'-map','[o]','-t',str(D),f'out/{n:02d}.wav')
r=subprocess.run(['ffmpeg','-hide_banner','-i',f'out/{n:02d}.wav','-af','ebur128=peak=true','-f','null','-'],capture_output=True,text=True).stderr
M=[float(x) for x in re.findall(r'M:\s*(-?[\d.]+)',r)];k=int((c+.3)*10)
print('integrated',re.findall(r'I:\s+(-?[\d.]+)',r)[-1],'peak',re.findall(r'Peak:\s+(-?[\d.]+)',r)[-1],'end-card music',max(M[k:k+15]))
