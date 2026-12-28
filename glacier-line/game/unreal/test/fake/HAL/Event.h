// Core: HAL/Event.h
#pragma once
#include "CoreTypes.h"
#include "Misc/Timespan.h"
#include "HAL/PlatformProcess.h"
/// a door that one thread opens and another one waits for. Comes from FPlatformProcess::GetSynchEventFromPool, or as an FEventRef
class FEvent { public:
	virtual bool IsManualReset() = 0; virtual void Trigger() = 0; virtual void Reset() = 0; virtual bool Wait(uint32 WaitTime, const bool bIgnoreThreadIdleStats = false) = 0;
	bool Wait() { return Wait(MAX_uint32); } bool Wait(const FTimespan& WaitTime, const bool bIgnoreThreadIdleStats = false) { return Wait((uint32)WaitTime.GetTotalMilliseconds(), bIgnoreThreadIdleStats); } virtual ~FEvent() {}
};
enum class EEventMode { AutoReset, ManualReset };
class FEventRef final { public: explicit FEventRef(EEventMode Mode = EEventMode::AutoReset) : Event(FPlatformProcess::GetSynchEventFromPool(Mode == EEventMode::ManualReset)) {} ~FEventRef() { FPlatformProcess::ReturnSynchEventToPool(Event); } FEventRef(const FEventRef&) = delete; FEventRef& operator=(const FEventRef&) = delete; FEvent* operator->() const { return Event; } FEvent* Get() { return Event; } private: FEvent* Event; };
