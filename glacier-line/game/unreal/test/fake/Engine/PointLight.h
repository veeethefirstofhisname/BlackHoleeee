// Engine: Engine/PointLight.h
#pragma once
#include "CoreMinimal.h"
#include "Engine/Light.h"
class UPointLightComponent;
class ENGINE_API APointLight : public ALight { FAKE_CLASS(APointLight, ALight) APointLight(const FObjectInitializer& ObjectInitializer = FObjectInitializer::Get()); TObjectPtr<UPointLightComponent> PointLightComponent; protected: virtual void FakeVisit(fake::FRefs& r) override { Super::FakeVisit(r); fake::Refer(r, PointLightComponent); } };
