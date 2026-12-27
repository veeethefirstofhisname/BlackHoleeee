// Engine: Sound/SoundConcurrency.h
#pragma once
#include "CoreMinimal.h"
#include "UObject/Object.h"
#include "UObject/UObjectGlobals.h"
namespace EMaxConcurrentResolutionRule { enum Type : int { PreventNew, StopOldest, StopFarthestThenPreventNew, StopFarthestThenOldest, StopLowestPriority, StopQuietest, StopLowestPriorityThenPreventNew, Count }; } struct ENGINE_API FSoundConcurrencySettings { int32 MaxCount = 16; uint8 bLimitToOwner : 1 = 0; TEnumAsByte<EMaxConcurrentResolutionRule::Type> ResolutionRule = EMaxConcurrentResolutionRule::StopFarthestThenOldest; float RetriggerTime = 0.f; }; class ENGINE_API USoundConcurrency : public UObject { FAKE_CLASS(USoundConcurrency, UObject) USoundConcurrency(const FObjectInitializer& ObjectInitializer = FObjectInitializer::Get()); FSoundConcurrencySettings Concurrency; };
