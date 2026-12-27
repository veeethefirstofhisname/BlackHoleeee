// Engine: Sound/SoundBase.h
#pragma once
#include "CoreMinimal.h"
#include "UObject/Object.h"
#include "UObject/UObjectGlobals.h"
#include "Sound/SoundConcurrency.h"
class USoundAttenuation; class USoundClass; struct FSoundAttenuationSettings; enum class EVirtualizationMode : uint8 { Disabled, PlayWhenSilent, Restart, SeekRestart };
class ENGINE_API USoundBase : public UObject { FAKE_CLASS(USoundBase, UObject) USoundBase(const FObjectInitializer& ObjectInitializer = FObjectInitializer::Get()); TObjectPtr<USoundClass> SoundClassObject; uint8 bDebug : 1 = 0; uint8 bOverrideConcurrency : 1 = 0; TSet<TObjectPtr<USoundConcurrency>> ConcurrencySet; FSoundConcurrencySettings ConcurrencyOverrides; TObjectPtr<USoundAttenuation> AttenuationSettings; EVirtualizationMode VirtualizationMode = EVirtualizationMode::Disabled; float Duration = 0.f, MaxDistance = 0.f, TotalSamples = 0.f, Priority = 1.f; virtual bool IsPlayable() const { return true; } virtual bool IsLooping() const { return false; } bool IsOneShot() const { return !IsLooping(); } virtual float GetVolumeMultiplier() const { return 1.f; } virtual float GetPitchMultiplier() const { return 1.f; } virtual float GetDuration() const { return Duration; } virtual float GetMaxDistance() const { return MaxDistance; } const FSoundAttenuationSettings* GetAttenuationSettingsToApply() const; protected: virtual void FakeVisit(fake::FRefs& r) override; };
