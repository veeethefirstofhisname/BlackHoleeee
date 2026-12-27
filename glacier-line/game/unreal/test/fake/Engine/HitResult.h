// Engine: Engine/HitResult.h
#pragma once
#include "CoreMinimal.h"
#include "UObject/WeakObjectPtrTemplates.h"
class AActor; class UPrimitiveComponent;
struct ENGINE_API FHitResult { int32 FaceIndex = INDEX_NONE; float Time = 1.f, Distance = 0.f; FVector Location = FVector::ZeroVector, ImpactPoint = FVector::ZeroVector, Normal = FVector::ZeroVector, ImpactNormal = FVector::ZeroVector, TraceStart = FVector::ZeroVector, TraceEnd = FVector::ZeroVector; float PenetrationDepth = 0.f; uint8 bBlockingHit : 1 = 0; uint8 bStartPenetrating : 1 = 0; TWeakObjectPtr<UPrimitiveComponent> Component; FName BoneName; AActor* GetActor() const { return nullptr; } UPrimitiveComponent* GetComponent() const { return Component.Get(); } bool IsValidBlockingHit() const { return bBlockingHit && !bStartPenetrating; } FHitResult() {} explicit FHitResult(EForceInit) {} };
