// Engine: CollisionQueryParams.h
#pragma once
#include "CoreMinimal.h"
#include "Engine/EngineTypes.h"
struct ENGINE_API FCollisionQueryParams { FName TraceTag, OwnerTag; bool bTraceComplex = false, bReturnFaceIndex = false, bReturnPhysicalMaterial = false; FCollisionQueryParams() {} FCollisionQueryParams(FName t, bool b = false, const AActor* a = nullptr) : TraceTag(t), bTraceComplex(b) { (void)a; } void AddIgnoredActor(const AActor* a) { (void)a; } static FCollisionQueryParams DefaultQueryParam; }; struct ENGINE_API FCollisionResponseParams { static FCollisionResponseParams DefaultResponseParam; };
