"""Verifica rezultatul lui build.py pentru scannere si raze tractoare (1.2), fara sa porneasca jocul. Se opreste la prima greseala (cod 1).
   Foloseste dist/HD-Diversity/, sursele din src/ si jocul curat din HDD_GAME.
   python -X utf8 src/test/check_build.py"""
import os, re, sys, json, struct, hashlib
SRC = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'); sys.path.insert(0, SRC); os.chdir(os.path.join(SRC, '..'))
from ini import secs, g
from save import crc
HD = os.environ['HDD_GAME'].replace('\\', '/').rstrip('/') + '/DATA/'; P = 'dist/HD-Diversity/'; B = P + 'files/DATA/EQUIPMENT/'
def ok(nume, cond, detalii=''):
    print('OK  ' if cond else 'FAIL', nume, '' if cond else detalii)
    if not cond: sys.exit(1)
def egal(nume, e, a): ok(nume, e == a, f'\n     asteptat: {e}\n     gasit:    {a}')
sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest()

# ---------------------------------------------------------------- echipament
eq = secs(B + 'hdd_equip.ini')
def bloc(tip, *chei): return {g(s, 'nickname'): tuple(g(s, k) for k in chei) for s in eq if s[0] == tip}
egal('[Scanner]: range, cargo_scan_range, volume, mass, lootable', {
    'hdd_scan_deep': ('5000', '2000', '2', '10', 'false'), 'hdd_scan_cargo': ('2500', '4500', '2', '10', 'false'), 'hdd_scan_adv': ('8500', '4500', '4', '10', 'false')},
    bloc('scanner', 'range', 'cargo_scan_range', 'volume', 'mass', 'lootable'))
egal('[Tractor]: max_length, reach_speed, volume, color, efect, sunet, mass, lootable', {
    'hdd_tractor_medium': ('2200', '3000', '2', '140, 255, 170', 'tractor_beam', 'tractor_complete', '10', 'false'),
    'hdd_tractor_heavy': ('3000', '4200', '4', '255, 190, 110', 'tractor_beam', 'tractor_complete', '10', 'false')},
    bloc('tractor', 'max_length', 'reach_speed', 'volume', 'color', 'operating_effect', 'tractor_complete_snd', 'mass', 'lootable'))
egal('cate un singur bloc pentru fiecare', 5, sum(s[0] in ('scanner', 'tractor') for s in eq))
ok('misc_equip.ini nu e in pachet', not os.path.exists(B + 'misc_equip.ini'))

# ---------------------------------------------------------------- marfuri si texte
PRET = {'hdd_scan_deep': 22000, 'hdd_scan_cargo': 16000, 'hdd_scan_adv': 95000, 'hdd_tractor_medium': 9000, 'hdd_tractor_heavy': 35000, 'ge_s_scanner_01': 200, 'ge_s_tractor_01': 150}
NUME = {'hdd_scan_deep': 'Deep Scanner', 'hdd_scan_cargo': 'Cargo Scanner', 'hdd_scan_adv': 'Adv. Deep Scanner', 'hdd_tractor_medium': 'Medium Tractor Beam',
        'hdd_tractor_heavy': 'Heavy Tractor Beam', 'ge_s_scanner_01': 'Scanner', 'ge_s_tractor_01': 'Light Tractor Beam'}
good = [s for s in secs(B + 'hdd_good.ini') if s[0] == 'good']; gd = {g(s, 'nickname').lower(): s for s in good}; egal('marfuri fara dubluri', len(good), len(gd))
egal('[Good]: pret, categorie, echipament', {n: (str(p), 'equipment', n) for n, p in PRET.items()}, {n: tuple(g(gd[n], k) for k in ('price', 'category', 'equipment')) for n in PRET if n in gd})
egal('[Good]: item_icon', {n: 'equipment\\models\\commodities\\nn_icons\\' + ('equipicon_radarjammer.3db' if 'scan' in n else 'equipicon_weaponupgrade.3db') for n in PRET}, {n: g(gd[n], 'item_icon') for n in PRET})
strings, cards = json.load(open('src/prebuilt/texte.json')); ix = {n: int(g(gd[n], 'ids_name')) - 8 * 65536 - 1 for n in PRET}
egal('numele din joc', NUME, {n: strings[i] for n, i in ix.items()})
dll = open(P + 'files/EXE/HDDResources.dll', 'rb').read()          # in tabela de texte fiecare nume are lungimea in fata, deci "Scanner" nu e gasit in "Deep Scanner"
egal('numele sunt in HDDResources.dll din pachet', [], [x for x in NUME.values() if struct.pack('<H', len(x)) + x.encode('utf-16le') not in dll])
rau = [n for n, i in ix.items() if not (strings[i] + cards[i]).isascii() or re.search('[&<>"]', strings[i] + ''.join(re.findall('<TEXT>(.*?)</TEXT>', cards[i])))]
egal('texte ASCII, fara & < > "', [], rau)

# ---------------------------------------------------------------- pretul total al navelor
motoare = {g(s, 'nickname').lower() for s in secs(HD + 'EQUIPMENT/engine_equip.ini') if s[0] == 'engine'}
def nave(path):          # pachet -> (pret carcasa, addon-uri)
    S = secs(path); h = {g(s, 'nickname').lower(): int(g(s, 'price')) for s in S if g(s, 'category') == 'shiphull'}
    return {g(s, 'nickname').lower(): (h[g(s, 'hull').lower()], [v.split(',')[0].strip().lower() for k, v, _ in s[2] if k == 'addon']) for s in S if g(s, 'category') == 'ship'}
curat = {n: x for n, x in nave(HD + 'EQUIPMENT/goods.ini').items() if motoare & set(x[1])}; mod = nave(B + 'goods.ini')
egal('nave cu motor', 31, len(curat))
egal('pretul total al navelor e cel din jocul curat', {n: x[0] for n, x in curat.items()}, {n: mod[n][0] + sum(int(g(gd[a], 'price')) for a in mod[n][1] if a in gd) for n in curat})
egal('fiecare nava are motor, powerplant, scanner si raza cu pret', [], [n for n in curat if sum(a in gd for a in mod[n][1]) != 4])
ok('pretul carcaselor e peste 0', min(mod[n][0] for n in curat) > 0, str({n: mod[n][0] for n in curat if mod[n][0] <= 0})); print('     cea mai ieftina carcasa:', min((mod[n][0], n) for n in curat))

# ---------------------------------------------------------------- piete
fac = {g(s, 'nickname').lower(): g(s, 'local_faction').lower() for s in secs(HD + 'MISSIONS/mbases.ini') if s[0] == 'mbase'}
def dealer(s): return any('shield0' in v and v.split(',')[3].strip() != '0' for k, v, _ in s[2] if k == 'marketgood')
D = {g(s, 'base').lower() for s in secs(HD + 'EQUIPMENT/market_misc.ini') if dealer(s)}; egal('baze cu dealer de echipament', 170, len(D))
piata = {n: {} for n in PRET}; dublu = []
for s in secs(B + 'hdd_market.ini'):
    for k, v, _ in s[2]:
        f = [x.strip() for x in v.split(',')]
        if k == 'marketgood' and f[0].lower() in piata:
            b = g(s, 'base').lower(); dublu += [(b, f[0])] if b in piata[f[0].lower()] else []; piata[f[0].lower()][b] = tuple(f[1:])
egal('piete fara linii duble', [], dublu)
REST = ('10', '10', '0', '1')
def vandut(n, baze, nivel, rep):
    egal(f'{n}: bazele', sorted(baze), sorted(piata[n])); egal(f'{n}: nivel {nivel}, reputatie {rep}, {len(baze)} baze', {(nivel, rep) + REST}, set(piata[n].values()))
for n in ('ge_s_scanner_01', 'ge_s_tractor_01'): vandut(n, D, '0', '-1')
casa = {b for b in D if b[:2] in ('li', 'br', 'ku', 'rh', 'iw')}
for n, nivel in (('hdd_scan_deep', '4'), ('hdd_tractor_medium', '2')):
    x = set(piata[n]); egal(f'{n}: doar in spatiul caselor', set(), x - casa)
    ok(f'{n}: intre 40% si 90% din dealeri', .4 <= len(x) / len(casa) <= .9, f'{len(x)} din {len(casa)}'); egal(f'{n}: nivel {nivel}, reputatie -0.2, {len(x)} din {len(casa)} baze', {(nivel, '-0.2') + REST}, set(piata[n].values()))
banditi = {b for b in D if fac[b].startswith('fc_') and fac[b] not in ('fc_j_grp', 'fc_or_grp') or fac[b] == 'gd_bh_grp'}; egal('baze de banditi si vanatori', 31, len(banditi)); vandut('hdd_scan_cargo', banditi, '4', '-0.2')
vandut('hdd_scan_adv', {b for b in D if b[:2] in ('bw', 'ew', 'hi', 'st')}, '16', '-0.2')
gunoieri = {b for b in D if fac[b] == 'fc_j_grp'}; egal('baze Junkers', 5, len(gunoieri)); vandut('hdd_tractor_heavy', gunoieri, '9', '-0.2')

# ---------------------------------------------------------------- pachet
egal('setup/standard.tsv', f'hash\tnick\tkind\r\n{crc("ge_s_scanner_01")}\tge_s_scanner_01\tscanner\r\n{crc("ge_s_tractor_01")}\tge_s_tractor_01\ttractor\r\n', open(P + 'setup/standard.tsv', newline='').read())
art = [l.split('\t') for l in open(P + 'setup/articole.tsv', newline='').read().split('\r\n')[1:] if l]
egal('setup/articole.tsv: articolele noi, fara cele standard', sorted((str(crc(n)), n) for n in PRET if n.startswith('hdd_')), sorted(tuple(a) for a in art if a[1].lower() in PRET))
for a, b in (('EngClass.dll', 'src/ec/engclass.dll'), ('MultiCruise.dll', 'src/mcx/MultiCruise.dll'), ('HDDiversity.dll', 'src/prebuilt/HDDiversity.dll')): egal(f'{a} neschimbat', sha(b), sha(P + 'files/EXE/' + a))
r = open(P + 'README.txt', 'rb').read(); ok('README: numai ASCII', r.isascii()); r = r.decode('ascii')
egal('README: versiunea', 'HD-DIVERSITY 1.2.1', r.splitlines()[0]); egal('README: articolele noi', [], [NUME[n] for n in PRET if NUME[n] not in r]); ok('README: niciun loc necompletat', '{' not in r)
ps = open('src/pkg/hdd.ps1', 'rb').read(); egal('hdd.ps1: $Ver e versiunea din README', [r.splitlines()[0].split()[1]], re.findall(r"(?m)^\$Ver='([^']*)'", ps.decode('ascii')))
ok('setup/hdd.ps1 e identic cu src/pkg/hdd.ps1', open(P + 'setup/hdd.ps1', 'rb').read() == ps)

# ---------------------------------------------------------------- HDDiversity.dll schimba in memorie cele sapte apeluri din EngClass.dll 2.02 (randurile goale din lista de echipament intern)
RVA = [0x10a3, 0x10dc, 0x111f, 0x115e, 0x119d, 0x11dd, 0x121a]; APEL = bytes.fromhex('3eff153c605c00'); GE = 0x5c603c        # APEL = call dword ptr ds:[GE]
def pe(b):          # PE pe 32 de biti -> adresa de baza, functia RVA -> pozitie in fisier, RVA-ul tabelei de importuri
    u = lambda f, o: struct.unpack_from('<' + f, b, o); h = u('I', 0x3c)[0]; o = h + 24 + u('H', h + 20)[0]
    S = [u('4I', o + 40 * i + 8) for i in range(u('H', h + 6)[0])]          # VirtualSize, VirtualAddress, SizeOfRawData, PointerToRawData
    return u('I', h + 52)[0], lambda r: next(r - va + p for _, va, n, p in S if va <= r < va + n), u('I', h + 128)[0]
def importuri(b):          # adresa din memorie a fiecarui import -> (dll, nume)
    baza, poz, t = pe(b); t = poz(t); X = {}; text = lambda r: b[poz(r):b.index(0, poz(r))].decode('latin1')
    while any(d := struct.unpack_from('<5I', b, t)):          # OriginalFirstThunk, data, lant, nume, FirstThunk
        t += 20; i = 0
        while v := struct.unpack_from('<I', b, poz(d[0] or d[4]) + 4 * i)[0]: X[baza + d[4] + 4 * i] = (text(d[3]), f'#{v & 0xffff}' if v >> 31 else text(v + 2)); i += 1
    return X
ec = open(P + 'files/EXE/EngClass.dll', 'rb').read(); poz = pe(ec)[1]
egal('EngClass.dll: apelul asteptat in cele sapte locuri', {hex(a): APEL.hex(' ') for a in RVA}, {hex(a): ec[poz(a):poz(a) + 7].hex(' ') for a in RVA})
ok('EngClass.dll din pachet e identic cu src/ec/engclass.dll', ec == open('src/ec/engclass.dll', 'rb').read())
egal('Freelancer.exe: importul de la 0x5c603c', ('Common.dll', '?GetEquipment@Archetype@@YAPAUEquipment@1@I@Z'), importuri(open(HD + '../EXE/Freelancer.exe', 'rb').read()).get(GE))
hc = open('src/hdd/HDDiversity.c', 'rb').read(); lista = lambda n: re.findall('0x[0-9a-f]+', (re.search(n + r'\[\] = \{(.*?)\}', hc.decode('ascii'), re.S) or ['', ''])[1])
egal('HDDiversity.c: cele sapte locuri si apelul asteptat', ([hex(a) for a in RVA], [f'{x:#04x}' for x in APEL]), (lista('engclass_calls'), lista('engclass_expected')))
ok('source/HDDiversity.c e identic cu src/hdd/HDDiversity.c', open(P + 'source/HDDiversity.c', 'rb').read() == hc)
egal('HDDiversity.dll: importa numai din KERNEL32.dll', {'KERNEL32.dll'}, {d for d, _ in importuri(open(P + 'files/EXE/HDDiversity.dll', 'rb').read()).values()})
print('toate verificarile au trecut')
