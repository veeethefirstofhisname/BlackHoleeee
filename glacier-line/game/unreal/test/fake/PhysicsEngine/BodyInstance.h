// Engine: PhysicsEngine/BodyInstance.h
#pragma once
#include "CoreMinimal.h"
#include "Engine/EngineTypes.h"
struct ENGINE_API FBodyInstance { FName GetCollisionProfileName() const { return Profile; } void SetCollisionProfileName(FName InCollisionProfileName); void SetCollisionEnabled(ECollisionEnabled::Type NewType, bool bUpdatePhysicsFilterData = true) { (void)bUpdatePhysicsFilterData; Enabled = NewType; Profile = FName(TEXT("Custom")); } ECollisionEnabled::Type GetCollisionEnabled(bool bCheckOwner = true) const { (void)bCheckOwner; return Enabled; } uint8 bSimulatePhysics : 1 = 0; private: FName Profile = FName(TEXT("BlockAllDynamic")); ECollisionEnabled::Type Enabled = ECollisionEnabled::QueryAndPhysics; };
