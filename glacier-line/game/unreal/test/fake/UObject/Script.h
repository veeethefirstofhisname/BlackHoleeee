// CoreUObject: UObject/Script.h
#pragma once
#include "CoreTypes.h"
#include "Misc/EnumClassFlags.h"
enum EFunctionFlags : uint32 { FUNC_None = 0x00000000, FUNC_Final = 0x00000001, FUNC_BlueprintAuthorityOnly = 0x00000004, FUNC_BlueprintCosmetic = 0x00000008, FUNC_Net = 0x00000040, FUNC_NetReliable = 0x00000080, FUNC_Exec = 0x00000200, FUNC_Native = 0x00000400, FUNC_Event = 0x00000800, FUNC_Static = 0x00002000, FUNC_NetMulticast = 0x00004000, FUNC_NetServer = 0x00200000, FUNC_NetClient = 0x01000000, FUNC_BlueprintCallable = 0x04000000, FUNC_BlueprintEvent = 0x08000000, FUNC_BlueprintPure = 0x10000000, FUNC_Const = 0x40000000 }; ENUM_CLASS_FLAGS(EFunctionFlags)
namespace FunctionCallspace { enum Type { Absorbed = 0x0, Remote = 0x1, Local = 0x2 }; }
