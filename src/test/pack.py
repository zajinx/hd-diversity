"""Face dist/HD-Diversity-<versiune>.zip din dist/HD-Diversity si cauta date personale. Versiunea se ia din prima linie din src/pkg/README.txt.
   python -X utf8 src/test/pack.py [cuvant de cautat ...]"""
import zipfile, os, re, sys, hashlib
os.chdir(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'))
v = re.match(r'HD-DIVERSITY (\S+)', open('src/pkg/README.txt', encoding='utf8').readline())[1]
P = 'dist/HD-Diversity'; Z = f'dist/HD-Diversity-{v}.zip'
assert open(P + '/README.txt', encoding='utf8').readline().split()[1] == v, 'ruleaza intai build.py'
if os.path.exists(Z): os.remove(Z)
with zipfile.ZipFile(Z, 'w', zipfile.ZIP_DEFLATED, compresslevel=9) as z:
    for a, _, c in sorted(os.walk(P)):
        for x in sorted(c): f = os.path.join(a, x).replace('\\', '/'); z.write(f, f[len('dist/'):])
z = zipfile.ZipFile(Z); assert z.testzip() is None
print(Z, len(z.namelist()), 'fisiere', os.path.getsize(Z), 'octeti, MD5', hashlib.md5(open(Z, 'rb').read()).hexdigest())
W = [re.escape(w).encode() for w in [os.environ.get('USERNAME', ''), *sys.argv[1:]] if w] + [rb'[A-Z]:.{0,3}Users[^\r\n]{0,30}']
print('date personale:', [(n, m) for n in z.namelist() for m in re.findall(rb'(?i)' + b'|'.join(W), z.read(n))])
