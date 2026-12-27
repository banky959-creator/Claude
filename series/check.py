"""python3 check.py NN -> independent transcription of vo/NN.mp3 (needs: pip install faster-whisper soundfile)"""
import sys,subprocess,soundfile as sf
from faster_whisper import WhisperModel
subprocess.run(['ffmpeg','-v','error','-y','-i',f'vo/{int(sys.argv[1]):02d}.mp3','-ar','16000','-ac','1','/tmp/c.wav'],check=True)
s,_=WhisperModel('large-v3',device='cpu',compute_type='int8').transcribe(sf.read('/tmp/c.wav',dtype='float32')[0],language='ar',beam_size=5)
print(' '.join(x.text.strip() for x in s))
