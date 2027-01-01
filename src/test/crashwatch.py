"""Se ataseaza la un proces pe 32 de biti; la acces invalid noteaza registrele, stiva si modulele, apoi scrie un minidump."""
import sys,os,time,struct,ctypes as C,ctypes.wintypes as W
pid=int(sys.argv[1]); out=sys.argv[2]
k=C.WinDLL('kernel32',use_last_error=True); ps=C.WinDLL('psapi',use_last_error=True); dbg=C.WinDLL('dbghelp',use_last_error=True)
P=C.c_void_p
k.OpenProcess.restype=P; k.OpenThread.restype=P; k.CreateFileW.restype=P
k.CloseHandle.argtypes=[P]; k.ReadProcessMemory.argtypes=[P,P,P,C.c_size_t,P]; k.Wow64GetThreadContext.argtypes=[P,P]
ps.EnumProcessModulesEx.argtypes=[P,P,W.DWORD,P,W.DWORD]; ps.GetModuleFileNameExW.argtypes=[P,P,C.c_wchar_p,W.DWORD]; ps.GetModuleInformation.argtypes=[P,P,P,W.DWORD]
dbg.MiniDumpWriteDump.argtypes=[P,W.DWORD,P,C.c_int,P,P,P]
h=k.OpenProcess(0x1fffff,False,pid)
def log(*a): print(time.strftime('%H:%M:%S'),*a,flush=True)
if not h: log('OpenProcess esuat',C.get_last_error()); sys.exit(1)
def rd(a,n):
    b=C.create_string_buffer(n); r=C.c_size_t(); k.ReadProcessMemory(h,P(a),b,n,C.byref(r)); return b.raw[:r.value]
def mods():
    A=(P*1024)(); n=W.DWORD(); ps.EnumProcessModulesEx(h,A,C.sizeof(A),C.byref(n),1); r=[]
    for m in A[:n.value//8]:
        s=C.create_unicode_buffer(400); ps.GetModuleFileNameExW(h,m,s,400); I=(C.c_byte*24)(); ps.GetModuleInformation(h,m,I,24)
        r.append((m,struct.unpack_from('<I',bytes(I),8)[0],os.path.basename(s.value)))
    return sorted(r)
def where(a,M):
    for b,s,n in M:
        if b<=a<b+s: return f'{n}+{a-b:#x}'
def iscall(a):
    b=rd(a-7,7)
    return len(b)==7 and (b[2]==0xe8 or b[5]==0xff and (b[6]>>3&7)==2 or b[4]==0xff and (b[5]>>3&7)==2 or b[1]==0xff and b[2]==0x15 or b[1]==0xff and (b[2]>>3&7)==2 or b[3]==0xff and (b[4]>>3&7)==2)
def report(tid,ex,first):
    th=k.OpenThread(0x1fffff,False,tid); ctx=C.create_string_buffer(716); struct.pack_into('<I',ctx,0,0x1003f)
    if not k.Wow64GetThreadContext(th,ctx): log('GetThreadContext esuat',C.get_last_error()); return
    g=lambda o:struct.unpack_from('<I',ctx.raw,o)[0]
    R=dict(edi=g(156),esi=g(160),ebx=g(164),edx=g(168),ecx=g(172),eax=g(176),ebp=g(180),eip=g(184),esp=g(196)); M=mods()
    log(f'ACCES INVALID cod={ex[0]:#x} prima_sansa={first} la {where(R["eip"],M)} | operatie={ex[1]} adresa={ex[2]:#x}')
    log(' '.join(f'{a}={b:#010x}' for a,b in R.items()))
    st=rd(R['esp'],0x3000); n=0
    for i in range(0,len(st)-3,4):
        v=struct.unpack_from('<I',st,i)[0]; w=where(v,M)
        if w and iscall(v):
            print(f'   esp+{i:#06x}  {v:#010x}  {w}'); n+=1
            if n>=60: break
    b=rd(0x66873c,4); print('   baza curenta [0x66873c] =',hex(struct.unpack('<I',b)[0]) if len(b)==4 else None,flush=True)
    return th
def dump():
    p=os.path.join(out,f'freelancer-{pid}-{time.strftime("%H%M%S")}.dmp'); f=k.CreateFileW(p,0x40000000,0,None,2,0x80,None)
    ok=dbg.MiniDumpWriteDump(P(h),pid,P(f),0x1|0x40|0x1000,None,None,None); k.CloseHandle(f); log('dump',p,bool(ok),os.path.getsize(p))
if not k.DebugActiveProcess(pid): log('DebugActiveProcess esuat',C.get_last_error()); sys.exit(1)
k.DebugSetProcessKillOnExit(False); log('atasat la',pid)
ev=C.create_string_buffer(200); seen={}
while True:
    if not k.WaitForDebugEvent(ev,0xffffffff): log('WaitForDebugEvent',C.get_last_error()); break
    code,_p,tid=struct.unpack_from('<III',ev.raw,0); st=0x10002
    if code==1:
        ec=struct.unpack_from('<I',ev.raw,16)[0]; addr=struct.unpack_from('<Q',ev.raw,32)[0]; info=struct.unpack_from('<QQ',ev.raw,48); first=struct.unpack_from('<I',ev.raw,168)[0]
        if ec in(0x80000003,0x4000001f): st=0x10002
        else:
            st=0x80010001
            if ec in(0xc0000005,0xc000001d,0xc0000094,0xc00000fd):
                seen[(addr,first)]=seen.get((addr,first),0)+1
                if seen[(addr,first)]<=2: report(tid,(ec,)+info,first)
                if not first: dump()
    elif code==3 or code==6:
        f=struct.unpack_from('<Q',ev.raw,16)[0]
        if f: k.CloseHandle(P(f))
    elif code==5: log('proces inchis, cod',hex(struct.unpack_from('<I',ev.raw,16)[0])); k.ContinueDebugEvent(pid,tid,0x10002); break
    k.ContinueDebugEvent(_p,tid,st)
