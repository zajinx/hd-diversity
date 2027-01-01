/*
  HDDiversity.c - part of HD-Diversity.

  Does two things, both in memory only: no file is changed, and EngClass.dll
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

  Client only (dacom.ini), after EngClass.dll.  Each of the two is done only if
  the bytes in memory are the expected ones, whether or not the other one is.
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
  return TRUE;
}
