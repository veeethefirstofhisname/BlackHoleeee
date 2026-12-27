// Engine: Components/PointLightComponent.h
#pragma once
#include "CoreMinimal.h"
#include "Components/LocalLightComponent.h"
class ENGINE_API UPointLightComponent : public ULocalLightComponent { FAKE_CLASS(UPointLightComponent, ULocalLightComponent) UPointLightComponent(const FObjectInitializer& ObjectInitializer = FObjectInitializer::Get()); uint32 bUseInverseSquaredFalloff : 1 = 1; float LightFalloffExponent = 8.f, SourceRadius = 0.f, SoftSourceRadius = 0.f, SourceLength = 0.f; FAKE_SET(SetUseInverseSquaredFalloff, bool, bUseInverseSquaredFalloff) FAKE_SET(SetLightFalloffExponent, float, LightFalloffExponent) FAKE_SET(SetInverseExposureBlend, float, InverseExposureBlend) FAKE_SET(SetSourceRadius, float, SourceRadius) FAKE_SET(SetSoftSourceRadius, float, SoftSourceRadius) FAKE_SET(SetSourceLength, float, SourceLength) };
