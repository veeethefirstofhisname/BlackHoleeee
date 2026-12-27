// Core: HAL/PlatformTime.h
#pragma once
#include "CoreTypes.h"
struct CORE_API FPlatformTime { static double Seconds(); static uint32 Cycles(); static uint64 Cycles64(); static double GetSecondsPerCycle(); static double GetSecondsPerCycle64(); static float ToMilliseconds(const uint32 C) { return (float)(1000.0 * GetSecondsPerCycle() * (double)C); } static float ToSeconds(const uint32 C) { return (float)(GetSecondsPerCycle() * (double)C); } static double ToMilliseconds64(const uint64 C) { return 1000.0 * GetSecondsPerCycle64() * (double)C; } static double ToSeconds64(const uint64 C) { return GetSecondsPerCycle64() * (double)C; } static void SystemTime(int32& Year, int32& Month, int32& DayOfWeek, int32& Day, int32& Hour, int32& Min, int32& Sec, int32& MSec); };
