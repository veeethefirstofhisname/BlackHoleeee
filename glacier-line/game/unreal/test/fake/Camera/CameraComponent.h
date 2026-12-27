// Engine: Camera/CameraComponent.h
#pragma once
#include "CoreMinimal.h"
#include "Components/SceneComponent.h"
#include "Camera/CameraTypes.h"
#include "Engine/BlendableInterface.h"
#include "Engine/Scene.h"
class ENGINE_API UCameraComponent : public USceneComponent { FAKE_CLASS(UCameraComponent, USceneComponent) UCameraComponent(const FObjectInitializer& ObjectInitializer = FObjectInitializer::Get());
	float FieldOfView = 90.f, OrthoWidth = 1536.f, OrthoNearClipPlane = 0.f, OrthoFarClipPlane = 2097152.f, AspectRatio = 1.777778f, FirstPersonFieldOfView = 90.f, FirstPersonScale = 1.f, PostProcessBlendWeight = 1.f, Overscan = 0.f; uint8 bConstrainAspectRatio : 1 = 0; uint8 bUseFieldOfViewForLOD : 1 = 1; uint8 bLockToHmd : 1 = 1; uint8 bUsePawnControlRotation : 1 = 0; uint8 bEnableFirstPersonFieldOfView : 1 = 0; uint8 bEnableFirstPersonScale : 1 = 0; TEnumAsByte<ECameraProjectionMode::Type> ProjectionMode = ECameraProjectionMode::Perspective; FPostProcessSettings PostProcessSettings;
	virtual void SetFieldOfView(float InFieldOfView) { FieldOfView = InFieldOfView; } void SetAspectRatio(float InAspectRatio) { AspectRatio = InAspectRatio; } void SetConstraintAspectRatio(bool bInConstrainAspectRatio) { bConstrainAspectRatio = bInConstrainAspectRatio; } void SetUseFieldOfViewForLOD(bool b) { bUseFieldOfViewForLOD = b; } void SetProjectionMode(ECameraProjectionMode::Type InProjectionMode) { ProjectionMode = InProjectionMode; } void SetPostProcessBlendWeight(float InPostProcessBlendWeight) { PostProcessBlendWeight = InPostProcessBlendWeight; } virtual void GetCameraView(float DeltaTime, FMinimalViewInfo& DesiredView); virtual void NotifyCameraCut() {} void AddOrUpdateBlendable(TScriptInterface<IBlendableInterface> InBlendableObject, float InWeight = 1.0f) { PostProcessSettings.AddBlendable(InBlendableObject.GetObject(), InWeight); }
protected: virtual void FakeVisit(fake::FRefs& r) override { Super::FakeVisit(r); PostProcessSettings.FakeVisit(r); } };
