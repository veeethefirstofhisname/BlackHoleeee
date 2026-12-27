// Engine: Components/LightComponentBase.h
#pragma once
#include "CoreMinimal.h"
#include "Components/SceneComponent.h"
namespace ECastRayTracedShadow { enum Type : int { Disabled, UseProjectSetting, Enabled }; }
#define FAKE_SET(Fn, Type, Member) void Fn(Type NewValue) { if (FakeChange(TEXT(#Fn), true)) Member = NewValue; }
#define FAKE_SET_MOVABLE(Fn, Type, Member) void Fn(Type NewValue) { if (FakeChange(TEXT(#Fn), false)) Member = NewValue; }
class ENGINE_API ULightComponentBase : public USceneComponent { FAKE_CLASS(ULightComponentBase, USceneComponent) ULightComponentBase(const FObjectInitializer& ObjectInitializer = FObjectInitializer::Get());
	float Intensity = UE_PI; FColor LightColor = FColor::White; uint32 bAffectsWorld : 1 = 1; uint32 CastShadows : 1 = 1; uint32 CastStaticShadows : 1 = 1; uint32 CastDynamicShadows : 1 = 1; uint32 bAffectTranslucentLighting : 1 = 1; uint32 bTransmission : 1 = 0; uint32 bCastVolumetricShadow : 1 = 1; uint32 bCastDeepShadow : 1 = 0; TEnumAsByte<ECastRayTracedShadow::Type> CastRaytracedShadow = ECastRayTracedShadow::UseProjectSetting; uint32 bAffectReflection : 1 = 1; uint32 bAffectGlobalIllumination : 1 = 1; float DeepShadowLayerDistribution = .5f, IndirectLightingIntensity = 1.f, VolumetricScatteringIntensity = 1.f; int32 SamplesPerPixel = 1;
	FAKE_SET(SetCastShadows, bool, CastShadows) FAKE_SET(SetCastVolumetricShadow, bool, bCastVolumetricShadow) FAKE_SET(SetCastDeepShadow, bool, bCastDeepShadow) FAKE_SET(SetCastRaytracedShadows, ECastRayTracedShadow::Type, CastRaytracedShadow) FAKE_SET(SetAffectReflection, bool, bAffectReflection) FAKE_SET(SetAffectGlobalIllumination, bool, bAffectGlobalIllumination) FAKE_SET(SetSamplesPerPixel, int, SamplesPerPixel) FLinearColor GetLightColor() const { return FLinearColor(LightColor); } virtual bool HasStaticLighting() const { return Mobility == EComponentMobility::Static; }
protected: bool FakeChange(const TCHAR* What, bool bStationaryToo); virtual bool ShouldCreateRenderState() const override { return true; } };
