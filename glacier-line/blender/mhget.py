import subprocess,os
from concurrent.futures import ThreadPoolExecutor
D=__import__('os').path.dirname(__import__('os').path.dirname(__import__('os').path.abspath(__file__)))+'/dl/mh/'
N=['makehuman_system_assets','skins01','skins02','skins03','hair01','shirts01','pants01','suits01','skirts01','shoes01','hats01','hats02','poses02','bodyparts04']
def f(n):
    p=D+n+'.zip'
    if not os.path.exists(p) or subprocess.run(['unzip','-tq',p],capture_output=True).returncode: subprocess.run(['curl','-sS','-m','500','--retry','3','-o',p,f'https://files.makehumancommunity.org/asset_packs/{n}/{n}_cc0.zip'])
    ok=subprocess.run(['unzip','-tq',p],capture_output=True).returncode==0
    return n,ok,round(os.path.getsize(p)/1e6)
with ThreadPoolExecutor(5) as ex: print([r for r in ex.map(f,N)])
