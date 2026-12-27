// Engine: MeshReductionSettings.h
#pragma once
#include "CoreMinimal.h"
class UScriptStruct;
#include "Containers/EnumAsByte.h"
#include "UObject/ObjectMacros.h"
namespace EMeshFeatureImportance { enum Type : int { Off, Lowest, Low, Normal, High, Highest }; } enum class EStaticMeshReductionTerimationCriterion : uint8 { Triangles, Vertices, Any };
struct ENGINE_API FMeshReductionSettings {
	float PercentTriangles = 1.f; uint32 MaxNumOfTriangles = MAX_uint32; float PercentVertices = 1.f; uint32 MaxNumOfVerts = MAX_uint32; float MaxDeviation = 0.f, PixelError = 8.f, WeldingThreshold = 0.f, HardAngleThreshold = 80.f; int32 BaseLODModel = 0; TEnumAsByte<EMeshFeatureImportance::Type> SilhouetteImportance = EMeshFeatureImportance::Normal, TextureImportance = EMeshFeatureImportance::Normal, ShadingImportance = EMeshFeatureImportance::Normal; uint8 bRecalculateNormals : 1 = 0; uint8 bGenerateUniqueLightmapUVs : 1 = 0; uint8 bKeepSymmetry : 1 = 0; uint8 bVisibilityAided : 1 = 0; uint8 bCullOccluded : 1 = 0; EStaticMeshReductionTerimationCriterion TerminationCriterion = EStaticMeshReductionTerimationCriterion::Triangles; TEnumAsByte<EMeshFeatureImportance::Type> VisibilityAggressiveness = EMeshFeatureImportance::Lowest, VertexColorImportance = EMeshFeatureImportance::Off; static UScriptStruct* StaticStruct();
};
