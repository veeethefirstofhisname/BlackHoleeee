"""Which assets of the MakeHuman community the people of the game are made with, who made them and under which licence. Prints a table (markdown).
    python3 people_credits.py [words of names to look for beside the cast ...]
It takes every word out of the descriptions of the people (gp_cast.py with gp_face.py and gp_wear.py) and out of the sources of the tools (gp*.py) that is the name of an asset in one of the packs"""
import ast,glob,json,os,re,sys,zipfile
B=os.environ.get('B','/tmp/claude-0/s/952884577171/scratchpad/b3d')
packs={}
for z in sorted(glob.glob(B+'/dl/mh/*.zip')):
    with zipfile.ZipFile(z) as f:
        for n in f.namelist():
            if re.fullmatch(r'packs/[^/]+\.json',n):
                for k,v in json.loads(f.read(n)).items(): packs.setdefault(k.lower(),{**v,'pack':os.path.basename(z)[:-4],'name':k})
words=set(w.lower() for w in sys.argv[1:])
for p in sorted(glob.glob(B+'/py/gp*.py')):
    if 'before' in p: continue
    for x in ast.walk(ast.parse(open(p).read())):
        if isinstance(x,ast.Constant) and isinstance(x.value,str):
            for w in re.findall(r'[A-Za-z0-9_\-]{4,}',x.value): words.add(w.lower())
found=[packs[w] for w in sorted(words) if w in packs]
if __name__=='__main__':
    print(f'{len(packs)} assets in the packs, {len(found)} of them named in the tools'); print('| asset | made by | licence | source |\n| --- | --- | --- | --- |')
    for q in sorted(found,key=lambda q:(q.get('license',''),q['name'])): print(f"| {q['name']} | {q.get('author','')}{' after '+q['original_author'] if q.get('original_author') else ''} | {q.get('license','')} | {q.get('source','')} |")
