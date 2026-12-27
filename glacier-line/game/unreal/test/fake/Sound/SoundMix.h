// Engine: Sound/SoundMix.h
#pragma once
#include "CoreMinimal.h"
#include "UObject/Object.h"
#include "UObject/UObjectGlobals.h"
class ENGINE_API USoundMix : public UObject { FAKE_CLASS(USoundMix, UObject) USoundMix(const FObjectInitializer& ObjectInitializer = FObjectInitializer::Get()); float InitialDelay = 0.f, FadeInTime = .2f, Duration = -1.f, FadeOutTime = .2f; };
