import sys,struct,ctypes as C,ctypes.wintypes as W
import os; sys.path.insert(0,os.path.join(os.path.dirname(os.path.abspath(__file__)),'..')); from ini import secs,g; from save import crc
VT=((0x6399aac,'engine'),(0x63998f4,'power'),(0x6399920,'scanner'),(0x6399978,'tractor'))   # vtable arhetip in common.dll
ST={'scanner':(('range',0x74),('cargo_scan_range',0x78)),'tractor':(('max_length',0x70),('reach_speed',0x74))}   # fara hp_type; offseturile din common.dll
KEYS={'engine':['max_force','linear_drag','cruise_charge_time']}
types=['fighter_power','elite_power','freighter_power','fighter_engine','elite_engine','freighter_engine']
def cauta(blobs):          # {(fel,id): primii 0x100 octeti ai obiectului}
    found={}
    for b,d in blobs:
        for v,t in VT:
            v=struct.pack('<I',v); i=d.find(v)
            while i>=0:
                if i%4==0 and i+0x100<=len(d):
                    o=d[i:i+0x100]; found[(t,struct.unpack_from('<I',o,8)[0])]=o
                i=d.find(v,i+1)
    return found
def valori(s,o,rez):       # scanner/tractor: OK = la offsetul ei, WARN = in alta parte in 0x40-0x100, FAIL = nicaieri; intoarce cheile cu FAIL
    nk=g(s,'nickname')
    for q,p in ST[s[0]]:
        w=float(g(s,q)); la=[j for j in range(0x40,0x100,4) if o and abs(struct.unpack_from('<f',o,j)[0]-w)<.01]; r=rez[(nk,q)]='OK' if p in la else 'WARN' if la else 'FAIL'
        if o and r!='OK': print(r,nk,q,f'{w:g}','gasit la '+', '.join(map(hex,la)) if la else 'negasit',f'| la {p:#x} e {struct.unpack_from("<f",o,p)[0]:g}')
    return [q for q,_ in ST[s[0]] if rez[(nk,q)]=='FAIL']
def numara(rez): v=list(rez.values()); return ' '.join(f'{r} {v.count(r)}' for r in ('OK','WARN','FAIL'))
def verifica(want,found):  # intoarce cate a verificat, {nickname: 'LIPSA' sau cheile care nu se potrivesc} si, la scannere si tractoare, {(nickname,cheie): OK/WARN/FAIL}; WARN nu e problema
    n=0;pb={};rez={}
    for i,s in want.items():
        if s[0]=='armor': continue
        o=found.get((s[0],i)); n+=1; nk=g(s,'nickname')
        miss=valori(s,o,rez) if s[0] in ST else None
        if not o: print('LIPSA',nk); pb[nk]='LIPSA'; continue
        if s[0] in ST:
            if miss: pb[nk]=miss
            continue
        hp=g(s,'hp_type'); x=o[0x6f]; got=f'hp_{types[(x-0x43)//10]}_special_{(x-0x43)%10+1}' if x>=0x43 else None
        fl=[struct.unpack_from('<f',o,j)[0] for j in range(0x40,0x100,4)]
        keys=KEYS.get(s[0],['capacity','charge_rate','thrust_capacity','thrust_charge_rate'])
        miss=[q for q in keys if not any(abs(f-float(g(s,q)))<.01 for f in fl)]
        if got!=hp or miss: pb[nk]=miss; print('DIFERIT',nk,hp,got,miss)
    return n,pb,rez
if os.environ.get('HDD_MEM_SELFTEST')=='1':   # fara joc, PID sau folder: obiecte false trecute prin aceleasi cauta() si verifica()
    def sec(t,n,**v): return [t,0,[('nickname',n,0)]+[(a,str(b),0) for a,b in v.items()]]
    def ob(v,n,*f):  # floaturile de la 0x70 in sus; 0x6f=0xff: la scanner/tractor octetul acela nu e hp_type
        o=bytearray(0x100); struct.pack_into('<I',o,0,v); struct.pack_into('<I',o,8,crc(n)); o[0x6f]=0xff; struct.pack_into(f'<{len(f)}f',o,0x70,*f); return bytes(o)
    # sectiunea, obiectul din memorie, ce trebuie sa iasa pentru cele doua valori, problema raportata
    T=[(sec('scanner','hdd_scan_deep',range=5000,cargo_scan_range=2000),ob(0x6399920,'hdd_scan_deep',0,5000,2000),('OK','OK'),None),
       (sec('tractor','hdd_tractor_medium',max_length=2200,reach_speed=3000),ob(0x6399978,'hdd_tractor_medium',2200,3000),('OK','OK'),None),
       (sec('scanner','hdd_scan_swap',range=8500,cargo_scan_range=4500),ob(0x6399920,'hdd_scan_swap',0,4500,8500),('WARN','WARN'),None),         # valorile inversate
       (sec('tractor','hdd_tractor_mutat',max_length=2600,reach_speed=3600),ob(0x6399978,'hdd_tractor_mutat',2600,0,0,3600),('OK','WARN'),None),  # reach_speed la 0x7c
       (sec('scanner','hdd_scan_adv',range=8500,cargo_scan_range=4500),ob(0x6399920,'hdd_scan_adv',0,8400,4500),('FAIL','OK'),['range']),          # range gresit
       (sec('tractor','hdd_tractor_heavy',max_length=3000,reach_speed=4200),ob(0x6399978,'hdd_tractor_heavy',3000,4000),('OK','FAIL'),['reach_speed']), # reach_speed gresit
       (sec('scanner','hdd_scan_cargo',range=2500,cargo_scan_range=4500),b'',('FAIL','FAIL'),'LIPSA')]                                          # nu e in memorie
    n,pb,rez=verifica({crc(g(s,'nickname')):s for s,*_ in T},cauta([(0,bytes(0x40)+b''.join(o for _,o,*_ in T))])); rau=n!=len(T)
    for s,_,v,e in T:
        nk=g(s,'nickname'); r=(tuple(rez.get((nk,q)) for q,_ in ST[s[0]]),pb.get(nk)); rau|=r!=(v,e); print('selftest',s[0],nk,f'OK, iesit {r}' if r==(v,e) else f'GRESIT: asteptat {(v,e)}, iesit {r}')
    r=numara(rez); rau|=r!='OK 7 WARN 3 FAIL 4'; print('selftest total',r)
    print('selftest','GRESIT' if rau else 'OK'); sys.exit(int(rau))
GAME=sys.argv[2]; pid=int(sys.argv[1]); k=C.windll.kernel32; k.OpenProcess.restype=C.c_void_p
h=C.c_void_p(k.OpenProcess(0x0410,False,pid))
class M(C.Structure): _fields_=[('b',C.c_ulonglong),('ab',C.c_ulonglong),('ap',W.DWORD),('p',W.DWORD),('s',C.c_ulonglong),('st',W.DWORD),('pr',W.DWORD),('t',W.DWORD),('p2',W.DWORD)]
def rd(a,n):
    b=C.create_string_buffer(n); r=C.c_size_t(); k.ReadProcessMemory(h,C.c_void_p(a),b,C.c_size_t(n),C.byref(r)); return b.raw[:r.value]
regs=[];a=0;m=M()
while a<0xffff0000 and k.VirtualQueryEx(h,C.c_void_p(a),C.byref(m),C.c_size_t(C.sizeof(m))):
    if m.st==0x1000 and m.t==0x20000 and m.pr&0xee and not m.pr&0x100: regs.append((m.b,m.s))
    a=m.b+m.s
print('patch bytes: engine read',rd(0x62f51b8,8).hex(),'| get_hp_type ptrs',rd(0x6399ac4,4).hex(),rd(0x639990c,4).hex(),'| sell',rd(0x480936,1).hex(),'| cruise hook',rd(0x62963e0,7).hex())
E=secs(GAME+'/DATA/EQUIPMENT/hdd_equip.ini'); want={crc(g(s,'nickname')):s for s in E}
blobs=[(b,rd(b,s)) for b,s in regs if s<200<<20]
found=cauta(blobs); n,pb,rez=verifica(want,found)
print('verificate',n,'probleme',len(pb),'| obiecte motor/power in total',sum(t not in ST for t,_ in found))
cr=0
for i,s in want.items():       # tabela MultiCruise: nod map {left,parent,right,key,float}
    if s[0]!='engine': continue
    p=struct.pack('<If',i,float(g(s,'cruise_speed'))); cr+=any(p in d for _,d in blobs)
print('cruise_speed inregistrat pentru',cr,'din',sum(s[0]=='engine' for s in want.values()))
for f,lab in(('hdd_good','goods'),):
    G=[crc(g(s,'nickname')) for s in secs(GAME+f'/DATA/EQUIPMENT/{f}.ini')]; print(lab,sum(any(struct.pack('<I',x) in d for _,d in blobs) for x in G),'din',len(G))
ar=[s for s in want.values() if s[0]=='armor']; print('armuri in memorie',sum(any(struct.pack('<f',float(g(s,'hit_pts_scale'))) in d and struct.pack('<I',crc(g(s,'nickname'))) in d for _,d in blobs) for s in ar),'din',len(ar))
if rez: print('scanere si tractoare, valori:',numara(rez))   # un hdd_equip.ini din 1.1 nu le are: atunci nici linia
