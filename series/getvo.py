"""python3 getvo.py NN status.json -> vo/NN.mp3 + vo/NN.json (word timings, tag words removed)
status.json = saved result of ElevenLabs creative_get_flow_run_status for this one take"""
import json,subprocess,sys
n=int(sys.argv[1]);m=json.load(open(sys.argv[2]))['media'][0]
subprocess.run(['curl','-sS','--fail','-o',f'vo/{n:02d}.mp3',m['url']],check=True)
w=[[x['start'],x['end'],x['text']] for x in m['words']];i=max([k for k,x in enumerate(w) if ']' in x[2]],default=-1)
json.dump(w[i+1:],open(f'vo/{n:02d}.json','w'),ensure_ascii=False);print(m['duration_secs'],'s',len(w)-i-1,'words')
