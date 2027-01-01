/*
  engclass.c - Allows Engines & Powerplants to have type & class.

  Jason Hood, 11 to 21 October, 2009.

  This version uses additional hp_type values in shiparch.  Version 1.1 of
  common.dll is required.

  v2.01, 3 June, 2011:
  - fix for inventory crash when there was no good.

  v2.02, 15 June, 2011:
  - do the fix properly.

  Build (VC 6):
	rc engclass.rc
	cl /nologo /W3 /GfX /Ox /MD /LD engclass.c engclass.res
*/


#define WIN32_LEAN_AND_MEAN
#include <windows.h>
#include <stdio.h>
#include <stdlib.h>

#define NAKED __declspec(naked)

DWORD dummy;
#define ProtectX( addr, size ) \
  VirtualProtect( addr, size, PAGE_EXECUTE_READWRITE, &dummy );
#define ProtectW( addr, size ) \
  VirtualProtect( addr, size, PAGE_READWRITE, &dummy );

#define RELOFS( from, to ) \
  *(DWORD*)(from) = (PBYTE)(to) - (from) - 4


#define HP_TYPE 0x43
#define CLASSES 10

LPCSTR hp_type[] = {
  "hp_fighter_power_special_",
  "hp_elite_power_special_",
  "hp_freighter_power_special_",
  "hp_fighter_engine_special_",
  "hp_elite_engine_special_",
  "hp_freighter_engine_special_",
  NULL
};


BYTE level_index[] = {
  0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 		// guns
  0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 10, 	// turrets, disruptor, torpedo
  0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 		// fighter shields
  0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 		// elite shields
  0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 		// freighter shields
  0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 		// fighter powerplants
  0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 		// elite powerplants
  0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 		// freighter powerplants
  0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 		// fighter engines
  0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 		// elite engines
  0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 		// freighter engines
};


BYTE equip_index[] = {
  0, 1, 2, 3, 3, 3, 3, 3, 2, 2, 2, 2, 4,
  2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 		// guns
  2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2,		// turrets, disruptor, torpedo
  3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 		// fighter shields
  3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 		// elite shields
  3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 		// freighter shields
  0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 		// fighter powerplants
  0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 		// elite powerplants
  0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 		// freighter powerplants
  0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 		// fighter engines
  0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 		// elite engines
  0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 		// freighter engines
};


struct
{
  DWORD hp_type;
  DWORD res_id;
} MountName[] = {
  {  15, 1525 }, {  16, 1526 }, {  17, 1527 }, {  18, 1528 }, {  19, 1529 },
  {  20, 1530 }, {  21, 1531 }, {  22, 1532 }, {  23, 1533 }, {  24, 1534 },
  {  13, 1524 }, {  25, 1731 }, {  26, 1732 }, {  27, 1733 }, {  28, 1734 },
  {  29, 1735 }, {  30, 1736 }, {  31, 1737 }, {  32, 1738 }, {  33, 1739 },
  {  34, 1740 }, {  10, 1521 }, {  36, 1741 }, {  35, 1742 }, {  11, 1522 },
  {  12, 1523 }, {  37, 1700 }, {  38, 1701 }, {  39, 1702 }, {  40, 1704 },
  {  41, 1705 }, {  42, 1706 }, {  43, 1707 }, {  44, 1708 }, {  45, 1709 },
  {  46, 1710 }, {   6, 1517 }, {  47, 1711 }, {  48, 1712 }, {  49, 1713 },
  {  50, 1714 }, {  51, 1715 }, {  52, 1716 }, {  53, 1717 }, {  54, 1718 },
  {  55, 1719 }, {  56, 1720 }, {   7, 1518 }, {  57, 1721 }, {  58, 1722 },
  {  59, 1723 }, {  60, 1724 }, {  61, 1725 }, {  62, 1726 }, {  63, 1727 },
  {  64, 1728 }, {  65, 1729 }, {  66, 1730 }, {   8, 1519 }, {   9, 1520 },
  {  67,    6 }, {  68,    7 }, {  69,	  8 }, {  70,	 9 }, {  71,   10 },
  {  72,   11 }, {  73,   12 }, {  74,	 13 }, {  75,	14 }, {  76,   15 },
  {  77,   16 }, {  78,   17 }, {  79,	 18 }, {  80,	19 }, {  81,   20 },
  {  82,   21 }, {  83,   22 }, {  84,	 23 }, {  85,	24 }, {  86,   25 },
  {  87,   26 }, {  88,   27 }, {  89,	 28 }, {  90,	29 }, {  91,   30 },
  {  92,   31 }, {  93,   32 }, {  94,	 33 }, {  95,	34 }, {  96,   35 },
  {  97,   36 }, {  98,   37 }, {  99,	 38 }, { 100,	39 }, { 101,   40 },
  { 102,   41 }, { 103,   42 }, { 104,	 43 }, { 105,	44 }, { 106,   45 },
  { 107,   46 }, { 108,   47 }, { 109,	 48 }, { 110,	49 }, { 111,   50 },
  { 112,   51 }, { 113,   52 }, { 114,	 53 }, { 115,	54 }, { 116,   55 },
  { 117,   56 }, { 118,   57 }, { 119,	 58 }, { 120,	59 }, { 121,   60 },
  { 122,   61 }, { 123,   62 }, { 124,	 63 }, { 125,	64 }, { 126,   65 },
};


BYTE MountList[] = {
  0, 1, 1, 1, 1, 1, 0, 0, 0, 0, 0,
  0, 0, 0, 0, 0, 0, 0, 0, 0, 0,
  0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0,
  1, 1, 1, 1, 1, 1, 1, 1, 1, 1,
  1, 1, 1, 1, 1, 1, 1, 1, 1, 1,
  1, 1, 1, 1, 1, 1, 1, 1, 1, 1,
  2, 2, 2, 2, 2, 2, 2, 2, 2, 2,
  2, 2, 2, 2, 2, 2, 2, 2, 2, 2,
  2, 2, 2, 2, 2, 2, 2, 2, 2, 2,
  2, 2, 2, 2, 2, 2, 2, 2, 2, 2,
  2, 2, 2, 2, 2, 2, 2, 2, 2, 2,
  2, 2, 2, 2, 2, 2, 2, 2, 2, 2,
};


BYTE MountDescIdx[] = {
   0,  1,  1,  2,  3,  4,  5,  6,  7,  8, 10,
   0,  0,  0,  0,  0,  0,  0,  0,  0,  0,
   8,  8,  8,  8,  8,  8,  8,  8,  8,  8,  9,  5,
   1,  1,  1,  1,  1,  1,  1,  1,  1,  1,
   2,  2,  2,  2,  2,  2,  2,  2,  2,  2,
   3,  3,  3,  3,  3,  3,  3,  3,  3,  3,
  11, 11, 11, 11, 11, 11, 11, 11, 11, 11,
  12, 12, 12, 12, 12, 12, 12, 12, 12, 12,
  13, 13, 13, 13, 13, 13, 13, 13, 13, 13,
  14, 14, 14, 14, 14, 14, 14, 14, 14, 14,
  15, 15, 15, 15, 15, 15, 15, 15, 15, 15,
  16, 16, 16, 16, 16, 16, 16, 16, 16, 16,
};


NAKED
void Get_MountDesc( void )
{
  __asm {
	lea	eax, [ecx-1]
	ret
  }
}


DWORD MountDesc[] = {
  907, 908, 916, 911, 909, 910, 912, 913, 914, 915,
  0, 1, 2, 3, 4, 5
};


HMODULE g_hinst;

void __stdcall Adjust_Resources( int res )
{
  int i;

  for (i = 60; i < 120; ++i)
    MountName[i].res_id += res;
  for (i = 10; i < 16; ++i)
    MountDesc[i] += res;
}


NAKED
void ResDll_Hook( void )
{
  __asm {
	mov	eax, 0x57d800
	push	g_hinst
	call	eax
	add	esp, 4
	mov	eax, ds:[0x67c404]
	sub	eax, ds:[0x67c400]
	shr	eax, 2
	dec	eax
	shl	eax, 16
	push	eax
	call	Adjust_Resources

	push	0
	lea	ecx, [esp+0x18]
	push	0x5b0fb3
	ret
  }
}


// Handle the Internal Equipment inventory list.
NAKED
void InvMnt_Hook( void )
{
  __asm {
	xor	al, al
	test	edx, edx
	jz	okay
	cmp	edx, 3
	jne	done
	test	ebp, ebp
	jz	done
	push	ecx
	push	dword ptr [ebp+0x48]
	call	dword ptr ds:[0x5c603c] // Archetype::GetEquipment
	mov	ecx, eax
	mov	eax, [eax]
	add	esp, 4
	call	dword ptr [eax+0x18]	// get_hp_type
	cmp	eax, HP_TYPE
	pop	ecx
	mov	al, 0
	mov	edx, 3
	jb	done
  okay:
	mov	edx, 2
  done:
	ret
  }
}


NAKED
void InvSell_Hook( void )
{
  __asm {
	mov	eax, [esi+0x32c]
	cmp	eax, 3
	jne	done
	push	edx
	call	dword ptr ds:[0x5c603c] // Archetype::GetEquipment
	add	esp, 4
	test	eax, eax
	jz	internal
	mov	ecx, eax
	mov	eax, [eax]
	call	dword ptr [eax+0x18]	// get_hp_type
	cmp	eax, HP_TYPE
	mov	eax, 0
	jae	done
  internal:
	mov	eax, 3
  done:
	ret
  }
}


NAKED
void InvIcon_Hook( void )
{
  __asm {
	mov	eax, [esi+0x32c]
	cmp	eax, 3
	jne	done
	push	dword ptr [esp+0x28+4]
	call	dword ptr ds:[0x5c603c] // Archetype::GetEquipment
	add	esp, 4
	test	eax, eax
	jz	internal
	mov	ecx, eax
	mov	eax, [eax]
	call	dword ptr [eax+0x18]	// get_hp_type
	cmp	eax, HP_TYPE
	mov	eax, 0
	jae	done
  internal:
	mov	eax, 3
  done:
	ret
  }
}


NAKED
void Inv_Hook( void )
{
  __asm {
	mov	eax, [edi+0x32c]
        cmp	eax, 3
        jne	done
        push	dword ptr [ebp+0x48]
        call	dword ptr ds:[0x5c603c] // Archetype::GetEquipment
	add	esp, 4
	test	eax, eax
	jz	internal
        mov	ecx, eax
        mov	eax, [eax]
        call	dword ptr [eax+0x18]	// get_hp_type
        cmp	eax, HP_TYPE
	mov	eax, 0
	jae	done
  internal:
	mov	eax, 3
  done:
        ret
  }
}


// Handle the Internal Equipment dealer list.
NAKED
void Dealer_Hook( void )
{
  __asm {
        push	eax
	mov	ecx, [eax+0x32c]
        cmp	ecx, 3
        jne	done
        push	ebx
        call	dword ptr ds:[0x5c603c] // Archetype::GetEquipment
        mov	ecx, eax
	add	esp, 4
	jcxz	internal
        mov	eax, [eax]
        call	dword ptr [eax+0x18]	// get_hp_type
        cmp	eax, HP_TYPE
	mov	ecx, 0
	jae	done
  internal:
	mov	ecx, 3
  done:
        pop	eax
        ret
  }
}


// Handle selected Internal Equipment in the dealer list.
NAKED
void DealerSelected_Hook( void )
{
  __asm {
        push	eax
	mov	ecx, [eax+0x32c]
        cmp	ecx, 3
        jne	done
        push	ebp
        call	dword ptr ds:[0x5c603c] // Archetype::GetEquipment
        mov	ecx, eax
	add	esp, 4
	jcxz	internal
        mov	eax, [eax]
        call	dword ptr [eax+0x18]	// get_hp_type
        cmp	eax, HP_TYPE
	mov	ecx, 0
	jae	done
  internal:
	mov	ecx, 3
  done:
        pop	eax
        ret
  }
}


// Handle mounting of Internal Equipment.
NAKED
void Mount_Hook( void )
{
  __asm {
	mov	edi, eax
        cmp	eax, 3
        jne	done
        push	dword ptr [esi+4]
        call	dword ptr ds:[0x5c603c] // Archetype::GetEquipment
	add	esp, 4
	test	eax, eax
	jz	internal
        mov	ecx, eax
        mov	eax, [eax]
        call	dword ptr [eax+0x18]	// get_hp_type
        cmp	eax, HP_TYPE
	mov	edi, 0
	jae	done
  internal:
	mov	edi, 3
  done:
        ret	4
  }
}


// Set the default type to the original value.
NAKED
void Init_Hook( void )
{
  __asm {
	mov	byte ptr [esi+0x6f], 2
        mov	[esi+0x70], ebx
        mov	[esi+0x74], ebx
        ret
  }
}


// Search for the type.
DWORD __stdcall HP_Search( LPCSTR type )
{
  int	i, c, len;
  char* end;

  for (i = 0; hp_type[i]; ++i)
  {
    len = strlen( hp_type[i] );
    if (strnicmp( type, hp_type[i], len ) == 0)
    {
      c = strtol( type + len, &end, 10 );
      if (c < 1 || c > CLASSES || *end)
	break;
      return HP_TYPE + i * CLASSES + c - 1;
    }
  }

  return 0;
}


// Use a simpler method to specify multiple classes.
//	hp_type = TYPE MAX, ...
// is the same as
//	hp_type = hp_TYPE_special_N, ...
// where N starts at MAX and goes down to 1.

#define ADDR_RDSHIP1 ((PBYTE)0x62f2f1d+1)
int  class_num;
int  class_pos;
char class_str[64];

DWORD __stdcall HP_Range( LPCSTR hp_type )
{
  char type[64];

  if (class_num)
  {
    --class_num;
    sprintf( class_str + class_pos, "%d", class_num );
    if (class_num == 1)
    {
      *ADDR_RDSHIP1 = 0x05;
      class_num = 0;
    }
    hp_type = class_str;
  }
  else if (sscanf( hp_type, "%63s %d", type, &class_num ) == 2 &&
	   class_num >= 1)
  {
    if (class_num > 1)
      *ADDR_RDSHIP1 = 0x13;
    class_pos = sprintf( class_str, "hp_%s_special_", type );
    sprintf( class_str + class_pos, "%d", class_num );
    hp_type = class_str;
  }

  return HP_Search( hp_type );
}


// Recognise [Ship]'s new hp_type value.
NAKED
void Ship_Hook( void )
{
  __asm {
	push	dword ptr [esp+0x10]
        call	HP_Range
        test	eax, eax
        jnz	fnd
        mov	al, 1
        push	0x62f27d2
        ret
  fnd:
        mov	edi, eax
        push	0x62f25a2
        ret
  }
}


// Process hp_type for [Power] and [Engine].
BOOL __stdcall HP_Set( LPCSTR type, PBYTE equip )
{
  int i = HP_Search( type );
  if (i)
  {
    equip[0x6f] = i;
    return TRUE;
  }
  return FALSE;
}


// Read the hp_type value for [Power] and [Engine].
NAKED
void Read_Hook( void )
{
  __asm {
	mov	eax, 0x6310410		// INI_Reader::is_value
        push	0x63a15ac		// "hp_type"
        mov	ecx, esi
        call	eax
        test	al, al
        jz	done
        mov	eax, 0x6310a30		// INI_Reader::get_value_string
        push	0
        mov	ecx, esi
        call	eax
        test	eax, eax
        jz	done
        push	edi
        push	eax
        call	HP_Set
  done:
        pop	edi
        pop	esi
        ret	4
  }
}


// Special handling for MultiCruise.
DWORD multicruise;

NAKED
void ReadEng_Hook( void )
{
  __asm {
	push	esi
        push	offset Read_Hook
        push	esi
        push	edi
        jmp	multicruise
  }
}


// get_hp_type for Power and Engine Archetypes.
NAKED
void get_hp_type( void )
{
  __asm {
	movzx	eax, byte ptr [ecx+0x6f]
	ret
  }
}


void Patch( void )
{
  #define ADDR_EQUIP1	((PBYTE)0x47c8de)	// show class number
  #define ADDR_EQUIP2	((PBYTE)0x47d9bb)	// inventory list
  #define ADDR_EQUIP3	((PBYTE)0x4804e8)	// selected item
  #define ADDR_EQUIP4	((PBYTE)0x482ea7)	// dealer list
  #define ADDR_EQUIP5	((PBYTE)0x47ce7d)	// mounted icon
  #define ADDR_EQUIP6	((PBYTE)0x47f73a)
  #define ADDR_EQUIP7	((PBYTE)0x47d974)
  #define ADDR_EQUIP8	((PBYTE)0x47e8d7)
  #define ADDR_EQUIP9	((PBYTE)0x483869)
  #define ADDR_LEVEL	((PBYTE)0x47c940)
  #define ADDR_EQUIP	((PBYTE)0x47e4de)
  #define ADDR_ENGXFER	((PBYTE)0x48089d)
  #define ADDR_ENGSELL	((PBYTE)0x480936)
  #define ADDR_MNTDESC	((PDWORD)0x47e041)
  #define ADDR_MNTNAME1 ((PBYTE)0x584728)
  #define ADDR_MNTNAME2 ((PBYTE)0x586c46)
  #define ADDR_MNTNAME3 ((PDWORD)0x586ccc)
  #define ADDR_MNTNAME4 ((PBYTE)0x585b17)
  #define ADDR_MNTNAME5 ((PDWORD)0x585b90)
//#define ADDR_MNTNAME6 ((PBYTE)0x586835)	// doesn't seem to be used
  #define ADDR_RESDLL	((PBYTE)0x5b0fad)
  #define ADDR_INTXFER	((PBYTE)0x47b020)
  #define ADDR_INTDESC	((PBYTE)0x47d608)
  #define ADDR_INTMNT	((PBYTE)0x47e820)

  #define ADDR_POWER	((PBYTE)0x62f80d0)
  #define ADDR_ENGINE	((PBYTE)0x62f817e)
  #define ADDR_RDSHIP	((PBYTE)0x62f2598)
  #define ADDR_RDPOWER	((PBYTE)0x62f4878)
  #define ADDR_RDENGINE ((PBYTE)0x62f51b8)
  #define ADDR_HPPOWER	((PDWORD)0x639990c)
  #define ADDR_HPENGINE ((PDWORD)0x6399ac4)
  #define ADDR_WARNING	((PBYTE)0x62a9774+1)

  int i;

    ProtectX( ADDR_INTXFER,  0x1e );
    ProtectX( ADDR_EQUIP1,    1 );
  //ProtectX( ADDR_LEVEL,    16 );
  //ProtectX( ADDR_EQUIP5,    6 );
    ProtectX( ADDR_INTDESC,   7 );
  //ProtectX( ADDR_EQUIP7,    6 );
  //ProtectX( ADDR_EQUIP2,    6 );
    ProtectX( ADDR_MNTDESC,   4 );
  //ProtectX( ADDR_EQUIP,    12 );
  //ProtectX( ADDR_INTMNT,    5 );
  //ProtectX( ADDR_EQUIP8,    6 );
    ProtectX( ADDR_EQUIP6,    5 );
    ProtectX( ADDR_EQUIP3,    6 );
  //ProtectX( ADDR_ENGXFER,   2 );
  //ProtectX( ADDR_ENGSELL,   1 );
    ProtectX( ADDR_EQUIP4,    6 );
    ProtectX( ADDR_EQUIP9,    1 );
    ProtectX( ADDR_MNTNAME1, 11 );
    ProtectX( ADDR_MNTNAME4, 12 );
  //ProtectX( ADDR_MNTNAME5,  8 );
    ProtectX( ADDR_MNTNAME2, 97 );
  //ProtectX( ADDR_MNTNAME3,  4 );
    ProtectX( ADDR_RESDLL,    6 );

    ProtectX( ADDR_WARNING,   1 );
    ProtectX( ADDR_RDSHIP,    5 );
  //ProtectX( ADDR_RDSHIP1,   1 );
    ProtectX( ADDR_RDPOWER,   5 );
    ProtectX( ADDR_RDENGINE,  5 );
    ProtectX( ADDR_POWER,     6 );
  //ProtectX( ADDR_ENGINE,    6 );
    ProtectW( ADDR_HPPOWER,   4 );
  //ProtectW( ADDR_HPENGINE,  4 );

  // *** FREELANCER.EXE ***

  // Have Internal Equipment recognise hard points.
  *ADDR_EQUIP1 = *ADDR_EQUIP9 = 0xeb;

  ADDR_EQUIP7[0] = ADDR_EQUIP2[0] = ADDR_EQUIP3[0] = ADDR_EQUIP4[0] =
  ADDR_EQUIP5[0] = ADDR_EQUIP6[0] = ADDR_EQUIP8[0] = 0xe8;
  RELOFS( ADDR_EQUIP5+1, InvIcon_Hook );
  RELOFS( ADDR_EQUIP7+1, InvMnt_Hook );
  RELOFS( ADDR_EQUIP8+1, InvSell_Hook );
  RELOFS( ADDR_EQUIP2+1, Inv_Hook );
  RELOFS( ADDR_EQUIP3+1, DealerSelected_Hook );
  RELOFS( ADDR_EQUIP4+1, Dealer_Hook );
  RELOFS( ADDR_EQUIP6+1, Mount_Hook );
  ADDR_EQUIP7[5] = ADDR_EQUIP8[5] = ADDR_EQUIP2[5] = ADDR_EQUIP3[5] =
  ADDR_EQUIP4[5] = ADDR_EQUIP5[5] = 0x90;

  // Recognise the class of the new types.
  ADDR_LEVEL[2] += 60;
  *(DWORD*)(ADDR_LEVEL+12) = (DWORD)level_index;

  // Recognise the equipment list of the new types.
  ADDR_EQUIP[2] += 60;
  *(DWORD*)(ADDR_EQUIP+8) = (DWORD)equip_index;

  // Allow engines to be sold/transferred.
  ADDR_ENGXFER[0] = 0x90;
  ADDR_ENGXFER[1] = 0xe9;
  ADDR_ENGSELL[0] = 0xeb;

  // Don't automatically transfer engines and powerplants.
  ADDR_INTXFER[2]    = 0x14;
  ADDR_INTXFER[0x1d] = 0x16;

  // Adjust for the new mount names.
  ADDR_MNTNAME1[2]    += 60;
  ADDR_MNTNAME2[0x33] += 60;
  ADDR_MNTNAME2[0x43] += 60;
  ADDR_MNTNAME4[2]    += 60;
  *(DWORD*)(ADDR_MNTNAME1+8)	=
  *(DWORD*)(ADDR_MNTNAME2+3)	= (DWORD)MountName;
  *ADDR_MNTNAME3		= (DWORD)MountName + 4;
  *(DWORD*)(ADDR_MNTNAME2+0x49) = (DWORD)MountList;
  *(DWORD*)(ADDR_MNTNAME4+8)	= (DWORD)MountDescIdx;
  for (i = 0; i < 6; ++i)
    ADDR_MNTNAME5[i] = (DWORD)Get_MountDesc;

  // Actually recognise the new mount points.
  ADDR_MNTNAME2[0x59] = 2;
  ADDR_MNTNAME2[0x60] = 3;
  ADDR_INTDESC[1]     = 0x58;
  ADDR_INTDESC[6]     = 0xd2;
  ADDR_INTMNT[1]      = 0x78;
  ADDR_INTMNT[4]      = 0xc9;

  // Point to the new mount descriptions.
  *ADDR_MNTDESC = (DWORD)MountDesc;

  // Add ourself to the resource list.
  *ADDR_RESDLL = 0xe9;
  *(DWORD*)(ADDR_RESDLL+1) = (PBYTE)ResDll_Hook - ADDR_RESDLL - 5;

  // *** COMMON.DLL ***

  ADDR_POWER[0] = ADDR_ENGINE[0] = 0xe8;
  RELOFS( ADDR_POWER+1,  Init_Hook );
  RELOFS( ADDR_ENGINE+1, Init_Hook );
  ADDR_POWER[5] = ADDR_ENGINE[5] = 0x90;

  if (*ADDR_RDENGINE == 0xBE)
    multicruise = *(DWORD*)(ADDR_RDENGINE+1);
  ADDR_RDSHIP[0] = ADDR_RDPOWER[0] = ADDR_RDENGINE[0] = 0xe9;
  RELOFS( ADDR_RDSHIP+1,   Ship_Hook );
  RELOFS( ADDR_RDPOWER+1,  Read_Hook );
  RELOFS( ADDR_RDENGINE+1, (multicruise) ? ReadEng_Hook : Read_Hook );

  // Point to our get_hp_type function.
  *ADDR_HPPOWER = *ADDR_HPENGINE = (DWORD)get_hp_type;

  // Remove warning regarding connecting internal type to hardpoint.
  *ADDR_WARNING = 0x4e;
}


BOOL WINAPI DllMain( HINSTANCE hinstDLL, DWORD fdwReason, LPVOID lpvReserved )
{
  if (fdwReason == DLL_PROCESS_ATTACH)
  {
    g_hinst = hinstDLL;
    Patch();
  }

  return TRUE;
}
