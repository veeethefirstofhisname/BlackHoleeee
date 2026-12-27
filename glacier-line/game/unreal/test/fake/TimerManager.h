// Engine: TimerManager.h
#pragma once
#include "CoreMinimal.h"
#include "Templates/Function.h"
#include "Engine/EngineTypes.h"
#include "Engine/TimerHandle.h"
class UGameInstance; DECLARE_DELEGATE(FTimerDelegate); struct FTimerManagerTimerParameters { bool bLoop = false; bool bMaxOncePerFrame = false; float FirstDelay = -1.f; };
class ENGINE_API FTimerManager : public FNoncopyable {
public:
	explicit FTimerManager(UGameInstance* GameInstance = nullptr); virtual ~FTimerManager(); virtual void Tick(float DeltaTime);
	template <class UserClass> void SetTimer(FTimerHandle& InOutHandle, UserClass* InObj, typename FTimerDelegate::template TMethodPtr<UserClass> InTimerMethod, float InRate, bool InbLoop = false, float InFirstDelay = -1.f) { FakeSet(InOutHandle, FTimerDelegate::CreateUObject(InObj, InTimerMethod), InRate, InbLoop, InFirstDelay); } template <class UserClass> void SetTimer(FTimerHandle& InOutHandle, UserClass* InObj, typename FTimerDelegate::template TConstMethodPtr<UserClass> InTimerMethod, float InRate, bool InbLoop = false, float InFirstDelay = -1.f) { FakeSet(InOutHandle, FTimerDelegate::CreateUObject(InObj, InTimerMethod), InRate, InbLoop, InFirstDelay); }
	void SetTimer(FTimerHandle& InOutHandle, FTimerDelegate const& InDelegate, float InRate, bool InbLoop, float InFirstDelay = -1.f) { FakeSet(InOutHandle, InDelegate, InRate, InbLoop, InFirstDelay); } void SetTimer(FTimerHandle& InOutHandle, float InRate, bool InbLoop, float InFirstDelay = -1.f) { FakeSet(InOutHandle, FTimerDelegate(), InRate, InbLoop, InFirstDelay); } void SetTimer(FTimerHandle& InOutHandle, TFunction<void(void)>&& Callback, float InRate, bool InbLoop, float InFirstDelay = -1.f) { FakeSet(InOutHandle, FTimerDelegate::CreateLambda(MoveTemp(Callback)), InRate, InbLoop, InFirstDelay); }
	FTimerHandle SetTimerForNextTick(FTimerDelegate const& InDelegate); FTimerHandle SetTimerForNextTick(TFunction<void(void)>&& Callback) { return SetTimerForNextTick(FTimerDelegate::CreateLambda(MoveTemp(Callback))); } template <class UserClass> FTimerHandle SetTimerForNextTick(UserClass* InObj, typename FTimerDelegate::template TMethodPtr<UserClass> InTimerMethod) { return SetTimerForNextTick(FTimerDelegate::CreateUObject(InObj, InTimerMethod)); }
	void ClearTimer(FTimerHandle& InHandle); void ClearAllTimersForObject(void const* Object); void PauseTimer(FTimerHandle InHandle); void UnPauseTimer(FTimerHandle InHandle); bool IsTimerActive(FTimerHandle InHandle) const; bool IsTimerPaused(FTimerHandle InHandle) const; bool IsTimerPending(FTimerHandle InHandle) const; bool TimerExists(FTimerHandle InHandle) const; float GetTimerRate(FTimerHandle InHandle) const; float GetTimerElapsed(FTimerHandle InHandle) const; float GetTimerRemaining(FTimerHandle InHandle) const;
private: void FakeSet(FTimerHandle& h, FTimerDelegate d, float Rate, bool bLoop, float First); struct FOne { uint64 Id; FTimerDelegate D; double Rate, Next, Rest; bool bLoop, bPaused, bNextTick; uint64 Born; }; TArray<FOne> All; double Now = 0; uint64 Frame = 1, Last = 0; const FOne* Find(FTimerHandle h) const;
};
