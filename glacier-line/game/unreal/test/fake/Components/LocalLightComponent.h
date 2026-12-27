// Engine: Components/LocalLightComponent.h
#pragma once
#include "CoreMinimal.h"
#include "Engine/Scene.h"
#include "Components/LightComponent.h"
class ENGINE_API ULocalLightComponent : public ULightComponent { FAKE_CLASS(ULocalLightComponent, ULightComponent) ULocalLightComponent(const FObjectInitializer& ObjectInitializer = FObjectInitializer::Get()); ELightUnits IntensityUnits = ELightUnits::Unitless; float InverseExposureBlend = 0.f, AttenuationRadius = 1000.f; FAKE_SET_MOVABLE(SetAttenuationRadius, float, AttenuationRadius) void SetIntensityUnits(ELightUnits NewIntensityUnits); static float GetUnitsConversionFactor(ELightUnits SrcUnits, ELightUnits TargetUnits, float CosHalfConeAngle = -1); };
