// Engine: Engine/ExponentialHeightFog.h
#pragma once
#include "CoreMinimal.h"
#include "GameFramework/Info.h"
class UExponentialHeightFogComponent;
class ENGINE_API AExponentialHeightFog : public AInfo { FAKE_CLASS(AExponentialHeightFog, AInfo) AExponentialHeightFog(const FObjectInitializer& ObjectInitializer = FObjectInitializer::Get()); UExponentialHeightFogComponent* GetComponent() const { return Component; } protected: virtual void FakeVisit(fake::FRefs& r) override { Super::FakeVisit(r); fake::Refer(r, Component); } private: TObjectPtr<UExponentialHeightFogComponent> Component; };
