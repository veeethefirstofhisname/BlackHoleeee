// Engine: Engine/Light.h
#pragma once
#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
class ULightComponent;
class ENGINE_API ALight : public AActor { FAKE_CLASS(ALight, AActor) ALight(const FObjectInitializer& ObjectInitializer = FObjectInitializer::Get()); ULightComponent* GetLightComponent() const { return LightComponent; } void SetMobility(EComponentMobility::Type InMobility); uint32 bEnabled : 1 = 1; protected: virtual void FakeVisit(fake::FRefs& r) override { Super::FakeVisit(r); fake::Refer(r, LightComponent); } TObjectPtr<ULightComponent> LightComponent; };
