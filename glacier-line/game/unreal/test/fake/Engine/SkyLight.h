// Engine: Engine/SkyLight.h
#pragma once
#include "CoreMinimal.h"
#include "GameFramework/Info.h"
class USkyLightComponent;
class ENGINE_API ASkyLight : public AInfo { FAKE_CLASS(ASkyLight, AInfo) ASkyLight(const FObjectInitializer& ObjectInitializer = FObjectInitializer::Get()); USkyLightComponent* GetLightComponent() const { return LightComponent; } protected: virtual void FakeVisit(fake::FRefs& r) override { Super::FakeVisit(r); fake::Refer(r, LightComponent); } private: TObjectPtr<USkyLightComponent> LightComponent; };
