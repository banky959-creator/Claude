import parselmouth,json,sys,numpy as np,subprocess
def an(mp3,wj,label):
    subprocess.run(['ffmpeg','-v','error','-y','-i',mp3,'-ac','1','-ar','44100','/tmp/f.wav'],check=True)
    s=parselmouth.Sound('/tmp/f.wav');F=s.to_formant_burg(0.005,5,5000,0.025,50);P=s.to_pitch(0.005,60,350);I=s.to_intensity(60,0.005)
    for a,b,t in json.load(open(wj)):
        if 'هودي' in t or 'هُودي' in t:
            out=[]
            for x in np.arange(a-.08,b+.12,.02):
                f=P.get_value_at_time(x);i=I.get_value(x)
                if f==f and i>50:out.append(f'{x-a:.2f}:{F.get_value_at_time(1,x):.0f}/{F.get_value_at_time(2,x):.0f}')
            print(label,t,f'{a:.2f}-{b:.2f}',' '.join(out))
for i in range(1,len(sys.argv),3):an(*sys.argv[i:i+3])
