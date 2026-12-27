// ApplicationCore: HAL/PlatformApplicationMisc.h
#pragma once
#include "CoreMinimal.h"
struct APPLICATIONCORE_API FPlatformApplicationMisc { static void ClipboardCopy(const TCHAR* Str); static void ClipboardPaste(FString& Dest); static float GetDPIScaleFactorAtPoint(float X, float Y) { (void)X; (void)Y; return 1.f; } static void PreventScreenSaver() {} static bool IsThisApplicationForeground(); };
