// Core: HAL/PlatformProcess.h
#pragma once
#include "Containers/UnrealString.h"
class FEvent; struct FProcHandle { int Id = -1; bool IsValid() const { return Id > 0; } void Reset() { Id = -1; } };
struct CORE_API FPlatformProcess {
	static void Sleep(float Seconds); static void SleepNoStats(float Seconds) { Sleep(Seconds); } static void YieldThread() { Sleep(0.f); } static const TCHAR* BaseDir(); static const TCHAR* UserDir(); static const TCHAR* UserTempDir(); static const TCHAR* UserSettingsDir(); static const TCHAR* ComputerName(); static const TCHAR* UserName(bool bOnlyAlphaNumeric = true); static const TCHAR* ExecutablePath(); static const TCHAR* ExecutableName(bool bRemoveExtension = true); static FString GetCurrentWorkingDirectory(); static uint32 GetCurrentProcessId(); static bool SupportsMultithreading() { return true; }
	static bool CanLaunchURL(const TCHAR*) { return false; } static void LaunchURL(const TCHAR* URL, const TCHAR* Parms, FString* Error); static void ExploreFolder(const TCHAR* FilePath);
	static FEvent* GetSynchEventFromPool(bool bIsManualReset = false); static void ReturnSynchEventToPool(FEvent* Event);
};
