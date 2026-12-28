// Engine: Engine/StaticMeshSourceData.h
#pragma once
#include "CoreMinimal.h"
#include "Engine/EngineTypes.h"
#include "MeshReductionSettings.h"
#include "PerPlatformProperties.h"
struct FMeshDescription; class UStaticMesh;
#if WITH_EDITOR
struct FStaticMeshSourceModel { FMeshBuildSettings BuildSettings; FMeshReductionSettings ReductionSettings; FPerPlatformFloat ScreenSize; FString SourceImportFilename; bool bImportWithBaseMesh = false; ENGINE_API FStaticMeshSourceModel(); ENGINE_API ~FStaticMeshSourceModel(); FStaticMeshSourceModel(FStaticMeshSourceModel&&) = default; FStaticMeshSourceModel& operator=(FStaticMeshSourceModel&&) = default; FStaticMeshSourceModel(const FStaticMeshSourceModel& o) = default; FStaticMeshSourceModel& operator=(const FStaticMeshSourceModel& o) = default; bool IsMeshDescriptionValid() const { return FakeShape.IsValid(); } private: friend class UStaticMesh; friend struct fake::FAccess; TSharedPtr<FMeshDescription> FakeShape; bool bFakeCommitted = false; };
#endif
