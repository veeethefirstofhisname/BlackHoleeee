"""a heavy program waits here for its turn: at most n of one kind at the same time, and only while there is memory for it (megabytes)"""
import os,time,random
L='/tmp/claude-0/s/952884577171/scratchpad/b3d/out/slots/'
def free():
    """megabytes that a new program may still take: what the computer has, and not more than the limit that all programs of this session share"""
    with open('/proc/meminfo') as f: a=next(int(l.split()[1]) for l in f if l.startswith('MemAvailable'))/1024
    try:
        with open('/proc/self/cgroup') as f: m='/sys/fs/cgroup/memory'+next(l.split(':',2)[2].strip() for l in f if ':memory:' in l)
        with open(m+'/memory.limit_in_bytes') as f: most=int(f.read())
        with open(m+'/memory.stat') as f: s=dict(l.split() for l in f)
        a=min(a,(most-int(s['rss'])-int(s.get('shmem',0)))/1048576)
    except (OSError,StopIteration,KeyError,ValueError): pass
    return a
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
