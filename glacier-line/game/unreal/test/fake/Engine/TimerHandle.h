// Engine: Engine/TimerHandle.h
#pragma once
#include "CoreMinimal.h"
class FTimerManager;
struct FTimerHandle { FTimerHandle() {} bool IsValid() const { return Handle != 0; } void Invalidate() { Handle = 0; } bool operator==(const FTimerHandle& o) const { return Handle == o.Handle; } FString ToString() const { return FString::Printf(TEXT("%llu"), Handle); } friend uint32 GetTypeHash(const FTimerHandle& h) { return GetTypeHash(h.Handle); } private: friend class FTimerManager; uint64 Handle = 0; };
