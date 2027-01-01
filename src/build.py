"""Genereaza HD-Diversity din HD Edition (sursa) + valorile proprii de mai jos."""
import os, re, sys, shutil, subprocess, collections, hashlib, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ini import secs, g
from save import crc
HD = os.environ.get('HDD_GAME', 'D:/Freelancer HD Edition').replace('\\', '/').rstrip('/') + '/'      # jocul HD curat, fara mod
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = ROOT + '/build/'
IDS = 8 * 65536                      # al 8-lea DLL din [Resources]
shutil.rmtree(OUT, ignore_errors=True)
rd = lambda p: open(HD + p, encoding='latin1', newline='').read().replace('\r\n', '\n')
def wr(p, t):
    os.makedirs(os.path.dirname(OUT + p), exist_ok=True)
    open(OUT + p, 'w', encoding='latin1', newline='').write(t.replace('\r\n', '\n').replace('\n', '\r\n'))
def blocks(path, kind):              # nickname -> liniile originale ale blocului
    r = {}
    for b in re.split(r'(?m)^(?=\[)', open(path, encoding='latin1').read()):
        if b.lower().startswith('[' + kind + ']'):
            L = [x.split(';')[0].strip() for x in b.splitlines()[1:]]
            L = [[y.strip() for y in x.split('=', 1)] for x in L if '=' in x]
            r[dict((k.lower(), v) for k, v in L)['nickname'].lower()] = L
    return r
val = lambda L, k, d=None: next((v for a, v in L if a.lower() == k), d)
clamp = lambda x, a, b: max(a, min(b, x))

hdE, hdP = blocks(HD + 'DATA/EQUIPMENT/engine_equip.ini', 'engine'), blocks(HD + 'DATA/EQUIPMENT/misc_equip.ini', 'power')
ships = {g(s, 'nickname').lower(): s for s in secs(HD + 'DATA/SHIPS/shiparch.ini') if s[0] == 'ship'}
goods = secs(HD + 'DATA/EQUIPMENT/goods.ini')
hull = {g(s, 'nickname').lower(): s for s in goods if g(s, 'category') == 'shiphull'}

# ---------------------------------------------------------------- texte
strings, cards = [], []
def text(name, *lines):
    i = len(strings) + 1; strings.append(name)
    cards.append('<RDL><PUSH/><JUST loc="c"/><TRA bold="true"/><TEXT>%s</TEXT><TRA bold="false"/><PARA/><JUST loc="l"/><PARA/>%s<POP/></RDL>'
                 % (name, ''.join('<TEXT>%s</TEXT><PARA/><PARA/>' % l for l in lines)))
    return IDS + i
equip, good = [], []
def add_good(nick, price, icon, ids):
    good.append(f'''[Good]
nickname = {nick}
equipment = {nick}
category = equipment
price = {price}
item_icon = equipment\\models\\commodities\\nn_icons\\{icon}.3db
combinable = false
ids_name = {ids}
ids_info = {ids}
shop_archetype = equipment\\models\\commodities\\crates\\crate_grey.3db
attachment_archetype = equipment\\models\\commodities\\crates\\crate_grey.3db
material_library = equipment\\models\\commodities\\commodities.mat
''')
speeds = {}
def add_engine(nick, src, v, cruise, charge, rev=None, ids=None, hp=None):
    speeds[nick] = (v, cruise, charge)
    o = ['[Engine]', f'nickname = {nick}']
    if hp: o.append(f'hp_type = {hp}')
    drag = 599
    new = {'max_force': f'{round(v * (drag + 1))}', 'linear_drag': str(drag), 'cruise_charge_time': f'{charge:g}'}
    if ids: new.update(ids_name=str(ids), ids_info=str(ids))
    if rev: new['reverse_fraction'] = f'{rev:g}'
    for k, x in src:
        if k.lower() in ('nickname', 'hp_type', 'cruise_speed'): continue
        o.append(f'{k} = {new.get(k.lower(), x)}')
    o.append(f'cruise_speed = {cruise}')
    equip.append('\n'.join(o) + '\n')
def add_power(nick, cap, rate, tcap, trate, ids, hp):
    equip.append(f'''[Power]
nickname = {nick}
hp_type = {hp}
ids_name = {ids}
ids_info = {ids}
volume = 0
mass = 10
DA_archetype = equipment\\models\\hardware\\li_fusion_reactor.3db
material_library = equipment\\models\\hardware.mat
capacity = {cap}
charge_rate = {rate}
thrust_capacity = {tcap}
thrust_charge_rate = {trate}
lootable = false
''')

# ---------------------------------------------------------------- caracterul navelor (valori proprii)
VT = {'fighter': 88, 'elite': 87, 'freighter': 80}           # viteza de baza a tipului, la clasa 3; +0,8 pe clasa
#          viteza cruise incarcare rezerva thruster reincarcare_thruster
CASA = {'gf': (-1, 320, 4.5, 1.00, 1000, 95),                # civile: ieftine, nimic iesit din comun
        'l': (1, 330, 4.0, 1.00, 1050, 100),                 # Liberty: echilibrate
        'b': (-1, 345, 4.5, 1.10, 1100, 98),                 # Bretonia: rezerva mare
        'k': (4, 335, 3.5, .90, 1000, 110),                  # Kusari: rapide in lupta, rezerva mica
        'r': (-2, 340, 5.0, 1.15, 1200, 100),                # Rheinland: lente, energie pentru arme grele
        'p': (2, 365, 4.0, .95, 1150, 105),                  # pirati: facute sa fuga
        'bw': (0, 370, 4.5, 1.05, 1100, 102),                # Border Worlds: drumuri lungi
        'bh': (3, 350, 4.0, .92, 1100, 108),                 # vanatori de recompense: urmarire
        'co': (1, 375, 4.5, 1.08, 1200, 106),                # Corsari: raiduri departe de casa
        'o': (5, 385, 3.5, 1.00, 1300, 115)}                 # Ordinul: tehnologia cea mai buna
def caracter(key, typ, cls):
    v, c, ch, k, tc, tr = CASA[re.match('gf|bw|bh|co|o|[lbkrp]', key)[0]]; fr = typ == 'freighter'
    return round(VT[typ] + v + .8 * (cls - 3)), c - 20 * fr, ch + fr, k, tc, tr

TNAME = {'fighter': 'Light Fighter', 'elite': 'Heavy Fighter', 'freighter': 'Freighter'}
HOUSE = {'gf1': 'Starflier', 'gf2': 'Startracker', 'gf4': 'Hawk', 'gf5': 'Falcon', 'gf6': 'Eagle', 'bwf': 'Dagger', 'bwe': 'Stiletto', 'bwe2': 'Sabre', 'bwfr': 'Dromedary',
 'cof': 'Legionnaire', 'coe': 'Centurion', 'coe2': 'Titan', 'lf': 'Patriot', 'le': 'Defender', 'lfr': 'Rhino', 'bf': 'Cavalier', 'be': 'Crusader', 'bfr': 'Clydesdale',
 'kf': 'Drake', 'ke': 'Dragon', 'kfr': 'Drone', 'rf': 'Banshee', 're': 'Valkyrie', 'rfr': 'Humpback', 'pf': 'Bloodhound', 'pe': 'Wolfhound', 'pfr': 'Mule',
 'bhf': 'Piranha', 'bhe': 'Barracuda', 'bhe2': 'Hammerhead', 'oe': 'Anubis'}
STD = (('ge_s_scanner_01', 'scanner', 200), ('ge_s_tractor_01', 'tractor', 150))      # echipamentul standard din fiecare pachet, care primeste pret: nume, fel, pret
table = []; pk = {}; savemap = []; market = collections.defaultdict(list)
shiptype = {}; shipeng = {}
gtext = rd('DATA/EQUIPMENT/goods.ini')
for s in goods:
    if g(s, 'category') != 'ship': continue
    h = hull[g(s, 'hull').lower()]; ship = g(h, 'ship').lower(); key = g(s, 'nickname')[:-8]
    adds = [v.split(',')[0].strip() for k, v, _ in s[2] if k == 'addon']
    eng = next((a for a in adds if a.lower() in hdE), None); pw = next((a for a in adds if a.lower() in hdP), None)
    if not eng: continue
    sh = [re.match(r'hp_(\w+)_shield_special_(\d+)', v) for k, v, _ in ships[ship][2] if k == 'hp_type']
    sh = [m for m in sh if m]; typ = sh[0][1]; cls = max(int(m[2]) for m in sh)
    assert g(ships[ship], 'linear_drag') == '1', ship
    price = int(g(h, 'price')); nm = HOUSE[key]
    v, c, t, k, tcap, trate = caracter(key, typ, cls); e = f'hdd_eng_{key}'; p = f'hdd_pow_{key}'
    ie = text(f'{nm} Engine', f'Factory engine of the {nm}. {TNAME[typ]} engine, class {cls}.', 'Combat speed, cruise speed and cruise charge time differ between manufacturers.')
    add_engine(e, hdE[eng.lower()], v, c, t, ids=ie, hp=f'hp_{typ}_engine_special_{cls}')
    ep = int(clamp(price * .04, 300, 24000) // 50 * 50); add_good(e, ep, 'equipicon_engine', ie)
    L = hdP[pw.lower()]
    cap, rate = int(val(L, 'capacity')), int(val(L, 'charge_rate'))
    # k muta energia intre rezerva si reincarcare; nivelul total ramane cel din HD
    cap2, rate2 = int(round(cap * k ** .5, -1)), int(round(rate / k ** .5))
    ip = text(f'{nm} Powerplant', f'Factory powerplant of the {nm}. {TNAME[typ]} powerplant, class {cls}.', 'Feeds weapons and thrusters. Capacity is the reserve, recharge is the sustained output.')
    add_power(p, cap2, rate2, tcap, trate, ip, f'hp_{typ}_power_special_{cls}')
    pp = int(clamp(price * .05, 300, 30000) // 50 * 50); add_good(p, pp, 'equipicon_powerplant', ip)
    # nava completa costa carcasa + echipamentul: motorul, powerplantul, scannerul si raza tractoare au acum pret, deci se scad din carcasa
    for a, *_ in STD: assert [v for k, v, _ in s[2] if k == 'addon'].count(f'{a}, internal, 1') == 1, (key, a)
    ph = price - ep - pp - sum(x[2] for x in STD); assert ph > 0, (key, 'pretul carcasei', ph)
    gtext, n = re.subn(rf"(?mi)^(nickname = {g(h, 'nickname')}\ncategory = shiphull\nship = \S+\nprice = ){price}$", rf'\g<1>{ph}', gtext); assert n == 1, (key, n)
    pk[g(s, 'nickname').lower()] = (e, p, cls); shiptype[ship] = (typ, cls); shipeng[ship] = e
    savemap += [(eng, e, 'HpEngine01', ship), (pw, p, 'HpCloak01', ship)]
    table.append((nm, typ, cls, v, c, t, cap2, rate2, tcap, trate, ep, pp))
    for a, b in ((eng, e, ), (pw, p)):
        hp = 'HpEngine01' if a is eng else 'HpCloak01'
        gtext, n = re.subn(rf'(?mi)^addon = {a}, internal, 1', f'addon = {b}, {hp}, 1', gtext); assert n == 1, (a, n)
assert len(pk) == 31
NOTA = '; Modified by HD-Diversity. This is NOT the original Freelancer: HD Edition file.\n'
wr('DATA/EQUIPMENT/goods.ini', NOTA + gtext)

# ---------------------------------------------------------------- upgrade-uri Mk I - V
UC = [3, 5, 7, 9, 10]; MK = ['I', 'II', 'III', 'IV', 'V']; RANK = [2, 7, 13, 20, 28]
UV = {'fighter': [98, 104, 111, 118, 125], 'elite': [93, 99, 105, 112, 119], 'freighter': [86, 91, 96, 102, 108]}
UCR = [375, 405, 435, 470, 510]; UT = [4, 4.2, 4.5, 4.8, 5]; UEP = [9000, 32000, 85000, 210000, 450000]
UP = {'fighter': [2400, 3800, 5400, 7600, 9600], 'elite': [3000, 5200, 8200, 12000, 15500], 'freighter': [2500, 4000, 6000, 8600, 11000]}
UPP = [11000, 38000, 98000, 240000, 510000]
UE = [f'ge_{x}_engine_01' for x in ('le', 'be', 'ke', 're', 'coe2')]      # fiecare treapta are alt sunet/flacara
upg = []
for t in UV:
    for i in range(5):
        e = f'hdd_eng_{t}_mk{i+1}'; ids = text(f'{TNAME[t]} Engine Mk {MK[i]}', f'Aftermarket {TNAME[t].lower()} engine, class {UC[i]}. Faster in combat and in cruise than factory engines of the same class.')
        add_engine(e, hdE[UE[i]], UV[t][i], UCR[i] - (25 if t == 'freighter' else 0), UT[i], ids=ids, hp=f'hp_{t}_engine_special_{UC[i]}'); add_good(e, UEP[i], 'equipicon_engine', ids)
        p = f'hdd_pow_{t}_mk{i+1}'; ids = text(f'{TNAME[t]} Powerplant Mk {MK[i]}', f'Aftermarket {TNAME[t].lower()} powerplant, class {UC[i]}. More weapon and thruster energy than factory powerplants of the same class.')
        add_power(p, UP[t][i], round(UP[t][i] * .1), 1100 + 100 * i, 105 + 6 * i, ids, f'hp_{t}_power_special_{UC[i]}'); add_good(p, UPP[i], 'equipicon_powerplant', ids)
        upg += [(e, i), (p, i)]
for _, typ, cls, v, c, *_r in table:        # textul promite ca orice Mk bate motorul din fabrica de aceeasi clasa
    i = next(i for i in range(5) if UC[i] >= cls); assert v < UV[typ][i] and c < UCR[i] - 25 * (typ == 'freighter'), (_, v, c)
special = []
for t, dv in (('fighter', 0), ('elite', -5), ('freighter', -11)):
    for tag, nm, v, c, ch, rev, pr, d in (('courier', 'Courier', 85, 550, 6, .2, 120000, 'Tuned for long distance travel: very high cruise speed, slow in combat.'),
                                     ('dogfight', 'Interceptor', 117, 310, 3.5, .35, 120000, 'Tuned for dogfights: fast, strong reverse, quick cruise charge, but slow cruise.')):
        e = f'hdd_eng_{t}_{tag}'; ids = text(f'{nm} {TNAME[t]} Engine', d, f'{TNAME[t]} engine, class 6.')
        add_engine(e, hdE['ge_oe_engine_01' if tag == 'courier' else 'ge_ke_engine_01'], v + dv, c, ch, rev, ids, f'hp_{t}_engine_special_6'); add_good(e, pr, 'equipicon_engine', ids); special.append(e)
    b = {'fighter': 3000, 'elite': 4400, 'freighter': 3200}[t]
    for tag, nm, cap, rate, d in (('capacitor', 'Capacitor', b * 2, b * .07, 'Huge energy reserve with slow recharge. Built for long opening salvos.'),
                                  ('rapid', 'Rapid Cycle', b * .6, b * .16, 'Small energy reserve with very fast recharge. Built for sustained fire.')):
        p = f'hdd_pow_{t}_{tag}'; ids = text(f'{nm} {TNAME[t]} Powerplant', d, f'{TNAME[t]} powerplant, class 6.')
        add_power(p, round(cap), round(rate), 1100, 105, ids, f'hp_{t}_power_special_6'); add_good(p, 110000, 'equipicon_powerplant', ids); special.append(p)

# ---------------------------------------------------------------- armuri
ARMURI = ((1.15, 5, 25000), (1.30, 10, 90000), (1.45, 15, 220000), (1.60, 20, 480000))      # protectie, loc in cala, pret
armor = []
for i, (sc, vol, pr) in enumerate(ARMURI):
    n = f'hdd_armor_mk{i+1}'; ids = text(f'Armor Upgrade Mk {MK[i]}', f'Increases hull strength by {round(sc*100-100)}%.', f'Takes {vol} units of cargo space. Only one armor upgrade works at a time.')
    equip.append(f'[Armor]\nnickname = {n}\nids_name = {ids}\nids_info = {ids}\nhit_pts_scale = {sc}\nvolume = {vol}\nmass = 10\nlootable = true\n'); add_good(n, pr, 'equipicon_armor', ids); armor.append(n)

# ---------------------------------------------------------------- module de energie, intr-un loc separat (HpTractor_Source)
# common.dll aduna rezerva (0x62a93d1) si reincarcarea (0x629f441) tuturor surselor [Power] montate.
# Clasele 1 si 2 de powerplant nu sunt folosite de nave, deci sunt rezervate modulelor: un powerplant nu incape in locul lor si invers.
MODULE = [('cell', 'Energy Cell', 'Adds a large energy reserve and a little recharge to the main powerplant.', ((800, 15, 4, 12000), (2000, 35, 8, 48000), (4500, 75, 12, 160000))),
          ('aux', 'Auxiliary Reactor', 'Adds a lot of recharge and a little energy reserve to the main powerplant.', ((100, 45, 4, 15000), (250, 110, 8, 60000), (500, 230, 12, 190000)))]
MCL = [1, 1, 2]; MNAVA = 7            # clasa modulului pe trepte; clasa 2 incape doar pe navele de la clasa 7 in sus
module = []
for tag, nm, d, lv in MODULE:
    for i, (cap, rate, vol, pr) in enumerate(lv):
        n = f'hdd_mod_{tag}_mk{i+1}'
        ids = text(f'{nm} Mk {MK[i]}', d, f'Energy reserve +{cap}, recharge +{rate}. Takes {vol} units of cargo space.', f'Fits the module slot of {"every player ship" if MCL[i] == 1 else f"player ships of class {MNAVA} and above"}. One module per ship.')
        # fara DA_archetype: punctul de montaj e la botul navei, iar modelul s-ar putea vedea
        equip.append(f'[Power]\nnickname = {n}\nhp_type = hp_fighter_power_special_{MCL[i]}\nids_name = {ids}\nids_info = {ids}\nvolume = {vol}\nmass = 10\ncapacity = {cap}\ncharge_rate = {rate}\nthrust_capacity = 0\nthrust_charge_rate = 0\nlootable = false\n')
        add_good(n, pr, 'equipicon_powerplant', ids); module.append((n, i))

# ---------------------------------------------------------------- scannere si raze tractoare
# Jocul tine montat un singur articol intern de fiecare fel (Freelancer.exe 0x47f720) si nu decoleaza fara scanner, deci cele standard se vand si ele.
# Blocurile standard din misc_equip.ini raman neatinse: primesc doar [Good], cu numele si textul modului.
#             eticheta, nume, raza, raza de scanare a calei, loc in cala, pret, nivel, text
SCANNERE = [('deep', 'Deep Scanner', 5000, 2000, 2, 22000, 4, 'Long range scanner.'),
            ('cargo', 'Cargo Scanner', 2500, 4500, 2, 16000, 4, 'Scanner with a long cargo scan range.'),
            ('adv', 'Adv. Deep Scanner', 8500, 4500, 4, 95000, 16, 'The longest scanner range on the market, with a long cargo scan range.')]
#             eticheta, nume, lungime, viteza, loc in cala, pret, nivel, culoare, text
TRACTOARE = [('medium', 'Medium Tractor Beam', 2200, 3000, 2, 9000, 2, '140, 255, 170', 'Tractor beam with a longer reach.'),
             ('heavy', 'Heavy Tractor Beam', 3000, 4200, 4, 35000, 9, '255, 190, 110', 'Salvage grade tractor beam.')]
UNUL = 'Only one %s can be mounted. Mounting another one unmounts this one.'
stoc = {n: blocks(HD + 'DATA/EQUIPMENT/misc_equip.ini', k)[n] for n, k, _ in STD}; sv = lambda i, *k: [int(val(stoc[STD[i][0]], x)) for x in k]
SCANNERE.insert(0, (None, 'Scanner', *sv(0, 'range', 'cargo_scan_range', 'volume'), STD[0][2], 0, 'Standard scanner, fitted to every ship.'))
TRACTOARE.insert(0, (None, 'Light Tractor Beam', *sv(1, 'max_length', 'reach_speed', 'volume'), STD[1][2], 0, val(stoc[STD[1][0]], 'color'), 'Standard tractor beam, fitted to every ship.'))
util = []; loc = lambda vol: f' Takes {vol} units of cargo space.' if vol else ''
for tag, nm, ra, cs, vol, pr, lv, d in SCANNERE:
    n = f'hdd_scan_{tag}' if tag else STD[0][0]; ids = text(nm, d, f'Range {ra:,} m, cargo scan range {cs:,} m.' + loc(vol), UNUL % 'scanner')
    if tag: equip.append(f'[Scanner]\nnickname = {n}\nids_name = {ids}\nids_info = {ids}\nvolume = {vol}\nmass = 10\nrange = {ra}\ncargo_scan_range = {cs}\nlootable = false\n')
    add_good(n, pr, 'equipicon_radarjammer', ids); util.append((n, lv))
for tag, nm, ra, vt, vol, pr, lv, cul, d in TRACTOARE:
    n = f'hdd_tractor_{tag}' if tag else STD[1][0]; ids = text(nm, d, f'Reach {ra:,} m.' + loc(vol), UNUL % 'tractor beam')
    if tag: equip.append(f'[Tractor]\nnickname = {n}\nids_name = {ids}\nids_info = {ids}\nvolume = {vol}\nmass = 10\nmax_length = {ra}\nreach_speed = {vt}\ncolor = {cul}\noperating_effect = tractor_beam\ntractor_complete_snd = tractor_complete\nlootable = false\n')
    add_good(n, pr, 'equipicon_weaponupgrade', ids); util.append((n, lv))

# ---------------------------------------------------------------- NPC: motor dupa nava si nivel, cruise dupa factiune
CR = {'li': 310, 'br': 315, 'ku': 330, 'rh': 320, 'fc': 320, 'co': 310, 'gd': 325, 'no': 350, 'bh': 325, 'or': 340}
NV = {'no_fighter': 92, 'ku_dragon': 86, 'li_elite2': 84}
npc = {}; nstat = collections.Counter(); skipped = collections.Counter()
def npc_loadouts(path):
    out = []
    for b in re.split(r'(?m)^(?=\[)', rd(path)):
        nk = re.search(r'(?mi)^nickname = (\S+)', b); ar = re.search(r'(?mi)^archetype = (\S+)', b); en = re.search(r'(?mi)^equip = (ge_\w+_engine_01)[ \t]*$', b)
        if nk and nk[1].lower() in ('msn_playerloadout', 'msn_pirateplayerloadout'):
            b = re.sub(r'(?m)^equip = ge_gf1_engine_01', 'equip = hdd_eng_gf1, HpEngine01', b); b = re.sub(r'(?m)^equip = ge_fighter_power01', 'equip = hdd_pow_gf1, HpCloak01', b)
            assert 'hdd_eng_gf1' in b and 'hdd_pow_gf1' in b
        elif nk and ar and en and not nk[1].lower().startswith(('msn', 'rtc')):
            ship = ar[1].lower(); base = speeds[shipeng[ship]][0] if ship in shipeng else NV.get(ship)
            if base:
                a = re.search(r'(?mi)^equip = armor_scale_(-?\d+)', b); lv = int(a[1]) if a else 0; tier = 0 if lv <= 1 else 1 if lv <= 4 else 2
                v = round((80 + (base - 86) * .7) * (.97, 1, 1.04)[tier]) if ship != 'no_fighter' else (88, 92, 95)[tier]
                c = CR.get(nk[1][:2].lower(), 310); n = f'hdd_npc_{en[1][3:-10]}_{v}_{c}'.lower()
                if n not in npc: npc[n] = 1; add_engine(n, hdE[en[1].lower()], v, c, 5)
                b = b[:en.start(1)] + n + b[en.end(1):]; nstat[(ship, v, c)] += 1
            else: skipped[ship] += 1
        out.append(b)
    wr(path, NOTA + ''.join(out))
npc_loadouts('DATA/SHIPS/loadouts.ini'); npc_loadouts('DATA/SHIPS/loadouts_regen.ini')

# ---------------------------------------------------------------- nave: puncte de montaj
def shipfix(m):
    b = m[0]; n = re.search(r'(?mi)^nickname = (\S+)', b)[1].lower()
    if n not in shiptype: return b
    t, c = shiptype[n]; c = min(10, c + 3); last = [x for x in re.finditer(r'(?m)^hp_type = .*\n', b)][-1].end()
    pw = ''.join(f'hp_type = hp_{t}_power_special_{k}, HpCloak01\n' for k in range(c, 2, -1))
    md = ''.join(f'hp_type = hp_fighter_power_special_{k}, HpTractor_Source\n' for k in range(2 if shiptype[n][1] >= MNAVA else 1, 0, -1))
    return b[:last] + f'hp_type = {t}_engine {c}, HpEngine01\n' + pw + md + b[last:]
t0 = rd('DATA/SHIPS/shiparch.ini'); t1 = re.sub(r'(?ms)^\[Ship\].*?(?=^\[|\Z)', shipfix, t0); assert t1.count('_power_special_1, HpTractor_Source') == t1.count('_power_special_3, HpCloak01') == 31 and '_power_special_2, HpCloak01' not in t1; wr('DATA/SHIPS/shiparch.ini', NOTA + t1)

# ---------------------------------------------------------------- piete
for s in secs(HD + 'DATA/EQUIPMENT/market_ships.ini'):
    b = g(s, 'base').lower()
    for k, v, _ in s[2]:
        f = [x.strip() for x in v.split(',')]
        if k == 'marketgood' and f[0].lower() in pk and f[3] != '0':
            e, p, _c = pk[f[0].lower()]; market[b] += [(e, f[1], f[2]), (p, f[1], f[2])]
MKR = {'li': [0, 1], 'br': [0, 1, 2], 'ku': [0, 1, 2], 'rh': [1, 2, 3], 'iw': [0, 1, 2], 'bw': [2, 3], 'ew': [3, 4], 'hi': [3, 4], 'st': [4]}
bases = [g(s, 'base') for s in secs(HD + 'DATA/EQUIPMENT/market_misc.ini') if any('shield0' in v and v.split(',')[3].strip() != '0' for k, v, _ in s[2] if k == 'marketgood')]
hh = lambda *a: int(hashlib.md5('|'.join(a).encode()).hexdigest(), 16)
fac = {g(s, 'nickname').lower(): g(s, 'local_faction').lower() for s in secs(HD + 'DATA/MISSIONS/mbases.ini') if s[0] == 'mbase'}
for b in bases:
    r = b[:2].lower(); L = MKR.get(r, [0, 1]); 
    for n, i in upg:
        if i in L and (i == L[0] or hh(b, str(i)) % 3 != 0): market[b.lower()].append((n, RANK[i], -.2))
    for n in special:
        if hh(b, n) % 6 == 0: market[b.lower()].append((n, 12, 0))
    for n, i in module:
        if (0 in L, 1 in L or 2 in L, 3 in L or 4 in L)[i] and hh(b, n) % 3 != 0: market[b.lower()].append((n, [2, 9, 20][i], -.2))
    for i, n in enumerate(armor):
        if i in L or (i == 3 and 4 in L): market[b.lower()].append((n, [3, 9, 16, 24][i], -.2))
    casa, f = r in ('li', 'br', 'ku', 'rh', 'iw'), fac[b.lower()]        # scannere si raze: dupa regiune sau dupa factiunea bazei; cele standard peste tot
    UNDE = {'ge_s_scanner_01': True, 'ge_s_tractor_01': True, 'hdd_scan_deep': casa and hh(b, 'hdd_scan_deep') % 3 != 0, 'hdd_tractor_medium': casa and hh(b, 'hdd_tractor_medium') % 3 != 0,
            'hdd_scan_cargo': f == 'gd_bh_grp' or f.startswith('fc_') and f not in ('fc_j_grp', 'fc_or_grp'), 'hdd_scan_adv': r in ('bw', 'ew', 'hi', 'st'), 'hdd_tractor_heavy': f == 'fc_j_grp'}
    market[b.lower()] += [(n, lv, -.2 if lv else -1) for n, lv in util if UNDE[n]]
for b in ('li01_01_base', 'li01_02_base'): market[b] += [('hdd_eng_gf1', 0, -1), ('hdd_pow_gf1', 0, -1)]
low = {b.lower(): b for b in bases} | {g(s, 'base').lower(): g(s, 'base') for s in secs(HD + 'DATA/EQUIPMENT/market_ships.ini')}
sold = {x[0] for v in market.values() for x in v}; missing = [n for n in [x for a in pk.values() for x in a[:2]] + [u for u, _ in upg + module + util] + special + armor if n not in sold]; assert not [n for n, _ in util if n in missing], missing
wr('DATA/EQUIPMENT/hdd_market.ini', '\n'.join(f'[BaseGood]\nbase = {low[b]}\n' + ''.join(f'MarketGood = {n}, {r}, {q}, 10, 10, 0, 1\n' for n, r, q in dict.fromkeys(v)) for b, v in sorted(market.items())))
wr('DATA/EQUIPMENT/hdd_equip.ini', '; HD-Diversity: engines, powerplants, energy modules, armor, scanners, tractor beams\n' + '\n'.join(equip)); wr('DATA/EQUIPMENT/hdd_good.ini', '; HD-Diversity\n' + '\n'.join(good))

# ---------------------------------------------------------------- fisiere EXE
def sub1(t, a, b): assert t.count(a) == 1, (a, t.count(a)); return t.replace(a, b)
# in aceste fisiere instalatorul adauga doar liniile de mai jos (hdd.ps1, Add-Lines), ca optiunile jucatorului sa ramana
LINII = [('EXE\\dacom.ini', 'jflp.dll', 'inainte', 'MultiCruise.dll\t; HD-Diversity'),      # MultiCruise trebuie incarcat inainte de EngClass
         ('EXE\\dacom.ini', 'jflp.dll', 'dupa', 'HDDiversity.dll\t; HD-Diversity'),       # ajunge dupa EngClass, care e pus tot imediat dupa jflp
         ('EXE\\dacom.ini', 'jflp.dll', 'dupa', 'EngClass.dll\t; HD-Diversity'),
         ('EXE\\dacomsrv.ini', 'flplusplus.dll', 'dupa', 'MultiCruise.dll'),
         ('EXE\\freelancer.ini', 'dll = hderesources.dll', 'dupa', 'DLL = HDDResources.dll ; HD-Diversity'),
         ('EXE\\freelancer.ini', 'equipment = equipment\\weapon_equip.ini', 'dupa', '   equipment = equipment\\hdd_equip.ini'),
         ('EXE\\freelancer.ini', 'goods = equipment\\weapon_good.ini', 'dupa', '       goods = equipment\\hdd_good.ini'),
         ('EXE\\freelancer.ini', 'markets = equipment\\market_commodities.ini', 'dupa', '     markets = equipment\\hdd_market.ini')]
cheie = lambda l: ' '.join(l.split(';')[0].split()).lower()
for p in dict.fromkeys(x[0] for x in LINII):
    L = rd(p.replace('\\', '/')).split('\n')
    for _, anc, poz, lin in (x for x in LINII if x[0] == p):
        at = [i for i, l in enumerate(L) if cheie(l) == anc]; assert len(at) == 1, (p, anc, at); L.insert(at[0] + (poz == 'dupa'), lin)
    wr(p.replace('\\', '/'), '\n'.join(L))
    if 'freelancer' in p: 
        k = [cheie(l) for l in L]; k = k[k.index('[resources]') + 1:]; k = k[:next((i for i, l in enumerate(k) if l.startswith('[')), None)]
        assert [l for l in k if l.startswith('dll = ')].index('dll = hddresources.dll') == IDS // 65536 - 1
n = rd('EXE/newplayer.fl'); n = sub1(n, 'equip = ge_gf1_engine_01\n', 'equip = hdd_eng_gf1, HpEngine01\n'); wr('EXE/newplayer.fl', sub1(n, 'equip = ge_fighter_power01\n', 'equip = hdd_pow_gf1, HpCloak01\n'))
here = os.path.dirname(os.path.abspath(__file__)); shutil.copy(here + '/ec/engclass.dll', OUT + 'EXE/EngClass.dll'); shutil.copy(here + '/mcx/MultiCruise.dll', OUT + 'EXE/MultiCruise.dll')

# ---------------------------------------------------------------- DLL de texte
os.makedirs(ROOT + '/obj', exist_ok=True); o = ROOT + '/obj/'
rc = ['STRINGTABLE\nLANGUAGE 9, 1\n{'] + [f'  {i+1}, "{s}"' for i, s in enumerate(strings)] + ['}', 'LANGUAGE 9, 1']
for i, c in enumerate(cards): open(o + f'{i+1}.xml', 'wb').write(b'\xff\xfe' + ('<?xml version="1.0" encoding="UTF-16"?>' + c).encode('utf-16le')); rc.append(f'{i+1} 23 "{i+1}.xml"')
open(o + 'hdd.rc', 'w').write('\n'.join(rc) + '\n')
import glob
RCX = sorted(glob.glob('C:/Program Files (x86)/Windows Kits/10/bin/*/x86/rc.exe')); LNK = sorted(glob.glob('C:/Program Files*/Microsoft Visual Studio/*/*/VC/Tools/MSVC/*/bin/Hostx64/x86/link.exe'))
PRE = here + '/prebuilt/HDDResources.dll'; txt = json.dumps([strings, cards]); PT = here + '/prebuilt/texte.json'
if os.path.exists(PRE) and open(PT).read() == txt:      # textele nu s-au schimbat: ramane DLL-ul deja testat
    shutil.copy(PRE, OUT + 'EXE/HDDResources.dll'); print('HDDResources.dll: folosit cel compilat anterior')
elif RCX and LNK:
    subprocess.run([RCX[-1], '/nologo', '/fo', 'hdd.res', 'hdd.rc'], cwd=o, check=True)
    subprocess.run([LNK[-1], '/nologo', '/DLL', '/NOENTRY', '/MACHINE:X86', '/BREPRO', '/OUT:' + OUT + 'EXE/HDDResources.dll', 'hdd.res'], cwd=o, check=True)
    shutil.copy(OUT + 'EXE/HDDResources.dll', PRE); open(PT, 'w').write(txt)
else: sys.exit('Textele s-au schimbat, dar lipsesc rc.exe/link.exe (Visual Studio Build Tools) pentru HDDResources.dll.')

# ---------------------------------------------------------------- HDDiversity.dll: modulele nu tin loc de powerplant la decolare
HS, HD_, HH = here + '/hdd/HDDiversity.c', here + '/prebuilt/HDDiversity.dll', here + '/prebuilt/HDDiversity.sha'
hs = hashlib.sha256(open(HS, 'rb').read()).hexdigest()
if not (os.path.exists(HD_) and os.path.exists(HH) and open(HH).read() == hs):
    CL = sorted(glob.glob('C:/Program Files*/Microsoft Visual Studio/*/*/VC/Tools/MSVC/*/bin/Hostx64/x86/cl.exe'))
    K = sorted(glob.glob('C:/Program Files (x86)/Windows Kits/10/Include/*/um/windows.h'))
    if not CL or not K: sys.exit('HDDiversity.c s-a schimbat, dar lipseste cl.exe sau Windows SDK (Visual Studio Build Tools).')
    vc = os.path.abspath(CL[-1] + '/../../../..'); inc = os.path.dirname(os.path.dirname(K[-1])); lib = inc.replace('Include', 'Lib')
    env = dict(os.environ, INCLUDE=';'.join([vc + '/include'] + [inc + '/' + x for x in ('ucrt', 'um', 'shared')]), LIB=';'.join([vc + '/lib/x86', lib + '/um/x86']))
    subprocess.run([CL[-1], '/nologo', '/W3', '/O1', '/GS-', '/LD', HS, '/Fo' + o, '/Fe' + HD_, '/link', '/NODEFAULTLIB', '/ENTRY:DllMain', '/BREPRO', '/NOIMPLIB', '/NOEXP', 'kernel32.lib'], cwd=o, env=env, check=True)
    open(HH, 'w').write(hs)
shutil.copy(HD_, OUT + 'EXE/HDDiversity.dll')

json.dump({'save': [(str(crc(a)), a, str(crc(b)), b, hp, str(crc(sh))) for a, b, hp, sh in savemap], 'all': {str(crc(re.search('nickname = (.*)', x)[1])): re.search('nickname = (.*)', x)[1] for x in equip if 'hdd_npc' not in x}}, open(o + 'saves.json', 'w'))
json.dump(table, open(o + 'table.json', 'w'))
ids = [crc(re.search('nickname = (.*)', x)[1]) for x in equip]; assert len(ids) == len(set(ids))

# ---------------------------------------------------------------- pachetul de instalare
P = ROOT + '/dist/HD-Diversity/'; shutil.rmtree(P, ignore_errors=True); shutil.copytree(OUT, P + 'files'); os.makedirs(P + 'setup'); os.makedirs(P + 'licenses'); os.makedirs(P + 'source'); shutil.copy(HS, P + 'source/')
sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest().upper()
tsv = lambda n, h, rows: open(P + 'setup/' + n, 'w', newline='').write('\r\n'.join('\t'.join(map(str, r)) for r in [h] + rows) + '\r\n')
rel = sorted(os.path.relpath(os.path.join(a, x), OUT).replace('\\', '/') for a, _, c in os.walk(OUT) for x in c)
tip = lambda r: 'linii' if any(x[0] == r.replace('/', '\\') for x in LINII) else 'copie'
tsv('manifest.tsv', ['path', 'original', 'mod', 'tip'], [[r.replace('/', '\\'), sha(HD + r) if os.path.exists(HD + r) else '', sha(OUT + r), tip(r)] for r in rel])
open(P + 'setup/linii.txt', 'w', newline='').write('\r\n'.join('|'.join(x[:3]) + f'|"{x[3]}"' for x in [('path', 'ancora', 'pozitie', 'linie')] + LINII) + '\r\n')
J = json.load(open(o + 'saves.json')); tsv('motoare.tsv', ['old_hash', 'old_nick', 'new_hash', 'new_nick', 'hp', 'ship_hash', 'ship_nick'], [list(a[:6]) + [m[3]] for a, m in zip(J['save'], savemap)])
tsv('articole.tsv', ['hash', 'nick'], [[a, b] for a, b in J['all'].items()])
tsv('standard.tsv', ['hash', 'nick', 'kind'], [[crc(n), n, k] for n, k, _ in STD])        # articole din joc, nu din mod: dezinstalatorul le pune la loc
shutil.copy(here + '/pkg/hdd.ps1', P + 'setup/')
for x in os.listdir(here + '/pkg'):
    if x.endswith('.bat'): shutil.copy(here + '/pkg/' + x, P)
for a, b in ((ROOT + '/LICENSE', 'HD-Diversity-LICENSE.txt'), (HD + 'LICENSE.txt', 'HD-Edition-LICENSE.txt'), (HD + 'CREDITS.md', 'HD-Edition-CREDITS.md'), (here + '/ec/readme.txt', 'EngClass-readme.txt'), (here + '/mcx/Readme.txt', 'MultiCruise-readme.txt')): shutil.copy(a, P + 'licenses/' + b)
def tab(h, rows):
    w = [max(len(str(r[i])) for r in [h] + rows) for i in range(len(h))]
    return '\n'.join('  '.join(str(c).ljust(w[i]) if i == 0 or not str(c)[:1].isdigit() and r is not h else str(c).rjust(w[i]) for i, c in enumerate(r)).rstrip() for r in [h] + rows)
num = lambda n: f'{n:,}'
q = sorted(table, key=lambda r: (['fighter', 'elite', 'freighter'].index(r[1]), r[2], r[0]))
t1 = tab(['Ship', 'Type', 'Class', 'Speed', 'Cruise', 'Charge', 'Reserve', 'Recharge'], [[r[0], TNAME[r[1]], r[2], r[3], r[4], f'{r[5]:g} s', num(r[6]), num(r[7])] for r in q])
t2 = tab(['Level', 'Class', 'Speed', 'Cruise*', 'Engine price', 'Energy', 'Powerplant price'],
    [[f'Mk {MK[i]}', UC[i], ' / '.join(str(UV[k][i]) for k in UV), UCR[i], num(UEP[i]), ' / '.join(num(UP[k][i]) for k in UP), num(UPP[i])] for i in range(5)])
r = open(here + '/pkg/README.txt', encoding='utf8').read()
t3 = tab(['Module', 'Reserve', 'Recharge', 'Cargo', 'Price', 'Fits'], [[f'{nm} Mk {MK[i]}', f'+{c:,}', f'+{q}', v, num(pr), 'any ship' if MCL[i] == 1 else f'class {MNAVA}+'] for _, nm, _, lv in MODULE for i, (c, q, v, pr) in enumerate(lv)])
t4 = tab(['Armor', 'Toughness', 'Cargo', 'Price'], [[f'Mk {MK[i]}', f'+{round(s*100-100)}%', v, num(pr)] for i, (s, v, pr) in enumerate(ARMURI)])
t5 = tab(['Scanner', 'Range', 'Cargo scan', 'Cargo', 'Price'], [[nm, f'{ra:,} m', f'{cs:,} m', vol, num(pr)] for _, nm, ra, cs, vol, pr, *_r in SCANNERE])
t6 = tab(['Tractor beam', 'Reach', 'Reach speed', 'Cargo', 'Price'], [[nm, f'{ra:,} m', num(vt), vol, num(pr)] for _, nm, ra, vt, vol, pr, *_r in TRACTOARE])
for k, v in (('{TABLE}', t1), ('{UPGRADES}', t2), ('{MODULES}', t3), ('{ARMOR}', t4), ('{SCANNERS}', t5), ('{TRACTORS}', t6)): assert r.count(k) == 1, k; r = r.replace(k, v)
open(P + 'README.txt', 'w', encoding='ascii', newline='\r\n').write(r)
print('goods', len(good), 'npc engines', len(npc), 'bases', len(market), 'missing from market', missing, 'npc loadouts', sum(nstat.values()), 'skipped', dict(skipped))
print('baze care vand:', {n: sum(any(x[0] == n for x in v) for v in market.values()) for n, _ in util})
for r in table: print(*r)
print(sorted({(v, c) for (_, v, c) in nstat}))
