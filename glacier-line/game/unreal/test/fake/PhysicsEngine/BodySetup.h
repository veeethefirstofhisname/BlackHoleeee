// Engine: PhysicsEngine/BodySetup.h
#pragma once
#include "BodySetupCore.h"
#include "PhysicsEngine/AggregateGeom.h"
#include "PhysicsEngine/BodyInstance.h"
class ENGINE_API UBodySetup : public UBodySetupCore { FAKE_CLASS(UBodySetup, UBodySetupCore) UBodySetup(const FObjectInitializer& I = FObjectInitializer::Get()); FKAggregateGeom AggGeom; uint8 bAlwaysFullAnimWeight_DEPRECATED : 1 = 0; uint8 bConsiderForBounds : 1 = 1; uint8 bMeshCollideAll : 1 = 0; uint8 bDoubleSidedGeometry : 1 = 0; uint8 bGenerateNonMirroredCollision : 1 = 1; uint8 bSharedCookedData : 1 = 0; uint8 bGenerateMirroredCollision : 1 = 1; uint8 bSupportUVsAndFaceRemap : 1 = 0; uint8 bNeverNeedsCookedCollisionData : 1 = 0; FBodyInstance DefaultInstance; void InvalidatePhysicsData() {} void CreatePhysicsMeshes() {} void RemoveSimpleCollision() {} void ClearPhysicsMeshes() {} };
