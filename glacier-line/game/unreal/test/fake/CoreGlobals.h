// Core: CoreGlobals.h
#pragma once
#include "CoreTypes.h"
#include "Containers/UnrealString.h"
#include "Logging/LogMacros.h"
class FConfigCacheIni; class FOutputDeviceRedirector;
CORE_API extern FConfigCacheIni* GConfig; CORE_API extern uint64 GFrameCounter; CORE_API extern uint32 GFrameNumber; CORE_API extern bool GIsEditor, GIsRunning, GIsClient, GIsServer, GIsSilent; CORE_API extern uint32 GGameThreadId; CORE_API extern FOutputDeviceRedirector* GLog;
CORE_API extern FString GEngineIni, GEditorIni, GInputIni, GGameIni, GGameUserSettingsIni, GEditorPerProjectIni;
CORE_API bool IsInGameThread(); CORE_API bool IsInRenderingThread(); CORE_API bool IsEngineExitRequested(); CORE_API void RequestEngineExit(const TCHAR* ReasonString); CORE_API bool IsRunningCommandlet(); CORE_API bool IsRunningGame(); CORE_API bool IsRunningDedicatedServer(); CORE_API bool IsAsyncLoading(); inline bool IsRunningClientOnly() { return false; } CORE_API bool IsGarbageCollecting();
CORE_API DECLARE_LOG_CATEGORY_EXTERN(LogTemp, Log, All); CORE_API DECLARE_LOG_CATEGORY_EXTERN(LogCore, Log, All); CORE_API DECLARE_LOG_CATEGORY_EXTERN(LogInit, Log, All); CORE_API DECLARE_LOG_CATEGORY_EXTERN(LogConsoleResponse, Log, All);
