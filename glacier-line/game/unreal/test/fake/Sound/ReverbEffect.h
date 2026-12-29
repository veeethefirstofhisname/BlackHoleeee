// Engine: Sound/ReverbEffect.h
#pragma once
#include "CoreMinimal.h"
#include "UObject/Object.h"
#include "UObject/UObjectGlobals.h"
class ENGINE_API UReverbEffect : public UObject { FAKE_CLASS(UReverbEffect, UObject) UReverbEffect(const FObjectInitializer& ObjectInitializer = FObjectInitializer::Get()); uint8 bBypassEarlyReflections : 1 = 0; float ReflectionsDelay = .007f, GainHF = .89f, ReflectionsGain = .05f; uint8 bBypassLateReflections : 1 = 0; float LateDelay = .011f, DecayTime = 1.49f, Density = 1.f, Diffusion = 1.f, AirAbsorptionGainHF = .994f, DecayHFRatio = .83f, LateGain = 1.26f, Gain = .32f; };
