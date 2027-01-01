import hashlib,os,sys,json
from concurrent.futures import ThreadPoolExecutor
R=sys.argv[1]; F=[os.path.join(a,x) for a,_,c in os.walk(R) for x in c if '_HD-Diversity_backup' not in a]
def h(p): return os.path.relpath(p,R).replace('\\','/'),hashlib.sha256(open(p,'rb').read()).hexdigest()
d=dict(ThreadPoolExecutor(16).map(h,F))
if sys.argv[2]=='save': json.dump(d,open(sys.argv[3],'w')); print('fisiere',len(d))
else:
    o=json.load(open(sys.argv[3])); print(len(o),'comparate; diferite:',sorted(k for k in set(o)|set(d) if o.get(k)!=d.get(k)))
