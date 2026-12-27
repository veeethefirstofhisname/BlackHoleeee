// Engine: Sound/SoundClass.h
#pragma once
#include "CoreMinimal.h"
#include "UObject/Object.h"
#include "UObject/UObjectGlobals.h"
struct FSoundClassProperties { float Volume = 1.f, Pitch = 1.f, LowPassFilterFrequency = 20000.f, AttenuationDistanceScale = 1.f; uint8 bIsUISound : 1 = 0; uint8 bIsMusic : 1 = 0; }; class ENGINE_API USoundClass : public UObject { FAKE_CLASS(USoundClass, UObject) USoundClass(const FObjectInitializer& ObjectInitializer = FObjectInitializer::Get()); FSoundClassProperties Properties; };
