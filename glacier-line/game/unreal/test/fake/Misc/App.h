// Core: Misc/App.h
#pragma once
#include "Containers/UnrealString.h"
#include "Misc/Guid.h"
class CORE_API FApp { public: static const TCHAR* GetProjectName(); static bool HasProjectName() { return true; } static const TCHAR* GetBuildVersion(); static double GetCurrentTime(); static double GetLastTime(); static double GetDeltaTime(); static double GetGameTime(); static double GetFixedDeltaTime(); static void SetFixedDeltaTime(double Seconds); static bool UseFixedTimeStep(); static void SetUseFixedTimeStep(bool bVal); static bool CanEverRender() { return true; } static bool CanEverRenderAudio() { return true; } static bool IsUnattended(); static bool IsGame() { return !UE_EDITOR; } static bool HasFocus(); static FGuid GetSessionId(); static float GetVolumeMultiplier(); static void SetVolumeMultiplier(float V); static float GetUnfocusedVolumeMultiplier(); static void SetUnfocusedVolumeMultiplier(float V); static bool HasVRFocus() { return false; } };
