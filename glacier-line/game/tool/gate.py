"""a heavy program waits here for its turn: at most n of one kind at the same time, and only while there is memory for it (megabytes)"""
import os,time,random
L='/tmp/claude-0/s/952884577171/scratchpad/b3d/out/slots/'
def free():
    with open('/proc/meminfo') as f: return next(int(l.split()[1]) for l in f if l.startswith('MemAvailable'))/1024
def gate(kind,n=2,need=4500,longest=1500):
    import fcntl
    os.makedirs(L,exist_ok=True); t=time.time()
    while True:
        for i in range(n):
            f=open(L+kind+str(i),'w')
            try: fcntl.flock(f,fcntl.LOCK_EX|fcntl.LOCK_NB)
            except OSError: f.close(); continue
            if free()>need or time.time()-t>longest:
                if time.time()-t>5: print('waited %d s for a place'%(time.time()-t),flush=True)
                return f                                                                  # the place is free again when the program ends
            f.close(); break
        time.sleep(1+2*random.random())
