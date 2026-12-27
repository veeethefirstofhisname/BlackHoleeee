// Engine: StaticMeshResources.h
#pragma once
#include "CoreMinimal.h"
#include "Engine/StaticMesh.h"
#include "Templates/UniquePtr.h"
#include "Rendering/PositionVertexBuffer.h"
struct FStaticMeshSection { int32 MaterialIndex = 0; uint32 FirstIndex = 0, NumTriangles = 0, MinVertexIndex = 0, MaxVertexIndex = 0; bool bEnableCollision = false, bCastShadow = true, bVisibleInRayTracing = true, bForceOpaque = false; };
struct FStaticMeshVertexBuffers { FPositionVertexBuffer PositionVertexBuffer; }; struct ENGINE_API FStaticMeshLODResources { typedef TArray<FStaticMeshSection> FStaticMeshSectionArray; FStaticMeshSectionArray Sections; FStaticMeshVertexBuffers VertexBuffers; float MaxDeviation = 0.f; int32 FakeTriangles = 0, FakeVertices = 0, FakeChannels = 1; int32 GetNumTriangles() const { return FakeTriangles; } int32 GetNumVertices() const { return FakeVertices; } int32 GetNumTexCoords() const { return FakeChannels; } }; typedef TArray<FStaticMeshLODResources> FStaticMeshLODResourcesArray;
class ENGINE_API FStaticMeshRenderData { public: FStaticMeshLODResourcesArray LODResources; FBoxSphereBounds Bounds; FPerPlatformFloat ScreenSize[8]; bool HasValidNaniteData() const { return FakeNanite > 0; } int32 FakeNanite = 0; };
