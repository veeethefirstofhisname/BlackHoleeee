// Core: Misc/DateTime.h
#pragma once
#include "Misc/Timespan.h"
struct FDateTime {
	FDateTime() : Ticks(0) {}
	explicit FDateTime(int64 InTicks) : Ticks(InTicks) {}
	CORE_API FDateTime(int32 Year, int32 Month, int32 Day, int32 Hour = 0, int32 Minute = 0, int32 Second = 0, int32 Millisecond = 0);
	FDateTime operator+(const FTimespan& B) const { return FDateTime(Ticks + B.GetTicks()); } FDateTime operator-(const FTimespan& B) const { return FDateTime(Ticks - B.GetTicks()); } FTimespan operator-(const FDateTime& B) const { return FTimespan(Ticks - B.Ticks); }
	bool operator==(const FDateTime& B) const { return Ticks == B.Ticks; } bool operator<(const FDateTime& B) const { return Ticks < B.Ticks; } bool operator>(const FDateTime& B) const { return Ticks > B.Ticks; } bool operator<=(const FDateTime& B) const { return Ticks <= B.Ticks; } bool operator>=(const FDateTime& B) const { return Ticks >= B.Ticks; }
	CORE_API void GetDate(int32& OutYear, int32& OutMonth, int32& OutDay) const; int32 GetYear() const { int32 y, m, d; GetDate(y, m, d); return y; } int32 GetMonth() const { int32 y, m, d; GetDate(y, m, d); return m; } int32 GetDay() const { int32 y, m, d; GetDate(y, m, d); return d; } int32 GetHour() const { return (int32)((Ticks / ETimespan::TicksPerHour) % 24); } int32 GetMinute() const { return (int32)((Ticks / ETimespan::TicksPerMinute) % 60); } int32 GetSecond() const { return (int32)((Ticks / ETimespan::TicksPerSecond) % 60); } int32 GetMillisecond() const { return (int32)((Ticks / ETimespan::TicksPerMillisecond) % 1000); } int64 GetTicks() const { return Ticks; } FTimespan GetTimeOfDay() const { return FTimespan(Ticks % ETimespan::TicksPerDay); } int64 ToUnixTimestamp() const { return (Ticks - 621355968000000000) / ETimespan::TicksPerSecond; } static FDateTime FromUnixTimestamp(int64 T) { return FDateTime(T * ETimespan::TicksPerSecond + 621355968000000000); }
	FString ToString() const { return ToString(TEXT("%Y.%m.%d-%H.%M.%S")); } CORE_API FString ToString(const TCHAR* Format) const; FString ToIso8601() const { return ToString(TEXT("%Y-%m-%dT%H:%M:%S.%sZ")); }
	CORE_API static FDateTime Now(); CORE_API static FDateTime UtcNow(); static FDateTime MinValue() { return FDateTime(0); } static FDateTime MaxValue() { return FDateTime(3652059 * ETimespan::TicksPerDay - 1); }
private: int64 Ticks;
};
