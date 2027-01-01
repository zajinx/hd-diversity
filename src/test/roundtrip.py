"""Instaleaza si dezinstaleaza pachetul din dist/HD-Diversity pe o copie temporara a jocului curat (HDD_GAME) si a salvarilor, fara sa porneasca jocul.
   Verifica fisierele jocului, continutul salvarilor si ca scannerul si raza tractoare standard sunt la loc in orice salvare. Cod 1 daca ceva nu e bine.
   Daca exista dist/HD-Diversity-1.1.zip, incearca si trecerile intre 1.1 si versiunea asta; daca nu, scrie SKIP.
   python -X utf8 src/test/roundtrip.py <folderul cu salvarile originale>"""
import os, re, sys, stat, time, shutil, hashlib, tempfile, zipfile, subprocess
SRC = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'); sys.path.insert(0, SRC)
from save import dec, crc
PACHET = os.path.join(SRC, '..', 'dist', 'HD-Diversity'); ZIP11 = PACHET + '-1.1.zip'
if not os.environ.get('HDD_GAME'): sys.exit('HDD_GAME nu e setat: trebuie sa fie copia curata a jocului. Nu ghicesc folderul.')
if len(sys.argv) != 2 or not os.path.isdir(sys.argv[1]): sys.exit(__doc__)
CURAT, SALVARI = os.path.abspath(os.environ['HDD_GAME']), os.path.abspath(sys.argv[1])
if not os.path.isfile(CURAT + '/EXE/Freelancer.exe') or os.path.exists(CURAT + '/_HD-Diversity_backup'): sys.exit(f'{CURAT} nu e o copie curata a jocului.')
rele = []
def ok(nume, cond, detalii=''):
    print('OK  ' if cond else 'FAIL', nume, '' if cond else detalii, flush=True)
    if not cond: rele.append(nume)
sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest().upper()
def tsv(n): r = [l.split('\t') for l in open(f'{PACHET}/setup/{n}', newline='').read().split('\r\n') if l]; return [dict(zip(r[0], x)) for x in r[1:]]
def citeste(p): return dec(open(p, 'rb').read()).decode('latin1')
def fls1(b): r = b'FLS1' + dec(b'FLS1' + b); assert dec(r) == b; return r          # cifrul e un XOR: codarea e aceeasi operatie ca decodarea, plus antetul
def scrie(p, b): open(p, 'wb').write(b)
def arbore(d): return {os.path.relpath(os.path.join(r, f), d): sha(os.path.join(r, f)) for r, _, F in os.walk(d) for f in F}
def linii(t): return re.split('\r?\n', t)
def item(l): m = re.match(r'\s*(equip|cargo)\s*=\s*([^\s,]+)', l); return (m[1], m[2]) if m else ('', '')
def diferente(a, b):             # '' = acelasi text, altfel pe scurt ce difera
    if a == b: return ''
    x, y = linii(a), linii(b); d = next((i for i, (p, q) in enumerate(zip(x, y)) if p != q), None); e = ['CRLF' if '\r\n' in t else 'LF' for t in (a, b)]
    return '; '.join(([f'sfarsit de linie {e[0]} -> {e[1]}'] if e[0] != e[1] else []) + ([f'de la linia {d + 1}: {x[d:d + 4]} -> {y[d:d + 4]}'] if d is not None else [f'{len(x)} -> {len(y)} linii'] if len(x) != len(y) else []))
def scurt(L): return ' | '.join(L[:4]) + (f' ... ({len(L)})' if len(L) > 4 else '')

VERS = open(PACHET + '/README.txt').readline().split()[1]
MAN, MOT, ART = tsv('manifest.tsv'), tsv('motoare.tsv'), {x for r in tsv('articole.tsv') for x in (r['hash'], r['nick'])}
S, T, M, H = (str(crc(n)) for n in ('ge_s_scanner_01', 'ge_s_tractor_01', 'hdd_scan_deep', 'hdd_tractor_heavy')); STD = {S: 'ge_s_scanner_01', T: 'ge_s_tractor_01'}
ALTA = '2222222222'; assert ALTA not in {x for r in MOT for x in r.values()} and {M, H} <= ART          # o nava care nu e in motoare.tsv

# ---------------------------------------------------------------- cazurile: ce se schimba intr-o salvare convertita, inainte de dezinstalare
def pune(L, vechi, nou):         # inlocuieste singura linie equip a lui vechi (nou = None: o scoate)
    i = [n for n, l in enumerate(L) if item(l) == ('equip', vechi)]; assert len(i) == 1, (vechi, i); return L[:i[0]] + ([f'equip = {nou}, , 1'] if nou else []) + L[i[0] + 1:]
def cala(L, h, n):               # linie noua in cala, dupa ultima linie equip/cargo
    i = max(n for n, l in enumerate(L) if item(l)[0]); return L[:i + 1] + [f'cargo = {h}, {n}, , , 0'] + L[i + 1:]
def motoare(L): n = next((l.split('=')[1].strip() for l in L if l.startswith('ship_archetype')), ''); return [r for r in MOT if n in (r['ship_hash'], r['ship_nick'])]       # motorul si powerplantul navei
def fara_motor(L): return [l for l in L if item(l)[1] not in {r['new_hash'] for r in MOT}]
def cu_motor_standard(L): v = {r['new_hash']: r['old_hash'] for r in MOT}; return [f'equip = {v[item(l)[1]]}, , 1' if item(l)[1] in v else l for l in L]
def alta_nava(L): return [re.sub(r'(?<==)\s*\S+', ' ' + ALTA, l) if l.startswith('ship_archetype') else l for l in L]
def majuscule(L): return [re.sub(r'^(equip|cargo)(?=\s*=)', lambda m: m[0].capitalize(), l) for l in L]
def a_doua_nava(L):              # inca o linie ship_archetype cu aceeasi valoare, la inceputul sectiunii urmatoare
    n = next(i for i, l in enumerate(L) if l.startswith('ship_archetype')); i = next(i for i in range(n, len(L)) if L[i].startswith('[')); return L[:i + 1] + [L[n]] + L[i + 1:]
CAZURI = {
    'untouched': lambda L: L,
    'swapped': lambda L: cala(pune(L, S, M), S, 1),
    'upper': lambda L: majuscule(cala(pune(L, S, M), S, 1)),          # ca swapped, cu cheile scrise Equip si Cargo
    'sold': lambda L: pune(L, S, M),
    'two_ships': lambda L: a_doua_nava(pune(L, S, M)),
    'tractor': lambda L: cala(pune(L, T, H), T, 1),
    'none': lambda L: cala(cala(pune(pune(L, S, None), T, None), S, 1), T, 1),
    'nick': lambda L: pune(L, S, STD[S]),
    'spare': lambda L: cala(L, S, 3),
    'sold_nomod': lambda L: [l for l in pune(pune(L, S, None), T, None) if item(l)[1] not in ART],
    'sold_engine': lambda L: fara_motor(pune(L, S, M)),
    'both_engines': lambda L: [x for l in L for x in ([l] + cu_motor_standard([l]) if item(l)[1] in {r['new_hash'] for r in MOT} else [l])],       # si motorul modului, si cel standard: nu trebuie dublat
    'other_ship': lambda L: alta_nava(pune(L, S, M))}
NEATINSE = {                     # nimic de facut: fisierul trebuie sa ramana exact cum era inainte de dezinstalare
    'nomod': cu_motor_standard,
    'noship': lambda L: [l for l in L if not item(l)[0] and not l.startswith('ship_archetype')]}
def asteptat(caz, L):            # liniile (fara cele goale) pe care trebuie sa le aiba salvarea la sfarsit, pornind de la cea originala
    if caz == 'nick': L = pune(L, S, STD[S])
    if caz == 'two_ships': L = a_doua_nava(L)
    if caz == 'other_ship': L = [l for l in alta_nava(L) if item(l)[1] not in {r['old_hash'] for r in MOT}]         # nava necunoscuta: nu se stie ce motor avea
    return sorted(l for l in L if l.strip())
def numar_motoare(orig, L): return {r['old_nick']: sum(item(l) in (('equip', r['old_hash']), ('equip', r['old_nick'])) for l in L) for r in motoare(linii(orig))}
def verifica(nume, caz, orig, t):
    if caz == 'upper': t = re.sub(r'(?m)^(Equip|Cargo)(?=\s*=)', lambda m: m[0].lower(), t)      # acelasi rezultat ca la swapped, in afara de scrierea cheilor
    L = linii(t); E = [(i, item(l)) for i, l in enumerate(L) if item(l)[0]]; g = []; m = numar_motoare(orig, L)
    if len(m) != 2 or any(n != (caz != 'other_ship') for n in m.values()): g.append(f'motor si powerplant standard, linii equip: {m}')
    for h, nick in STD.items():
        eq = [i for i, x in E if x in (('equip', h), ('equip', nick))]; ca = [L[i] for i, x in E if x in (('cargo', h), ('cargo', nick))]
        if len(eq) != 1: g.append(f'{nick}: {len(eq)} linii equip')
        if ca: g.append(f'{nick}: in cala {ca}')
        nava = [i for i, l in enumerate(L) if l.startswith('ship_archetype')]
        if len(eq) == 1 and (len(nava) != 1 + (caz == 'two_ships') or eq[0] < nava[0] or any(l.startswith('[') for l in L[nava[0]:eq[0]])): g.append(f'{nick}: linia equip nu e in sectiunea navei, dupa prima linie ship_archetype')
    mod = [l for l in L if ART & set(re.findall(r'\w+', l))]
    if mod: g.append('articole ale modului: ' + scurt(mod))
    a, b = asteptat(caz, linii(orig)), sorted(l for l in L if l.strip())
    if a != b: g.append('lipsesc: ' + scurt([l for l in a if a.count(l) > b.count(l)]) + '  in plus: ' + scurt([l for l in b if b.count(l) > a.count(l)]))
    if caz == 'untouched' and orig != t: g.append('textul decodat nu e cel original: ' + diferente(orig, t))
    ok(nume, not g, '\n     ' + '\n     '.join(g))

with tempfile.TemporaryDirectory(prefix='hdd_roundtrip_') as tmp:
    joc, sv, pk = (os.path.join(tmp, x) for x in ('game', 'saves', 'pkg'))
    shutil.copytree(CURAT, joc); shutil.copytree(PACHET, pk); os.mkdir(sv)
    env = {k: v for k, v in os.environ.items() if k.upper() != 'PSMODULEPATH'}         # din PowerShell 7 ar mosteni modulele lui, pe care 5.1 nu le poate incarca
    def ruleaza(mod, pachet=pk):       # mereu cu -GameDir si -SaveDir din folderul temporar: fara ele scriptul ar cauta jocul si salvarile adevarate
        r = subprocess.run(['powershell.exe', '-NoProfile', '-ExecutionPolicy', 'Bypass', '-File', os.path.join(pachet, 'setup', 'hdd.ps1'), '-Mode', mod, '-GameDir', joc, '-SaveDir', sv, '-Yes'],
                           capture_output=True, stdin=subprocess.DEVNULL, env=env, timeout=600)
        return r.returncode, (r.stdout + r.stderr).decode('cp437')
    def pas(nume, mod, bun=True, pachet=pk): c, o = ruleaza(mod, pachet); ok(nume, (c == 0) == bun, f'cod {c}\n{o}'); return o
    def goleste():
        for f in os.listdir(sv): os.remove(f'{sv}/{f}')
    def salvarile_originale():
        goleste()
        for f in F: shutil.copy(f'{SALVARI}/{f}', sv)
    def linii_la_fel(nume):
        x = [f for f in F if sorted(l for l in linii(orig[f]) if l) != sorted(l for l in linii(citeste(f'{sv}/{f}')) if l)]; ok(f'{nume}: salvarile au toate liniile originale si nimic in plus, in orice ordine', not x, scurt(x))
    def text_exact(nume):   # se compara textul decodat: o salvare FLS1 se intoarce ca fisier text, ca la 1.1, deci octetii ei difera
        dupa = {f: citeste(f'{sv}/{f}') for f in F}; x = [f'{f}: {diferente(orig[f], dupa[f])}' for f in F if orig[f] != dupa[f]]
        ok(f'{nume}: textul decodat al fiecarei salvari e exact cel original', not x, f'{len(x)} din {len(F)} difera\n     ' + '\n     '.join(x))
    def joc_curat(nume):
        a = {p: h for p, h in arbore(joc).items() if not p.startswith('_HD-Diversity_backup')}; ok(f'{nume}: tot jocul e identic cu copia curata', a == curat, scurt([p for p in a.keys() | curat.keys() if a.get(p) != curat.get(p)]))
    marcaj = joc + '/_HD-Diversity_backup/instalat.txt'

    # ------------------------------------------------------------ roundtrip: toate salvarile
    F = sorted(f for f in os.listdir(SALVARI) if f.lower().endswith('.fl')); ok(f'{len(F)} salvari', len(F) > 0); curat = arbore(joc); orig = {f: citeste(f'{SALVARI}/{f}') for f in F}
    salvarile_originale(); pas('roundtrip: instalare', 'install')
    x = [r['path'] for r in MAN if sha(f'{joc}/{r["path"]}') != r['mod']]; ok('roundtrip: fisierele modului sunt in joc', not x, scurt(x))
    x = [f for f in F if not ART & set(re.findall(r'\w+', citeste(f'{sv}/{f}')))]; ok('roundtrip: salvarile au fost convertite', not x, scurt(x))
    ina = arbore(tmp); o = pas('roundtrip: a doua instalare e refuzata', 'install', False); ok('roundtrip: din motivul bun', 'already installed' in o, o)
    ok('roundtrip: a doua instalare nu schimba nimic', arbore(tmp) == ina)
    pas('roundtrip: dezinstalare', 'uninstall')
    linii_la_fel('roundtrip'); text_exact('roundtrip')
    x = [r['path'] for r in MAN if (sha(f'{joc}/{r["path"]}') != r['original'] if r['original'] else os.path.exists(f'{joc}/{r["path"]}'))]; ok('roundtrip: fisierele din manifest sunt cele curate', not x, scurt(x))
    joc_curat('roundtrip')

    # ------------------------------------------------------------ marcajul instalat.txt: versiunea instalata
    salvarile_originale(); pas('marcaj: instalare', 'install'); L = open(marcaj).read().splitlines()
    ok(f'marcaj: data si version={VERS}', len(L) == 2 and bool(re.fullmatch(r'\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d', L[0])) and L[1] == f'version={VERS}', str(L))
    scrie(marcaj, f'{L[0]}\r\nversion=9.9\r\n'.encode()); ina = arbore(tmp); o = pas('marcaj: dezinstalarea unei versiuni mai noi e refuzata', 'uninstall', False); ok('marcaj: din motivul bun', 'HD-Diversity 9.9 installed' in o, o)
    x = arbore(tmp); ok('marcaj: dezinstalarea refuzata nu schimba nimic', x == ina, scurt(sorted(p for p in x.keys() | ina.keys() if x.get(p) != ina.get(p))))
    scrie(marcaj, f'{L[0]}\r\n'.encode()); pas('marcaj: dezinstalare cu marcaj doar cu data, ca la 1.0 si 1.1', 'uninstall'); text_exact('marcaj doar cu data'); joc_curat('marcaj doar cu data')

    # ------------------------------------------------------------ cazurile: o salvare codata FLS1 (LF) si una text (CRLF), cate o copie pentru fiecare caz
    baze = {tip: next((f for f in F if (open(f'{SALVARI}/{f}', 'rb').read(4) == b'FLS1') == (tip == 'FLS1')), None) for tip in ('FLS1', 'text')}; ok('cazuri: exista salvari FLS1 si text', all(baze.values()), str(baze))
    baze = {tip: f for tip, f in baze.items() if f}
    def pregateste(nume, cazuri):      # {fisier: octetii lui inainte de dezinstalare}; jocul scrie FLS1, deci cazurile facute dintr-o salvare FLS1 se codeaza la loc
        goleste(); ina = {}
        for tip, f in baze.items():
            for c in cazuri: shutil.copy(f'{SALVARI}/{f}', f'{sv}/{tip}_{c}.fl')
        pas(f'{nume}: instalare', 'install')
        for tip in baze:
            for c, schimba in cazuri.items():
                p = f'{sv}/{tip}_{c}.fl'; t = citeste(p); n = ('\r\n' if '\r\n' in t else '\n').join(schimba(linii(t))); assert (n == t) == (c == 'untouched'), c
                b = n.encode('latin1'); ina[p] = fls1(b) if tip == 'FLS1' else b; scrie(p, ina[p])
        return ina
    ina = pregateste('cazuri', CAZURI | NEATINSE); pas('cazuri: dezinstalare', 'uninstall')
    for tip, f in baze.items():
        for c in CAZURI: verifica(f'{c} ({tip}, {f})', c, orig[f], citeste(f'{sv}/{tip}_{c}.fl'))
        for c in NEATINSE: p = f'{sv}/{tip}_{c}.fl'; t = citeste(p); m = numar_motoare(orig[f], linii(t)); ok(f'{c} ({tip}, {f})', open(p, 'rb').read() == ina[p] and max(m.values()) < 2, f'\n     fisierul s-a schimbat: {diferente(dec(ina[p]).decode("latin1"), t)}; motoare standard: {m}')

    # ------------------------------------------------------------ o salvare numai pentru citire, intre altele care se pot scrie: dezinstalarea se opreste cu un mesaj si se poate relua
    for tip in baze:
        C = {c: CAZURI[c] for c in ('sold', 'swapped', 'untouched')}; pregateste(f'readonly {tip}', C); p = f'{sv}/{tip}_swapped.fl'
        os.chmod(p, stat.S_IREAD); o = pas(f'readonly {tip}: dezinstalarea se opreste', 'uninstall', False); os.chmod(p, stat.S_IWRITE)
        x = [m for m in (os.path.basename(p), '_HD-Diversity_backup\\saves_before_uninstall_', 'make the file writable and run Uninstall.bat again') if m.lower() not in ' '.join(o.split()).lower()]
        ok(f'readonly {tip}: mesajul spune ce fisier, unde sunt copiile si ce e de facut', not x, f'lipsesc {x} din:\n{o}'); ok(f'readonly {tip}: marcajul e inca acolo', os.path.isfile(marcaj))
        time.sleep(1.1)     # folderul cu copii are ora la secunda in nume: in aceeasi secunda a doua rulare ar da peste copia numai pentru citire a primeia
        pas(f'readonly {tip}: a doua dezinstalare', 'uninstall')
        for t2, f in baze.items():
            for c in C: verifica(f'readonly {tip}: {c} ({t2}, {f})', c, orig[f], citeste(f'{sv}/{t2}_{c}.fl'))
        joc_curat(f'readonly {tip}')

    # ------------------------------------------------------------ trecerile intre 1.1 (pachetul publicat) si versiunea asta
    if os.path.isfile(ZIP11):
        with zipfile.ZipFile(ZIP11) as z: z.extractall(tmp + '/v11')
        v11 = os.path.join(tmp, 'v11', 'HD-Diversity')
        salvarile_originale(); pas('1.1 apoi dezinstalare noua: instalare 1.1', 'install', pachet=v11); pas(f'1.1 apoi dezinstalare noua: dezinstalare {VERS}', 'uninstall'); text_exact('1.1 apoi dezinstalare noua'); joc_curat('1.1 apoi dezinstalare noua')
        salvarile_originale(); pas('actualizare: instalare 1.1', 'install', pachet=v11); pas('actualizare: dezinstalare 1.1', 'uninstall', pachet=v11)
        ina = {f: citeste(f'{sv}/{f}') for f in F}       # dezinstalatorul 1.1 muta liniile motorului si scrie CRLF, deci aici textul nu mai e cel original
        pas(f'actualizare: instalare {VERS}', 'install'); pas(f'actualizare: dezinstalare {VERS}', 'uninstall')
        dupa = {f: citeste(f'{sv}/{f}') for f in F}; x = [f'{f}: {diferente(ina[f], dupa[f])}' for f in F if ina[f] != dupa[f]]
        ok('actualizare: textul decodat al fiecarei salvari e exact cel lasat de dezinstalarea 1.1', not x, f'{len(x)} din {len(F)} difera\n     ' + '\n     '.join(x)); linii_la_fel('actualizare'); joc_curat('actualizare')
        salvarile_originale(); pas(f'1.1 peste {VERS}: instalare {VERS}', 'install'); ina = arbore(tmp); o = pas(f'1.1 peste {VERS}: instalarea 1.1 e refuzata', 'install', False, v11); ok(f'1.1 peste {VERS}: din motivul bun', 'already installed' in o, o)
        ok(f'1.1 peste {VERS}: nu se schimba nimic', arbore(tmp) == ina)
    else: print('SKIP trecerile intre 1.1 si versiunea asta: lipseste', os.path.abspath(ZIP11))
print(f'{len(rele)} verificari picate' if rele else 'toate verificarile au trecut'); sys.exit(bool(rele))
