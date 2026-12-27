import subprocess, re, json
from concurrent.futures import ThreadPoolExecutor
B='https://sentinel-cogs.s3.us-west-2.amazonaws.com/'
get=lambda u:subprocess.run(['curl','-sS','-m','30',u],capture_output=True,text=True).stdout
def month(ym):
    y,m=ym; x=get(f'{B}?list-type=2&delimiter=/&prefix=sentinel-s2-l2a-cogs/10/U/FU/{y}/{m}/'); return re.findall(r'<Prefix>(sentinel-s2-l2a-cogs/10/U/FU/\d+/\d+/[^/<]+/)</Prefix>',x)
S=[]
with ThreadPoolExecutor(8) as ex:
    for r in ex.map(month,[(y,m) for y in range(2018,2027) for m in (6,7,8,9)]): S+=r
def meta(p):
    n=p.strip('/').split('/')[-1]
    try: q=json.loads(get(f'{B}{p}{n}.json'))['properties']; return (q.get('eo:cloud_cover',q.get('s2:cloud_cover')),q.get('s2:nodata_pixel_percentage'),q.get('view:sun_elevation'),n,q.get('datetime'),q.get('s2:snow_ice_percentage'),p)
    except Exception as e: return None
with ThreadPoolExecutor(12) as ex: M=[m for m in ex.map(meta,S) if m and m[0] is not None]
M=[m for m in M if (m[1] or 0)<20]; M.sort(key=lambda t:t[0]); print(len(S),len(M)); json.dump(M,open('s2list.json','w'))
for m in M[:26]: print(m[:6])
