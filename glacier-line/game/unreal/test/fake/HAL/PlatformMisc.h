// Core: HAL/PlatformMisc.h
#pragma once
#include "Containers/UnrealString.h"
#include "HAL/PlatformMemory.h"
namespace EAppMsgType { enum Type { Ok, YesNo, OkCancel, YesNoCancel, CancelRetryContinue, YesNoYesAllNoAll, YesNoYesAllNoAllCancel, YesNoYesAll }; }
namespace EAppReturnType { enum Type { No, Yes, YesAll, NoAll, Cancel, Ok, Retry, Continue }; }
struct CORE_API FPlatformMisc { static int32 NumberOfCores(); static int32 NumberOfCoresIncludingHyperthreads(); static int32 NumberOfWorkerThreadsToSpawn(); static void RequestExit(bool Force, const TCHAR* CallSite = nullptr); static void RequestExitWithStatus(bool Force, uint8 ReturnCode, const TCHAR* CallSite = nullptr); static FString GetEnvironmentVariable(const TCHAR* VariableName); static void LocalPrint(const TCHAR* Message); static bool IsDebuggerPresent() { return false; } static void MemoryBarrier() { __sync_synchronize(); } static FString GetCPUBrand(); static FString GetPrimaryGPUBrand(); static void LowLevelOutputDebugString(const TCHAR* Message); static EAppReturnType::Type MessageBoxExt(EAppMsgType::Type MsgType, const TCHAR* Text, const TCHAR* Caption); };
