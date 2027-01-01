# doar citire: rezerva si reincarcarea navelor care au powerplant sau module HD-Diversity montate
#   python -X utf8 src/test/energie.py <pid> <secunde> <folderul jocului>
import os, sys, time, struct, ctypes as C, ctypes.wintypes as W
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from ini import secs, g
from save import crc
pid, dur = int(sys.argv[1]), float(sys.argv[2])
E = {crc(g(s, 'nickname')): s for s in secs(sys.argv[3] + '/DATA/EQUIPMENT/hdd_equip.ini') if s[0] == 'power'}
k = C.windll.kernel32; k.OpenProcess.restype = C.c_void_p; h = C.c_void_p(k.OpenProcess(0x0410 | 0x100000, False, pid))
class M(C.Structure): _fields_ = [('b', C.c_ulonglong), ('ab', C.c_ulonglong), ('ap', W.DWORD), ('p', W.DWORD), ('s', C.c_ulonglong), ('st', W.DWORD), ('pr', W.DWORD), ('t', W.DWORD), ('p2', W.DWORD)]
def rd(a, n):
    b = C.create_string_buffer(n); r = C.c_size_t(); k.ReadProcessMemory(h, C.c_void_p(a), b, C.c_size_t(n), C.byref(r)); return b.raw[:r.value]
def u(a): b = rd(a, 4); return struct.unpack('<I', b)[0] if len(b) == 4 else 0
def fl(a): b = rd(a, 4); return struct.unpack('<f', b)[0] if len(b) == 4 else 0
VT = struct.pack('<I', 0x639ca64)              # vtable CEPower
def scan():
    own = {}; a = 0; m = M()
    while a < 0xffff0000 and k.VirtualQueryEx(h, C.c_void_p(a), C.byref(m), C.c_size_t(C.sizeof(m))):
        if m.st == 0x1000 and m.t == 0x20000 and m.pr & 0xcc and not m.pr & 0x100 and m.s < 64 << 20:
            d = rd(m.b, m.s); i = d.find(VT)
            while i >= 0:
                if i % 4 == 0 and i + 16 <= len(d):
                    o, ar = struct.unpack_from('<I', d, i + 4)[0], struct.unpack_from('<I', d, i + 12)[0]; n = u(ar + 8)
                    if n in E and o: own.setdefault(o, []).append(n)
                i = d.find(VT, i + 1)
        a = m.b + m.s
    return own
last = {}; hist = {}; end = time.time() + dur; own = {}; ts = 0
print(time.strftime('%H:%M:%S'), 'pornit', flush=True)
while time.time() < end:
    if k.WaitForSingleObject(h, 0) == 0: print(time.strftime('%H:%M:%S'), 'jocul s-a inchis', flush=True); break
    if time.time() - ts > 6:
        ts = time.time(); own = scan()
    for o, L in own.items():
        mx, p = fl(o + 0x19c), fl(o + 0x198); nm = tuple(sorted(g(E[n], 'nickname') for n in L))
        cap, rate = sum(float(g(E[n], 'capacity')) for n in L), sum(float(g(E[n], 'charge_rate')) for n in L)
        if last.get(o) != (nm, round(mx)):
            last[o] = (nm, round(mx)); print(time.strftime('%H:%M:%S'), hex(o), 'montate', nm, '| rezerva in joc', round(mx), '| suma asteptata', round(cap), '| reincarcare asteptata', rate, flush=True)
        t = time.time(); q = hist.get(o)
        # masoara reincarcarea doar cand energia creste si nu e plina
        if q and q[2] == nm and p > q[1] + 1 and p < mx * .98 and t - q[0] < 1.5:
            r = (p - q[1]) / (t - q[0]); b = hist.setdefault(('max', o, nm), [0, 0]); b[1] += 1
            if r > b[0] + 1: b[0] = r; print(time.strftime('%H:%M:%S'), hex(o), 'reincarcare masurata', round(r, 1), 'din', rate, flush=True)
        hist[o] = (t, p, nm)
    time.sleep(.5)
print(time.strftime('%H:%M:%S'), 'gata', flush=True)
