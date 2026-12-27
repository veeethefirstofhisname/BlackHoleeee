// Engine: Components/SpotLightComponent.h
#pragma once
#include "CoreMinimal.h"
#include "Components/PointLightComponent.h"
class ENGINE_API USpotLightComponent : public UPointLightComponent { FAKE_CLASS(USpotLightComponent, UPointLightComponent) USpotLightComponent(const FObjectInitializer& ObjectInitializer = FObjectInitializer::Get()); float InnerConeAngle = 0.f, OuterConeAngle = 44.f; FAKE_SET_MOVABLE(SetInnerConeAngle, float, InnerConeAngle) FAKE_SET_MOVABLE(SetOuterConeAngle, float, OuterConeAngle) float GetHalfConeAngle() const { return FMath::DegreesToRadians(FMath::Clamp(OuterConeAngle, 1.f, 89.f)); } };
