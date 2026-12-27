// Engine: Materials/MaterialInterface.h
#pragma once
#include "CoreMinimal.h"
#include "Containers/EnumAsByte.h"
#include "UObject/Object.h"
#include "UObject/UObjectGlobals.h"
#include "Engine/EngineTypes.h"
#include "MaterialTypes.h"
class UMaterial; class UTexture; class UPhysicalMaterial; class UMaterialInterface; enum EMaterialUsage : int { MATUSAGE_SkeletalMesh, MATUSAGE_ParticleSprites, MATUSAGE_BeamTrails, MATUSAGE_MeshParticles, MATUSAGE_StaticLighting, MATUSAGE_MorphTargets, MATUSAGE_SplineMesh, MATUSAGE_InstancedStaticMeshes, MATUSAGE_GeometryCollections, MATUSAGE_Clothing, MATUSAGE_NiagaraSprites, MATUSAGE_NiagaraRibbons, MATUSAGE_NiagaraMeshParticles, MATUSAGE_GeometryCache, MATUSAGE_Water, MATUSAGE_HairStrands, MATUSAGE_LidarPointCloud, MATUSAGE_VirtualHeightfieldMesh, MATUSAGE_Nanite, MATUSAGE_VolumetricCloud, MATUSAGE_HeterogeneousVolumes, MATUSAGE_StaticMesh, MATUSAGE_MAX };
class ENGINE_API UMaterialInterface : public UObject { FAKE_CLASS(UMaterialInterface, UObject) UMaterialInterface(const FObjectInitializer& ObjectInitializer = FObjectInitializer::Get()); virtual UMaterial* GetMaterial() { return nullptr; } virtual const UMaterial* GetMaterial() const { return nullptr; } UMaterial* GetBaseMaterial() { return GetMaterial(); } virtual EBlendMode GetBlendMode() const { return BLEND_Opaque; } virtual bool IsTwoSided() const { return false; } virtual bool IsMasked() const { return false; }
	bool GetScalarParameterValue(const FHashedMaterialParameterInfo& ParameterInfo, float& OutValue, bool bOveriddenOnly = false) const; bool GetVectorParameterValue(const FHashedMaterialParameterInfo& ParameterInfo, FLinearColor& OutValue, bool bOveriddenOnly = false) const; bool GetTextureParameterValue(const FHashedMaterialParameterInfo& ParameterInfo, UTexture*& OutValue, bool bOveriddenOnly = false) const; virtual UMaterialInterface* FakeParent() const { return nullptr; } TMap<FName, float> FakeScalars; TMap<FName, FLinearColor> FakeVectors; TMap<FName, TObjectPtr<UTexture>> FakeTextures; bool bFakeKnown = false;          // bFakeKnown: the names of its parameters are known, so a wrong name can be told
protected: virtual void FakeVisit(fake::FRefs& r) override; };
