import torch,json,subprocess,sys,numpy as np,soundfile as sf,urllib.request
from transformers import Wav2Vec2ForCTC,Wav2Vec2FeatureExtractor
from huggingface_hub import hf_hub_download
M='facebook/wav2vec2-lv-60-espeak-cv-ft'
v=json.load(open(hf_hub_download(M,'vocab.json')));inv={i:t for t,i in v.items()}
fe=Wav2Vec2FeatureExtractor.from_pretrained(M);m=Wav2Vec2ForCTC.from_pretrained(M).eval()
def run(f,wj,lab):
    subprocess.run(['ffmpeg','-v','error','-y','-i',f,'-ar','16000','-ac','1','/tmp/p.wav'],check=True);a,_=sf.read('/tmp/p.wav',dtype='float32')
    with torch.no_grad():P=torch.softmax(m(fe(a,sampling_rate=16000,return_tensors='pt').input_values).logits[0],-1)
    for s,e,t in json.load(open(wj)):
        if 'ودي' in t and 'ه' in t:
            i0,i1=int((s-.15)*50),int((e+.2)*50);out=[];last=None
            for k in range(max(0,i0),min(len(P),i1)):
                j=int(P[k].argmax());
                if inv[j] not in('<pad>',) and j!=last:
                    top=torch.topk(P[k],3);out.append(inv[j]+'('+' '.join(f'{inv[int(x)]}{float(y):.2f}' for y,x in zip(*top) if y>.03)+')')
                last=j
            print(lab,t,f'{s:.2f}',' '.join(out),flush=True)
for i in range(1,len(sys.argv),3):run(*sys.argv[i:i+3])
