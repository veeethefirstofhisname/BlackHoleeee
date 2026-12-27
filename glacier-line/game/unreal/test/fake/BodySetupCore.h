// PhysicsCore: BodySetupCore.h
#pragma once
#include "CoreMinimal.h"
#include "Containers/EnumAsByte.h"
#include "UObject/UObjectGlobals.h"
#include "BodySetupEnums.h"
class PHYSICSCORE_API UBodySetupCore : public UObject { FAKE_CLASS(UBodySetupCore, UObject) UBodySetupCore(const FObjectInitializer& I = FObjectInitializer::Get()); FName BoneName; TEnumAsByte<ECollisionTraceFlag> CollisionTraceFlag = CTF_UseDefault; };
