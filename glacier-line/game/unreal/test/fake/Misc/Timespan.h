// Core: Misc/Timespan.h
#pragma once
#include "Containers/UnrealString.h"
namespace ETimespan { inline constexpr int64 TicksPerDay = 864000000000, TicksPerHour = 36000000000, TicksPerMinute = 600000000, TicksPerSecond = 10000000, TicksPerMillisecond = 10000, TicksPerMicrosecond = 10; }
struct FTimespan {
	FTimespan() : Ticks(0) {}
	FTimespan(int64 InTicks) : Ticks(InTicks) {}
	FTimespan(int32 Hours, int32 Minutes, int32 Seconds) : Ticks(((int64)Hours * 3600 + (int64)Minutes * 60 + Seconds) * ETimespan::TicksPerSecond) {}
	FTimespan(int32 Days, int32 Hours, int32 Minutes, int32 Seconds) : Ticks((((int64)Days * 24 + Hours) * 3600 + (int64)Minutes * 60 + Seconds) * ETimespan::TicksPerSecond) {}
	FTimespan operator+(const FTimespan& B) const { return FTimespan(Ticks + B.Ticks); } FTimespan operator-(const FTimespan& B) const { return FTimespan(Ticks - B.Ticks); } FTimespan& operator+=(const FTimespan& B) { Ticks += B.Ticks; return *this; } FTimespan operator*(double S) const { return FTimespan((int64)((double)Ticks * S)); }
	bool operator==(const FTimespan& B) const { return Ticks == B.Ticks; } bool operator<(const FTimespan& B) const { return Ticks < B.Ticks; } bool operator>(const FTimespan& B) const { return Ticks > B.Ticks; } bool operator<=(const FTimespan& B) const { return Ticks <= B.Ticks; } bool operator>=(const FTimespan& B) const { return Ticks >= B.Ticks; }
	int32 GetDays() const { return (int32)(Ticks / ETimespan::TicksPerDay); } int32 GetHours() const { return (int32)((Ticks / ETimespan::TicksPerHour) % 24); } int32 GetMinutes() const { return (int32)((Ticks / ETimespan::TicksPerMinute) % 60); } int32 GetSeconds() const { return (int32)((Ticks / ETimespan::TicksPerSecond) % 60); } int64 GetTicks() const { return Ticks; }
	double GetTotalDays() const { return (double)Ticks / (double)ETimespan::TicksPerDay; } double GetTotalHours() const { return (double)Ticks / (double)ETimespan::TicksPerHour; } double GetTotalMinutes() const { return (double)Ticks / (double)ETimespan::TicksPerMinute; } double GetTotalSeconds() const { return (double)Ticks / (double)ETimespan::TicksPerSecond; } double GetTotalMilliseconds() const { return (double)Ticks / (double)ETimespan::TicksPerMillisecond; }
	static FTimespan FromDays(double V) { return FTimespan((int64)(V * (double)ETimespan::TicksPerDay)); } static FTimespan FromHours(double V) { return FTimespan((int64)(V * (double)ETimespan::TicksPerHour)); } static FTimespan FromMinutes(double V) { return FTimespan((int64)(V * (double)ETimespan::TicksPerMinute)); } static FTimespan FromSeconds(double V) { return FTimespan((int64)(V * (double)ETimespan::TicksPerSecond)); } static FTimespan FromMilliseconds(double V) { return FTimespan((int64)(V * (double)ETimespan::TicksPerMillisecond)); } static FTimespan Zero() { return FTimespan(0); }
	CORE_API FString ToString() const;
private: int64 Ticks;
};
