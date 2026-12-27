// Engine: Sound/SoundCue.h
#pragma once
#include "CoreMinimal.h"
#include "Sound/SoundBase.h"
class ENGINE_API USoundCue : public USoundBase { FAKE_CLASS(USoundCue, USoundBase) USoundCue(const FObjectInitializer& ObjectInitializer = FObjectInitializer::Get()); float VolumeMultiplier = .75f, PitchMultiplier = 1.f; };
