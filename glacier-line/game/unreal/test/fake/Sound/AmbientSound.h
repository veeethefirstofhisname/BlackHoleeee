// Engine: Sound/AmbientSound.h
#pragma once
#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
class UAudioComponent;
class ENGINE_API AAmbientSound : public AActor { FAKE_CLASS(AAmbientSound, AActor) AAmbientSound(const FObjectInitializer& ObjectInitializer = FObjectInitializer::Get()); UAudioComponent* GetAudioComponent() const { return AudioComponent; } protected: virtual void FakeVisit(fake::FRefs& r) override; private: TObjectPtr<UAudioComponent> AudioComponent; };
