// Engine: Sound/SoundWave.h
#pragma once
#include "CoreMinimal.h"
#include "Sound/SoundBase.h"
#include "Sound/SoundGroups.h"
#include "Serialization/BulkData.h"
enum class ESoundWaveLoadingBehavior : uint8 { Inherited = 0, RetainOnLoad = 1, PrimeOnLoad = 2, LoadOnDemand = 3, ForceInline = 4, Uninitialized = 0xff };
class ENGINE_API USoundWave : public USoundBase { FAKE_CLASS(USoundWave, USoundBase) USoundWave(const FObjectInitializer& ObjectInitializer = FObjectInitializer::Get()); TEnumAsByte<ESoundGroup> SoundGroup = SOUNDGROUP_Default; uint8 bLooping : 1 = 0; uint8 bStreaming_DEPRECATED : 1 = 0; float Volume = 1.f, Pitch = 1.f; int32 NumChannels = 1; ESoundWaveLoadingBehavior LoadingBehavior = ESoundWaveLoadingBehavior::Inherited; virtual bool IsLooping() const override { return bLooping; } virtual float GetVolumeMultiplier() const override { return Volume; } virtual float GetPitchMultiplier() const override { return Pitch; } virtual float GetDuration() const override { return bLooping ? 10000.f : Duration; } float GetSampleRateForCurrentPlatform() const { return (float)SampleRate; } virtual void SetSampleRate(uint32 InSampleRate) { SampleRate = (int32)InSampleRate; } protected: int32 SampleRate = 48000; };
