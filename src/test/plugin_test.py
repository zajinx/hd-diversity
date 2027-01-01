"""Ruleaza codul compilat al lui HDDiversity.dll intr-un procesor emulat (Unicorn), fara joc si fara vreun program nativ, si verifica cele trei lucruri
   pe care le schimba in memorie: verificarea de la lansare din Freelancer.exe, cele sapte cautari din EngClass.dll si impingerea motoarelor din Common.dll.
   Foloseste EXE/Freelancer.exe si EXE/Common.dll din jocul curat (HDD_GAME), src/ec/engclass.dll si octetii expected[] din src/hdd/HDDiversity.c.
   Cere pachetele Python unicorn si pefile (pip install unicorn pefile). Le cauta intai in instalarea normala, apoi in folderul din HDD_PYLIB;
   daca lipsesc, scrie SKIP si iese cu codul 2. Altfel codul e 0 cand toate verificarile trec si 1 cand nu.
   python -X utf8 src/test/plugin_test.py [HDDiversity.dll de verificat]          (implicit cel din dist/HD-Diversity)"""
import os, re, sys, struct, hashlib
if os.environ.get('HDD_PYLIB'): sys.path.append(os.environ['HDD_PYLIB'])          # la coada: instalarea normala are intaietate
try: import pefile, unicorn as U, unicorn.x86_const as X
except ImportError as e: print(f'SKIP lipseste pachetul Python {e.name or e}: pip install unicorn pefile (sau pune in HDD_PYLIB folderul in care sunt)'); sys.exit(2)
RAD = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'))
if not os.environ.get('HDD_GAME'): sys.exit('HDD_GAME nu e setat: trebuie sa fie copia curata a jocului. Nu ghicesc folderul.')
if len(sys.argv) > 2: sys.exit(__doc__)
F_CO = os.path.join(os.environ['HDD_GAME'], 'EXE', 'Common.dll')
F_FL, F_EC, F_SURSA = os.path.join(os.environ['HDD_GAME'], 'EXE', 'Freelancer.exe'), RAD + '/src/ec/engclass.dll', RAD + '/src/hdd/HDDiversity.c'
F_HDD = os.path.abspath(sys.argv[1] if len(sys.argv) == 2 else RAD + '/dist/HD-Diversity/files/EXE/HDDiversity.dll')
for f in (F_FL, F_CO, F_EC, F_SURSA, F_HDD):
    if not os.path.isfile(f): sys.exit(f'lipseste {f}')

rez = []
def ok(nume, cond, valori=''): print('OK  ' if cond else 'FAIL', nume, f'| {valori}' if valori else '', flush=True); rez.append(bool(cond))
def gata(): print(f'OK {sum(rez)}  FAIL {len(rez) - sum(rez)}'); sys.exit(not all(rez))
def hx(L): return '[' + ', '.join(f'{x:#x}' for x in L) + ']'
u32 = lambda b, o=0: struct.unpack_from('<I', b, o)[0]
class Nesimulat(Exception): pass          # pluginul cere Windows-ului ceva ce testul nu stie sa simuleze: testul se opreste, nu ghiceste

# ---------------------------------------------------------------- adrese
APEL = bytes.fromhex('3eff153c605c00'); LOCURI = (0x10a3, 0x10dc, 0x111f, 0x115e, 0x119d, 0x11dd, 0x121a)          # call dword ptr ds:[5c603c] in EngClass
SLOT, VERIF, SALT, DUPA = 0x5c603c, 0x44231b, 0x442333, 0x442338          # importul GetEquipment; cei 29 de octeti verificati; saltul scris; unde continua jocul
B_HDD, STIVA, DATE, FALSE = 0x20000000, 0x100000, 0x30000000, 0x70000000  # Freelancer.exe si EngClass.dll stau la baza lor, 0x400000 si 0x10000000
SP = STIVA + 0x8000; STOP = FALSE + 0xff0                                 # STOP: adresa de intoarcere a fiecarei functii rulate
LISTA, OBIECT, VTABLE = DATE, DATE + 0x1000, DATE + 0x2000; ID = 0x12345678
MIZERIE = 0xcdcdcdcd                                                      # ce lasa functiile false in ecx si edx, pe care si cele adevarate le pot strica
IMPINGE, SLOT_M, VT_M = 0x6296430, 0x639ce4c, 0x639ce6c                      # CEEngine::do_simulation_controller, locul lui in tabela, tabela de functii a motorului
NAVA, MOTOARE = DATE + 0x1000, DATE + 0x2000                              # obiecte facute de test pentru F (nava si pana la 3 motoare)
PERM = {0x01: 0, 0x02: 1, 0x04: 3, 0x08: 3, 0x10: 5, 0x20: 5, 0x40: 7, 0x80: 7}          # PAGE_* -> UC_PROT_* (1 citire, 2 scriere, 4 executie)

class Imagine:          # un exe/dll asa cum il pune Windows in memorie la adresa data (implicit cea preferata)
    def __init__(s, cale, baza=None):
        d = open(cale, 'rb').read(); pe = pefile.PE(data=d); o = pe.OPTIONAL_HEADER; assert pe.FILE_HEADER.Machine == 0x14c, cale
        s.baza, s.start, sus = baza or o.ImageBase, o.AddressOfEntryPoint, lambda n: (n + 4095) & ~4095
        s.mem = bytearray(sus(o.SizeOfImage)); s.mem[:o.SizeOfHeaders] = d[:o.SizeOfHeaders]; s.prot = [(0, sus(o.SizeOfHeaders), 0x02)]
        for x in pe.sections:
            v, n, c = x.VirtualAddress, sus(x.Misc_VirtualSize), x.Characteristics; r = x.get_data()[:n]; s.mem[v:v + len(r)] = r
            s.prot.append((v, n, {(0, 0): 0x02, (1, 0): 0x20, (0, 1): 0x08, (1, 1): 0x80}[c >> 29 & 1, c >> 31 & 1]))
        if s.baza != o.ImageBase:
            for r in (r for b in pe.DIRECTORY_ENTRY_BASERELOC for r in b.entries if r.type):
                assert r.type == 3, f'relocare de tip {r.type} in {cale}'; struct.pack_into('<I', s.mem, r.rva, (u32(s.mem, r.rva) + s.baza - o.ImageBase) & 0xffffffff)
        s.importuri = [(s.baza + i.address - o.ImageBase, x.dll.decode().lower(), i.name.decode() if i.name else f'#{i.ordinal}')
                       for x in getattr(pe, 'DIRECTORY_ENTRY_IMPORT', []) for i in x.imports]
    def __contains__(s, a): return s.baza <= a < s.baza + len(s.mem)
FL, CO, EC, HDD = Imagine(F_FL), Imagine(F_CO), Imagine(F_EC), Imagine(F_HDD, B_HDD); assert (FL.baza, CO.baza, EC.baza) == (0x400000, 0x6260000, 0x10000000)

class Emu:              # imaginile proaspat puse in memorie, plus stiva, datele testului si functiile false
    def __init__(s, engclass=True):
        s.uc = U.Uc(U.UC_ARCH_X86, U.UC_MODE_32); s.aloc, s.prot, s.fals = [], {}, {}; s.engclass = engclass; s.cautari, s.pb, s.nesimulat = [], '', ''; s.raspuns = s.hp = 0
        for i in (FL, CO, HDD) + ((EC,) if engclass else ()): s.pune(i.baza, bytes(i.mem), 0x1000000, 0x80, i.prot)
        for b, n in ((STIVA, 0x10000), (DATE, 0x3000)): s.pune(b, bytes(n), 0x20000, 0x04, [(0, n, 0x04)])
        s.pune(FALSE, b'\xcc' * 4096, 0x20000, 0x20, [(0, 4096, 0x20)])
        for slot, dll, nume in HDD.importuri: s.uc.mem_write(slot, struct.pack('<I', s.functie(nume, *(s.WINDOWS.get(nume, (0, None)) if dll == 'kernel32.dll' else (0, None)))))
        s.lookup = s.functie('GetEquipment', 1, Emu.GetEquipment, cdecl=True); s.uc.mem_write(SLOT, struct.pack('<I', s.lookup))
        alta = s.functie('alta metoda virtuala a obiectului', 0, None); s.uc.mem_write(VTABLE, struct.pack('<I', alta) * 64)
        s.uc.mem_write(VTABLE + 0x18, struct.pack('<I', s.functie('get_hp_type', 0, Emu.get_hp_type))); s.uc.mem_write(OBIECT, struct.pack('<I', VTABLE))
        s.uc.hook_add(U.UC_HOOK_CODE, s.la_functie, begin=FALSE, end=STOP - 1); s.uc.hook_add(U.UC_HOOK_MEM_INVALID, s.la_acces_gresit)
    def pune(s, baza, date, tip, prot0, prot):
        s.uc.mem_map(baza, len(date), 0); s.uc.mem_write(baza, date); s.aloc.append((baza, len(date), tip, prot0)); s.prot.update({p: 0x01 for p in range(baza, baza + len(date), 4096)})
        for o, n, p in prot: s.protejeaza(baza + o, n, p)
    def protejeaza(s, a, n, p): s.uc.mem_protect(a, n, PERM[p]); s.prot.update({x: p for x in range(a, a + n, 4096)})
    def citeste(s, a, n): return bytes(s.uc.mem_read(a, n))
    def dw(s, a): return u32(s.citeste(a, 4))
    def reg(s, n): return s.uc.reg_read(getattr(X, 'UC_X86_REG_' + n.upper()))
    def reg_scrie(s, **r):
        for n, v in r.items(): s.uc.reg_write(getattr(X, 'UC_X86_REG_' + n.upper()), v)

    # functiile false: cod adevarat "ret n" (curata stiva ca stdcall, sau deloc la cdecl); inainte de el, la_functie calculeaza raspunsul
    def functie(s, nume, args, f, cdecl=False):
        a = FALSE + 16 * len(s.fals); s.fals[a] = (nume, args, f); s.uc.mem_write(a, b'\xc2' + struct.pack('<H', 0 if cdecl else 4 * args)); return a
    def la_functie(s, uc, adr, n, _):
        nume, args, f = s.fals.get(adr, (f'cod la {adr:#x}', 0, None)); sp = s.reg('esp')
        try:
            if not f: raise Nesimulat(f'{nume} (intoarcere la {s.dw(sp):#x})')
            s.reg_scrie(eax=f(s, *(s.dw(sp + 4 + 4 * i) for i in range(args))), ecx=MIZERIE, edx=MIZERIE)
        except Nesimulat as e: s.nesimulat = str(e); uc.emu_stop()
    def la_acces_gresit(s, uc, fel, adr, n, v, _): s.pb = s.pb or f'acces nepermis la {adr:#x}'; return False
    def alocare(s, a): return next((x for x in s.aloc if x[0] <= a < x[0] + x[1]), None)
    def se_poate_scrie(s, a, n): return all(PERM[s.prot.get(p, 0x01)] & 2 for p in range(a & ~4095, a + n, 4096))
    def GetModuleHandleA(s, nume):
        if not nume: return FL.baza
        t = b''
        while not t.endswith(b'\0'): t += s.citeste(nume + len(t), 1)
        t = t[:-1].decode('latin1'); m = {'freelancer.exe': FL.baza, 'common.dll': CO.baza, 'hddiversity.dll': HDD.baza, 'engclass.dll': EC.baza if s.engclass else 0}; n = t.lower() + ('' if '.' in t else '.dll')
        if n not in m: raise Nesimulat(f'GetModuleHandleA("{t}")')
        return m[n]
    def VirtualQuery(s, a, buf, n):
        if n < 28 or a >= 0x7fff0000 or not s.se_poate_scrie(buf, 28): return 0
        p = a & ~4095; x = s.alocare(a)
        if x:
            q = p
            while q < x[0] + x[1] and s.prot[q] == s.prot[p]: q += 4096
            r = (p, x[0], x[3], q - p, 0x1000, s.prot[p], x[2])          # MEM_COMMIT
        else: r = (p, 0, 0, min([y[0] for y in s.aloc if y[0] > p] + [0x7fff0000]) - p, 0x10000, 0x01, 0)          # MEM_FREE
        s.uc.mem_write(buf, struct.pack('<7I', *r)); return 28
    def VirtualProtect(s, a, n, nou, vechi):
        x = s.alocare(a); p = a & ~4095
        if not x or not n or a + n > x[0] + x[1] or nou not in PERM or not s.se_poate_scrie(vechi, 4): return 0
        v = s.prot[p]; s.protejeaza(p, (a + n + 4095 & ~4095) - p, nou); s.uc.mem_write(vechi, struct.pack('<I', v)); return 1
    def FlushInstructionCache(s, proces, a, n): return int(proces == 0xffffffff)
    def DisableThreadLibraryCalls(s, inst): return int(inst == HDD.baza)
    def GetCurrentProcess(s): return 0xffffffff
    WINDOWS = {f.__name__: (n, f) for n, f in ((1, GetModuleHandleA), (3, VirtualQuery), (4, VirtualProtect), (3, FlushInstructionCache), (1, DisableThreadLibraryCalls), (0, GetCurrentProcess))}
    def GetEquipment(s, id): s.cautari.append(id); return s.raspuns if id else 0          # jocul nu are obiect cu id 0
    def get_hp_type(s):
        if s.reg('ecx') != OBIECT: s.pb = f'get_hp_type cu this = {s.reg("ecx"):#x}'
        return s.hp

    def ruleaza(s, de_la, pana_la, limita=1000, **reg):          # intoarce '' sau ce a mers prost si unde
        s.pb = ''; s.cautari = []; s.reg_scrie(**reg); s.uc.ctl_flush_tb()
        try: s.uc.emu_start(de_la, pana_la, count=limita)
        except U.UcError as e: s.pb = f'{s.pb or e}, instructiunea de la {s.reg("eip"):#x}'
        if s.nesimulat: ok('pluginul cere doar functii simulate de test', False, f'nesimulat: {s.nesimulat}'); gata()
        if not s.pb and s.reg('eip') != pana_la: s.pb = f'nu a ajuns la {pana_la:#x} in {limita} instructiuni, e la {s.reg("eip"):#x}'
        return s.pb
    def dllmain(s):
        s.fl, s.co, s.ec = s.poza(FL), s.poza(CO), s.engclass and s.poza(EC); s.uc.mem_write(SP - 16, struct.pack('<4I', STOP, HDD.baza, 1, 0))          # intoarcerea, instance, DLL_PROCESS_ATTACH, 0
        s.err = s.ruleaza(HDD.baza + HDD.start, STOP, 100000, esp=SP - 16); s.eax, s.esp = s.reg('eax'), s.reg('esp') - SP; return s
    def poza(s, i): return s.citeste(i.baza, len(i.mem))
    def schimbate(s, i):          # adresele octetilor schimbati de la inceputul lui DllMain
        a, b = s.fl if i is FL else s.co if i is CO else s.ec, s.poza(i); return [i.baza + n for p in range(0, len(a), 4096) if a[p:p + 4096] != b[p:p + 4096] for n in range(p, p + 4096) if a[n] != b[n]]

    def stub(s, fila, id, raspuns=0, hp=0):          # functia de la EngClass+0x10d0
        s.raspuns, s.hp = raspuns, hp; s.uc.mem_write(LISTA, b'\x07' * 0x400); s.uc.mem_write(LISTA + 0x32c, struct.pack('<I', fila)); s.uc.mem_write(SP - 4, struct.pack('<I', STOP))
        r = dict(ebx=0x11111111, esi=LISTA, edi=0x33333333, ebp=0x55555555); e = s.ruleaza(EC.baza + 0x10d0, STOP, eax=MIZERIE, ecx=MIZERIE, edx=id, esp=SP - 4, **r)
        s.stricate = [f'{n} {s.reg(n):#x} in loc de {v:#x}' for n, v in dict(r, esp=SP).items() if s.reg(n) != v] + ([e] if e else [])
        return s.reg('eax'), s.cautari, e

    def impinge(s, motoare):          # motoare: (hp_type, pornit, cruise) in ordinea din lista navei; care dintre ele ajung la functia jocului care impinge
        # lista, parcurgerea ei si "e pornit?" sunt codul adevarat din Common.dll; numai functia care impinge e inlocuita cu "ret 8", ca sa se vada cine ajunge la ea
        L = NAVA + 0x800; s.uc.mem_write(NAVA, bytes(0x1000)); s.uc.mem_write(MOTOARE, bytes(0x1000)); w = lambda a, *v: s.uc.mem_write(a, struct.pack(f'<{len(v)}I', *v))
        w(NAVA + 0x4c, 0x503); w(NAVA + 0xe4 + 8, L, len(motoare)); E = [MOTOARE + 0x200 * i for i in range(len(motoare))]; N = [L + 16 * (i + 1) for i in range(len(E))]
        for n, urm in zip([L] + N, N + [L]): w(n, urm)
        for e, n, (tip, pornit, cruise) in zip(E, N, motoare):
            w(n + 8, e); w(e, VT_M, NAVA, 0, e + 0x100); w(e + 0x14, 0x20000); s.uc.mem_write(e + 0x10, bytes([pornit])); s.uc.mem_write(e + 0x54, bytes([cruise])); w(e + 0x20, SLOT_M - 0x10)
            w(e + 0x38, e + 0x180, e + 0x180 + 60); s.uc.mem_write(e + 0x100 + 0x6f, bytes([tip]))
        s.uc.mem_write(IMPINGE, b'\xc2\x08\x00'); R, V = [], []; h = s.uc.hook_add(U.UC_HOOK_CODE, lambda uc, a, n, _: V.append((s.reg('ecx') - 0x20, s.dw(s.reg('esp') + 4), s.dw(s.reg('esp') + 8))), begin=IMPINGE, end=IMPINGE)
        r = dict(ebx=0x11111111, esi=0x22222222, edi=0x33333333, ebp=0x55555555); s.stricate = []
        for i, e in enumerate(E):
            V.clear(); w(SP - 12, STOP, 0xaaaa, 0xbbbb); p = s.ruleaza(s.dw(SLOT_M), STOP, ecx=e + 0x20, edx=MIZERIE, eax=MIZERIE, esp=SP - 12, **r)
            s.stricate += [f'motorul {i}: {n} {s.reg(n):#x}' for n, v in dict(r, esp=SP).items() if s.reg(n) != v] + ([p] if p else []) + ([f'motorul {i}: apel gresit {V}'] if V and V != [(e, 0xaaaa, 0xbbbb)] else [])
            if V: R.append(i)
        s.uc.hook_del(h); return R

# ---------------------------------------------------------------- verificari folosite in mai multe scenarii
def verif_stub(nume, m, args, eax, cautari): r = m.stub(*args); ok(nume, r == (eax, cautari, ''), f'eax {r[0]:#x}, cautari {hx(r[1])}' + (f', {r[2]}' if r[2] else ''))
def eroare(m): return f', DllMain: {m.err}' if m.err else ''
def redirectare(m):          # B1
    inc = [m.citeste(EC.baza + a, 3) for a in LOCURI]; op = [m.dw(EC.baza + a + 3) for a in LOCURI]; tinta = m.dw(op[0]) if op[0] in HDD and op[0] + 3 in HDD else None
    alt = [a for a in m.schimbate(EC) if not any(l + 3 <= a - EC.baza < l + 7 for l in LOCURI)]
    return (not m.err and set(inc) == {APEL[:3]} and len(set(op)) == 1 and op[0] != SLOT and tinta is not None and tinta in HDD and not alt,
            f'inceput {"/".join(sorted({x.hex(" ") for x in inc}))}, operanzi {hx(sorted(set(op)))}, acolo e {"-" if tinta is None else hex(tinta)}, alti octeti schimbati {hx(alt[:8])}' + eroare(m))
def lansare(m):              # B8
    b = m.citeste(SALT, 5); tinta = DUPA + u32(b, 1) & 0xffffffff; alt = [a for a in m.schimbate(FL) if not SALT <= a < DUPA]; slot = m.dw(SLOT)
    return (not m.err and b[0] == 0xe9 and tinta in HDD and not alt and slot == m.lookup,
            f'{SALT:#x}: {b.hex(" ")}' + (f' -> {tinta:#x}' if b[0] == 0xe9 else '') + f', alti octeti schimbati {hx(alt[:8])}, [{SLOT:#x}] = {slot:#x} (pus de test: {m.lookup:#x})' + eroare(m))
def motor(m):                # F1
    t = m.dw(SLOT_M); alt = [a for a in m.schimbate(CO) if not SLOT_M <= a < SLOT_M + 4]
    return not m.err and t in HDD and not alt, f'[{SLOT_M:#x}] = {t:#x}, alti octeti schimbati {hx(alt[:8])}' + eroare(m)
def neatins(m, i): x = m.schimbate(i); return not m.err and not x, f'octeti schimbati {hx(x[:8])}' + eroare(m)

print('Plugin verificat:', F_HDD, 'SHA-256', hashlib.sha256(open(F_HDD, 'rb').read()).hexdigest()); print(f'Adrese: HDDiversity.dll {HDD.baza:#x}, EngClass.dll {EC.baza:#x}, Freelancer.exe {FL.baza:#x}')

# ---------------------------------------------------------------- A: fara plugin
m = Emu(); x = {m.citeste(EC.baza + a, 7) for a in LOCURI}
ok('A1  fara plugin: cele 7 apeluri din EngClass sunt cele originale', x == {APEL}, ' / '.join(b.hex(' ') for b in sorted(x)))
verif_stub('A2  fara plugin (greseala): fila 3, id 0: cautarea E facuta, cu id 0; rezultat 3', m, (3, 0), 3, [0])
x = bytes(int(h, 16) for h in re.findall(r'0x([0-9a-fA-F]{2})\b', re.sub(r'/\*.*?\*/', '', re.search(r'\bexpected\[\]\s*=\s*\{(.*?)\};', open(F_SURSA, encoding='latin1').read(), re.S)[1], flags=re.S)))
ok(f'A3  cei 29 de octeti de la {VERIF:#x} din Freelancer.exe sunt expected[] din HDDiversity.c', len(x) == 29 and m.citeste(VERIF, 29) == x, f'joc {m.citeste(VERIF, 29).hex(" ")}, sursa {x.hex(" ")}')

# ---------------------------------------------------------------- B: normal
m = Emu().dllmain()
ok('B0  DllMain intoarce 1 si curata stiva ca stdcall cu 3 argumente', not m.err and (m.eax, m.esp) == (1, 0), f'eax {m.eax:#x}, esp fata de cel asteptat {m.esp:+d}' + eroare(m))
ok('B1  cele 7 apeluri trec prin HDDiversity.dll, restul lui EngClass e neatins', *redirectare(m))
strica = []
for nume, *a in (('B2  fila 3, id 0: cautarea nu e facuta; rezultat 3', (3, 0), 3, []), (f'B3  fila 3, id {ID:#x}, hp_type 0x43: o cautare; rezultat 0', (3, ID, OBIECT, 0x43), 0, [ID]),
                 (f'B4  fila 3, id {ID:#x}, hp_type 0x10: o cautare; rezultat 3', (3, ID, OBIECT, 0x10), 3, [ID]), (f'B5  fila 3, id {ID:#x}, obiect inexistent: o cautare; rezultat 3', (3, ID), 3, [ID]),
                 ('B6  fila 1, id 0: cautarea nu e facuta; rezultat 1', (1, 0), 1, [])):
    verif_stub(nume, m, *a); strica += [f'{nume[:2]}: {x}' for x in m.stricate]
ok('B7  dupa fiecare din B2..B6: esp, ebx, esi, edi, ebp ca inainte', not strica, '; '.join(strica) or 'neschimbate')
ok('B8  saltul de la lansare duce in HDDiversity.dll, restul lui Freelancer.exe e neatins', *lansare(m))
for t, steag in ((0x43, 0), (0x44, 0), (0x42, 1), (0x45, 1), (0x00, 1)):          # restul obiectului are valoarea opusa, ca sa se vada o citire din alt loc
    m.uc.mem_write(OBIECT, bytes([0x43 if steag else 0]) * 0x100); m.uc.mem_write(OBIECT + 0x6f, bytes([t])); m.uc.mem_write(SP, bytes(32))
    e = m.ruleaza(SALT, DUPA, ecx=OBIECT, esp=SP); st, d = m.citeste(SP, 32), m.reg('esp') - SP; alt = [n for n in range(32) if n != 0xe and st[n]]
    ok(f'B9  lansare, tipul {t:#04x}: steagul {"devine 1" if steag else "ramane 0"}, continua la {DUPA:#x}', not e and st[0xe] == steag and not alt and d == 0, f'steag {st[0xe]}, esp {d:+d}' + (f', scris si la esp+{hx(alt)}' if alt else '') + (f', {e}' if e else ''))
m.uc.mem_write(OBIECT, struct.pack('<I', VTABLE)); m.raspuns = OBIECT
for a in LOCURI:
    r = []
    for id in (0, ID): m.uc.mem_write(SP, struct.pack('<I', id)); e = m.ruleaza(EC.baza + a, EC.baza + a + 7, eax=MIZERIE, ecx=MIZERIE, edx=MIZERIE, esp=SP); r.append((m.cautari, m.reg('eax'), m.reg('esp') - SP, e))
    ok(f'B10 apelul de la {a:#x}: id 0 fara cautare si eax 0; id {ID:#x} cu cautare', r == [([], 0, 0, ''), ([ID], OBIECT, 0, '')], '; '.join(f'cautari {hx(c)}, eax {x:#x}, esp {d:+d}' + (f', {e}' if e else '') for c, x, d, e in r))

# ---------------------------------------------------------------- F: o nava cu doua motoare. Jocul numara rezistenta si opreste (tasta Z) numai primul motor din lista
ok('F1  impingerea motoarelor trece prin HDDiversity.dll, restul lui Common.dll e neatins', *motor(m)); ok('F2  paginile din Common.dll au protectia de dinainte', m.prot[SLOT_M & ~4095] == Emu().prot[SLOT_M & ~4095], f'{m.prot[SLOT_M & ~4095]:#x}')
V, N = 0, 0x6b; strica = []          # V: motor al jocului, fara hp_type; N: motor al modului (hp_elite_engine_special_1)
for nume, mot, asteptat in (('un motor al modului, pornit', [(N, 1, 0)], [0]), ('un motor al modului, oprit: decide jocul', [(N, 0, 0)], [0]), ('un motor al modului, cruise', [(N, 1, 1)], [0]), ('un motor al jocului (nava NPC)', [(V, 1, 0)], [0]),
                            ('vechi + nou, pornite: numai cel nou', [(V, 1, 0), (N, 1, 0)], [1]), ('vechi + nou, Z: niciunul', [(V, 0, 0), (N, 1, 0)], []), ('vechi + nou, cruise: cel pe care il foloseste jocul', [(V, 1, 1), (N, 1, 0)], [0]),
                            ('nou + vechi, pornite: numai cel nou', [(N, 1, 0), (V, 1, 0)], [0]), ('nou + vechi, Z: niciunul', [(N, 0, 0), (V, 1, 0)], []), ('nou + vechi, cruise', [(N, 1, 1), (V, 1, 0)], [0]),
                            ('doua ale jocului: primul', [(V, 1, 0), (V, 1, 0)], [0]), ('doua ale jocului, Z: niciunul', [(V, 0, 0), (V, 1, 0)], []), ('hp_type de powerplant (0x60) nu e motor al modului', [(V, 1, 0), (0x60, 1, 0)], [0]),
                            ('hp_type 0x61 si 0x7e sunt', [(V, 1, 0), (0x61, 1, 0)], [1]), ('hp_type 0x7e', [(V, 1, 0), (0x7e, 1, 0)], [1]), ('hp_type 0x7f nu e', [(V, 1, 0), (0x7f, 1, 0)], [0]), ('trei motoare: unul singur', [(V, 1, 0), (V, 1, 0), (N, 1, 0)], [2]), ('trei motoare, Z', [(V, 0, 0), (N, 1, 0), (N, 1, 0)], [])):
    r = m.impinge(mot); ok(f'F3  {nume}', r == asteptat and not m.stricate, f'imping {r}, asteptat {asteptat}'); strica += m.stricate
ok('F4  dupa fiecare: esp (ret 8), ebx, esi, edi, ebp ca inainte, argumentele ajung neschimbate', not strica, '; '.join(strica[:4]) or 'neschimbate')

# ---------------------------------------------------------------- C, D, E: ceva nu e cum trebuie
m = Emu(); m.uc.mem_write(EC.baza + 0x119d + 6, b'\x01'); m.dllmain()          # ultimul octet al apelului: se vede numai daca se compara tot
ok('C1  un apel din EngClass difera: EngClass ramane neatins', *neatins(m, EC)); ok('C2  un apel din EngClass difera: saltul de la lansare e pus', *lansare(m))
m = Emu(); m.uc.mem_write(VERIF, bytes([m.citeste(VERIF, 1)[0] ^ 0xff])); m.dllmain()          # primul octet, in afara celor 5 care s-ar scrie
ok('D1  un octet de la lansare difera: Freelancer.exe ramane neatins', *neatins(m, FL))
(c, v), r = redirectare(m), m.stub(3, 0); ok('D2  un octet de la lansare difera: cele 7 apeluri sunt redirectate, id 0 nu e cautat', c and r == (3, [], ''), f'{v}; stub: eax {r[0]:#x}, cautari {hx(r[1])}' + (f', {r[2]}' if r[2] else ''))
for a, nume in ((IMPINGE, 'functia care impinge'), (0x629b440, 'parcurgerea listei'), (0x62b374b, 'locul listei in nava'), (SLOT_M, 'tabela')):
    m = Emu(); m.uc.mem_write(a, bytes([m.citeste(a, 1)[0] ^ 0xff])); m.dllmain(); ok(f'D3  {nume} difera in Common.dll: Common.dll ramane neatins', *neatins(m, CO)); ok(f'D4  {nume} difera: saltul de la lansare e pus', *lansare(m))
m = Emu(engclass=False).dllmain(); c, v = lansare(m); ok('E1  fara EngClass.dll: DllMain intoarce 1, saltul de la lansare e pus', c and m.eax == 1, f'eax {m.eax:#x}, {v}')
gata()
