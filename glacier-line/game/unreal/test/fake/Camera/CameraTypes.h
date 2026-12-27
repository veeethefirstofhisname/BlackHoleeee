// Engine: Camera/CameraTypes.h
#pragma once
#include "CoreMinimal.h"
#include "Engine/EngineBaseTypes.h"
#include "Engine/EngineTypes.h"
#include "Engine/Scene.h"
namespace ECameraProjectionMode { enum Type : int { Perspective, Orthographic }; } enum EAspectRatioAxisConstraint : int { AspectRatio_MaintainYFOV, AspectRatio_MaintainXFOV, AspectRatio_MajorAxisFOV, AspectRatio_MAX };
struct ENGINE_API FMinimalViewInfo { FVector Location = FVector::ZeroVector; FRotator Rotation = FRotator::ZeroRotator; float FOV = 90.f, DesiredFOV = 90.f, FirstPersonFOV = 90.f, FirstPersonScale = 1.f, OrthoWidth = 512.f; float OrthoNearClipPlane = 0.f, OrthoFarClipPlane = 0.f, PerspectiveNearClipPlane = -1.f, AspectRatio = 1.33333333f; TOptional<EAspectRatioAxisConstraint> AspectRatioAxisConstraint; uint8 bConstrainAspectRatio : 1 = 0; uint8 bUseFieldOfViewForLOD : 1 = 1; TEnumAsByte<ECameraProjectionMode::Type> ProjectionMode = ECameraProjectionMode::Perspective; float PostProcessBlendWeight = 0.f; FPostProcessSettings PostProcessSettings; FVector2D OffCenterProjectionOffset = FVector2D::ZeroVector; };
