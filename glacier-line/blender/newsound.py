"""puts a newly mixed sound under a finished film without touching its pictures. args: list.json film.mp4 out.mp4"""
import sys,json,os,wave,subprocess; B=__import__('os').path.dirname(__import__('os').path.dirname(__import__('os').path.abspath(__file__)))+'/'; sys.path.insert(0,B+'py')
import numpy as np,sound
X=20; FPS=25; L=json.load(open(sys.argv[1])); t=0
for i,q in enumerate(L): q['at']=t; t+=q['n']-(X if i<len(L)-1 else 0)
y=sound.mix([dict(clip=q['clip'],f0=q['f0'],n=q['n'],t=q['at']/FPS,**{k:q[k] for k in('horn','horn_x','bell_at','strokes','bed') if k in q}) for q in L],t/FPS); print('peak',round(float(np.abs(y).max()),2),'loudness',round(float(sound.whole(y)),1)); w=wave.open(B+'out/snd/new.wav','wb'); w.setnchannels(2); w.setsampwidth(2); w.setframerate(sound.SR); w.writeframes((np.clip(y,-1,1)*32767).astype('<i2').tobytes()); w.close()
subprocess.run(['ffmpeg','-y','-loglevel','error','-i',sys.argv[2],'-i',B+'out/snd/new.wav','-map','0:v','-map','1:a','-c:v','copy','-c:a','aac','-b:a','192k','-movflags','+faststart','-shortest',sys.argv[3]],check=True)
