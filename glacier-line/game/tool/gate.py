"""a heavy program waits here for its turn: at most n of one kind at the same time, and only while there is memory for it (megabytes).   python gate.py free   prints how much a new program may take;   python gate.py room 2000 [600]   waits until so much is free, at most so many seconds"""
import os,re,sys,time,random
L='/tmp/claude-0/s/952884577171/scratchpad/b3d/out/slots/'
GROWS=(('/shot.py',5000),('blender',1700),('/figure.py',1800),('voices.py',850),('crag.py',2100),('cells.py',1500),('tiles.py',1400),('cc1plus',700),('clang',450),('/test_',660),('/hull.py',1050),('/masks.py',3000),('/world_data.py',1700),('/looks.py',900),('/boxes.py',900),('/map.py',2300),('/run_game',1750))          # what the programs of this project need in the end, megabytes
SMALL=re.compile(r'/tool/st_[a-z_]+\.py|/q_(inv|dump)\.py|py/q_')
def owed():
    """megabytes that programs which have only just begun will still take"""
    s=0.; up=float(open('/proc/uptime').read().split()[0]); hz=os.sysconf('SC_CLK_TCK')
    for p in os.listdir('/proc'):
        if not p.isdigit(): continue
        try:
            with open(f'/proc/{p}/cmdline','rb') as f: c=f.read().split(b'\0')
            if len(c)<2: continue
            a=c[0].decode(errors='replace'); q=' '.join(x.decode(errors='replace') for x in c[:6]); k=next((m for w,m in GROWS if (w in a if w[0]!='/' or w=='/test_' else w in q) or (w=='voices.py' and w in q)),0) if 'shot.py' not in ' '.join(x.decode(errors='replace') for x in c[:12]) or 'blender' not in a else 4200
            if k==1700 and SMALL.search(w9:=' '.join(x.decode(errors='replace') for x in c[:9])) and 'st_look' not in w9: k=950                       # the steps of a small library
            if not k or 'bash' in a or a.endswith(('timeout','flock','nice','setsid')): continue
            with open(f'/proc/{p}/statm') as f: r=int(f.read().split()[1])*4096/1048576
            with open(f'/proc/{p}/stat') as f: q=f.read().rsplit(')',1)[1].split()
            cpu=(int(q[11])+int(q[12]))/hz; k*=(cpu<9) if k==660 else 1-.5*min(1.,max(0.,cpu-400.)/500.) if k==4200 else 1-.5*min(1.,cpu/300.); s+=max(0.,k-r)                     # whoever has worked for some minutes has taken nearly all that it needs; a picture takes its last gigabyte late
        except (OSError,IndexError,ValueError): pass
    return s
def kept():
    """megabytes that are kept for one big picture which waits for its turn (file `reserve`): otherwise the many small programs take every bit of room before it. Whoever has RESERVED in the environment does not count it"""
    try: return 0. if os.environ.get('RESERVED') or time.time()-os.path.getmtime(L+'reserve')>3600 else float(open(L+'reserve').read().split()[0])
    except (OSError,ValueError,IndexError): return 0.
def free():
    """megabytes that a new program may still take: what the computer has, and not more than the limit that all programs of this session share"""
    with open('/proc/meminfo') as f: a=next(int(l.split()[1]) for l in f if l.startswith('MemAvailable'))/1024
    try:
        with open('/proc/self/cgroup') as f: m='/sys/fs/cgroup/memory'+next(l.split(':',2)[2].strip() for l in f if ':memory:' in l)
        with open(m+'/memory.limit_in_bytes') as f: most=int(f.read())
        with open(m+'/memory.stat') as f: s=dict(l.split() for l in f)
        a=min(a,(most-int(s['rss'])-int(s.get('shmem',0)))/1048576)
    except (OSError,StopIteration,KeyError,ValueError): pass
    return a-owed()-kept()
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
if __name__=='__main__' and sys.argv[1:]==['free']: print(int(free()))
if __name__=='__main__' and sys.argv[1:2]==['room']:
    n,most=float(sys.argv[2]),float((sys.argv+['600'])[3]) if len(sys.argv)>3 else 600.; t=time.time()
    while free()<n and time.time()-t<most: time.sleep(3+2*random.random())
    if time.time()-t>8: print('waited %d s for memory'%(time.time()-t),flush=True)
