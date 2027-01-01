/*
  HDDiversity.c - part of HD-Diversity.

  Does three things, all in memory only: no file is changed, and EngClass.dll
  itself stays the original one.

  1. Energy modules are [Power] items, so the game would accept one of them in
  place of the powerplant when launching.  This makes the launch check ignore
  them: a real powerplant is needed again.

  Modules use the hp_types hp_fighter_power_special_1 and _2, which EngClass
  stores as 0x43 and 0x44 at offset 0x6f of the item.

  Changes 5 bytes in the memory of Freelancer.exe.

  2. For the internal equipment list EngClass 2.02 asks the game about the item
  of every row, also when the row is an empty slot and the item id is 0.  Each
  time the game writes "ArchDB::Get(0) failed" to FLSpew.txt, about 30 times a
  second.  This gives EngClass the same answer (no item) without asking the
  game.

  Changes 4 bytes (the address) in each of seven calls in the memory of
  EngClass.dll.

  3. A ship can end up with two engines: the old built-in one, in a save that
  was not converted, and one of this mod next to it.  The game counts the drag
  of only one engine and switches only that one off (engine kill, the Z key),
  but every engine pushes.  Such a ship flew twice as fast, and engine kill made
  it jump to about 1000: the other engine went on pushing with no drag.

  Now only one engine pushes, and only while the one the game counts is on.  It
  is the one of this mod if there is one (EngClass stores 0x61 to 0x7e at offset
  0x6f for the hp_types of engines), otherwise the one the game counts.  In
  cruise it is always the one the game counts, as that one sets the cruise
  speed.  Ships with one engine are not affected.

  Changes one address (4 bytes) in the memory of Common.dll: the entry of
  do_simulation_controller in the function table of CEEngine.

  Client only (dacom.ini), after EngClass.dll.  Each of the three is done only
  if the bytes in memory are the expected ones, whether or not the others are.
*/

#define WIN32_LEAN_AND_MEAN
#include <windows.h>

#define ADDR_LAUNCH ((PBYTE)0x442333)	/* mov byte ptr [esp+0xe], 1 : powerplant found */

static const BYTE expected[] = {
  0x83, 0xe8, 0x0b,			/* 44231b  sub eax, 0xb  (item class: Power) */
  0x74, 0x13,				/* 44231e  je  442333 */
  0x48, 0x74, 0x0c, 0x83, 0xe8, 0x08, 0x75, 0x10, 0xc6, 0x44, 0x24, 0x0f,
  0x01, 0xeb, 0x09, 0xb3, 0x01, 0xeb, 0x05,
  0xc6, 0x44, 0x24, 0x0e, 0x01		/* 442333 */
};

/* the calls to Archetype::GetEquipment, as offsets in the loaded EngClass.dll */
static const DWORD engclass_calls[] = {
  0x10a3, 0x10dc, 0x111f, 0x115e, 0x119d, 0x11dd, 0x121a
};
#define CALLS (sizeof(engclass_calls) / sizeof(engclass_calls[0]))

/* call dword ptr ds:[5c603c] : import slot of Freelancer.exe */
static const BYTE engclass_expected[] = {
  0x3e, 0xff, 0x15, 0x3c, 0x60, 0x5c, 0x00
};

/* ecx = item, eax is free, esp is unchanged */
__declspec(naked) static void Launch_Hook( void )
{
  __asm {
	mov	al, [ecx+0x6f]
	sub	al, 0x43
	cmp	al, 1
	jbe	module
	mov	byte ptr [esp+0xe], 1
  module:
	push	0x442338
	ret
  }
}

/* [esp+4] = item id, eax = result, esp is unchanged */
__declspec(naked) static void GetEquipment_Hook( void )
{
  __asm {
	mov	eax, [esp+4]
	test	eax, eax
	jz	empty
	mov	eax, 0x5c603c
	jmp	dword ptr [eax]
  empty:
	ret
  }
}

/* the calls in EngClass.dll read the address from here */
static void (* const GetEquipment_Ptr)( void ) = GetEquipment_Hook;

/* Common.dll, always loaded at this address */
#define COMMON		((PBYTE)0x6260000)
#define ADDR_PUSH	((PBYTE)0x6296430)	/* CEEngine::do_simulation_controller */
#define ADDR_TRAVERSE	((PBYTE)0x629b440)	/* CEquipManager::Traverse */
#define ADDR_DRAG	((PBYTE)0x62b3745)	/* in CShip::get_linear_drag */
#define ADDR_TABLE	((DWORD*)0x639ce4c)

static const BYTE push_expected[] = {
  0x83, 0xec, 0x14, 0x53, 0x55, 0x56, 0x57,
  0x8b, 0xf9,				/* mov edi, ecx */
  0x8b, 0x47, 0xe0,			/* mov eax, [edi-0x20]  (the engine) */
  0x8d, 0x5f, 0xe0
};
static const BYTE traverse_expected[] = {
  0x55, 0x8b, 0xe9, 0x8b, 0x45, 0x0c, 0x85, 0xc0, 0x56, 0x57, 0x75, 0x0b
};
static const BYTE drag_expected[] = {
  0x68, 0x00, 0x00, 0x02, 0x00,		/* push 0x20000  (engines) */
  0x8d, 0x8f, 0xe4, 0x00, 0x00, 0x00	/* lea ecx, [edi+0xe4]  (equipment) */
};

typedef struct
{
  DWORD type;
  BYTE	all;
  DWORD state;
  PVOID pos;
} TRAVERSER;

/* C has no thiscall; fastcall with an unused second argument is the same */
typedef PBYTE (__fastcall *TRAVERSE)( PBYTE manager, DWORD unused, TRAVERSER* );
typedef BYTE  (__fastcall *IS_ACTIVE)( PBYTE engine, DWORD unused );
typedef void  (__fastcall *PUSH)( PBYTE, DWORD unused, PVOID sim, PVOID cores );

static BOOL Engine_Pushes( PBYTE engine )
{
  PBYTE ship = *(PBYTE*)(engine + 4);
  PBYTE counted, e;
  TRAVERSER t;

  if (!ship || (*(DWORD*)(ship + 0x4c) & 0x503) != 0x503)	/* not a ship */
    return TRUE;

  t.type  = 0x20000;
  t.all   = 0;
  t.state = 0;
  t.pos   = NULL;
  counted = ((TRAVERSE)ADDR_TRAVERSE)( ship + 0xe4, 0, &t );
  if (!counted)
    return TRUE;
  e = ((TRAVERSE)ADDR_TRAVERSE)( ship + 0xe4, 0, &t );
  if (!e)					/* one engine, as usual */
    return TRUE;

  if (!((*(IS_ACTIVE**)counted)[1]( counted, 0 )))
    return FALSE;
  if (counted[0x54])				/* cruise */
    return (engine == counted);

  if ((BYTE)((*(PBYTE*)(counted + 0xc))[0x6f] - 0x61) <= 0x7e - 0x61)
    return (engine == counted);
  for (; e; e = ((TRAVERSE)ADDR_TRAVERSE)( ship + 0xe4, 0, &t ))
    if ((BYTE)((*(PBYTE*)(e + 0xc))[0x6f] - 0x61) <= 0x7e - 0x61)
      return (engine == e);
  return (engine == counted);
}

/* the controller is 0x20 bytes into the engine */
static void __fastcall Push_Hook( PBYTE controller, DWORD unused, PVOID sim, PVOID cores )
{
  if (Engine_Pushes( controller - 0x20 ))
    ((PUSH)ADDR_PUSH)( controller, 0, sim, cores );
}

static BOOL Same( const BYTE* p, const BYTE* q, int len )
{
  while (len--)
    if (p[len] != q[len])
      return FALSE;
  return TRUE;
}

static void Patch_Engine( void )
{
  DWORD old;

  if ((PBYTE)GetModuleHandleA( "Common.dll" ) != COMMON ||
      *ADDR_TABLE != (DWORD)ADDR_PUSH ||
      !Same( ADDR_PUSH, push_expected, sizeof(push_expected) ) ||
      !Same( ADDR_TRAVERSE, traverse_expected, sizeof(traverse_expected) ) ||
      !Same( ADDR_DRAG, drag_expected, sizeof(drag_expected) ))
    return;

  if (VirtualProtect( ADDR_TABLE, 4, PAGE_READWRITE, &old ))
  {
    *ADDR_TABLE = (DWORD)Push_Hook;
    VirtualProtect( ADDR_TABLE, 4, old, &old );
  }
}

static void Patch_Launch( void )
{
  MEMORY_BASIC_INFORMATION m;
  PBYTE p = ADDR_LAUNCH - 0x18;
  DWORD old;
  int i;

  if (!VirtualQuery( p, &m, sizeof(m) ) || m.State != MEM_COMMIT ||
      (PBYTE)m.AllocationBase != (PBYTE)GetModuleHandle( NULL ))
    return;
  for (i = 0; i < sizeof(expected); ++i)
    if (p[i] != expected[i])
      return;

  if (VirtualProtect( ADDR_LAUNCH, 5, PAGE_EXECUTE_READWRITE, &old ))
  {
    ADDR_LAUNCH[0] = 0xe9;
    *(DWORD*)(ADDR_LAUNCH + 1) = (PBYTE)Launch_Hook - ADDR_LAUNCH - 5;
    VirtualProtect( ADDR_LAUNCH, 5, old, &old );
    FlushInstructionCache( GetCurrentProcess(), ADDR_LAUNCH, 5 );
  }
}

static void Patch_EngClass( void )
{
  PBYTE base = (PBYTE)GetModuleHandleA( "EngClass.dll" );
  PBYTE first;
  DWORD size, old;
  int i, j;

  if (!base)
    return;
  for (i = 0; i < CALLS; ++i)
    for (j = 0; j < sizeof(engclass_expected); ++j)
      if (base[engclass_calls[i] + j] != engclass_expected[j])
        return;

  /* one VirtualProtect for all seven: either all are changed or none */
  first = base + engclass_calls[0];
  size = engclass_calls[CALLS - 1] - engclass_calls[0] + sizeof(engclass_expected);
  if (VirtualProtect( first, size, PAGE_EXECUTE_READWRITE, &old ))
  {
    for (i = 0; i < CALLS; ++i)
      *(DWORD*)(base + engclass_calls[i] + 3) = (DWORD)&GetEquipment_Ptr;
    VirtualProtect( first, size, old, &old );
    FlushInstructionCache( GetCurrentProcess(), first, size );
  }
}

BOOL WINAPI DllMain( HINSTANCE inst, DWORD reason, LPVOID reserved )
{
  if (reason != DLL_PROCESS_ATTACH)
    return TRUE;
  DisableThreadLibraryCalls( inst );

  Patch_Launch();
  Patch_EngClass();
  Patch_Engine();
  return TRUE;
}
