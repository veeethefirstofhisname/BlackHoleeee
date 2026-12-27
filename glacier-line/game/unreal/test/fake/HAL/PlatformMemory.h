// Core: HAL/PlatformMemory.h
#pragma once
#include "CoreTypes.h"
struct FGenericPlatformMemoryConstants { uint64 TotalPhysical = 0, TotalVirtual = 0; SIZE_T PageSize = 4096; uint32 TotalPhysicalGB = 1; };
struct FGenericPlatformMemoryStats : public FGenericPlatformMemoryConstants { uint64 AvailablePhysical = 0, AvailableVirtual = 0, UsedPhysical = 0, PeakUsedPhysical = 0, UsedVirtual = 0, PeakUsedVirtual = 0; };
typedef FGenericPlatformMemoryConstants FPlatformMemoryConstants; typedef FGenericPlatformMemoryStats FPlatformMemoryStats;
struct CORE_API FPlatformMemory { static FPlatformMemoryStats GetStats(); static const FPlatformMemoryConstants& GetConstants(); };
