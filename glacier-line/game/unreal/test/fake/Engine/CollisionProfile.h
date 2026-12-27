// Engine: Engine/CollisionProfile.h
#pragma once
#include "CoreMinimal.h"
#include "UObject/UObjectGlobals.h"
class ENGINE_API UCollisionProfile : public UObject { FAKE_CLASS(UCollisionProfile, UObject) UCollisionProfile(const FObjectInitializer& I = FObjectInitializer::Get()); static const FName NoCollision_ProfileName, BlockAll_ProfileName, PhysicsActor_ProfileName, BlockAllDynamic_ProfileName, Pawn_ProfileName, Vehicle_ProfileName, DefaultProjectile_ProfileName; static const FName CustomCollisionProfileName; static UCollisionProfile* Get(); };
