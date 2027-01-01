def secs(p):
    out=[];cur=None
    for i,l in enumerate(open(p,encoding='latin1',newline='').read().split('\n')):
        s=l.split(';')[0].strip()
        if s.startswith('['): cur=[s[1:s.index(']')].lower(),i,[]]; out.append(cur)
        elif '=' in s and cur: k,v=s.split('=',1); cur[2].append((k.strip().lower(),v.strip(),i))
    return out
def g(s,k): return next((v for a,v,_ in s[2] if a==k),None)
