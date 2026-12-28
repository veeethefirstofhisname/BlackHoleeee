// Engine: Engine/SkeletalMesh.h
#pragma once
#include "CoreMinimal.h"
#include "Animation/Skeleton.h"
#include "Engine/EngineTypes.h"
#include "Engine/SkinnedAsset.h"
struct ENGINE_API FSkeletalMaterial { TObjectPtr<UMaterialInterface> MaterialInterface; FName MaterialSlotName, ImportedMaterialSlotName; };
class ENGINE_API USkeletalMesh : public USkinnedAsset { FAKE_CLASS(USkeletalMesh, USkinnedAsset) USkeletalMesh(const FObjectInitializer& ObjectInitializer = FObjectInitializer::Get()); USkeleton* GetSkeleton() const { return FakeSkeleton; } const TArray<FSkeletalMaterial>& GetMaterials() const { return FakeMaterials; } virtual FBoxSphereBounds GetBounds() const override { return FakeBounds; } FBoxSphereBounds GetImportedBounds() const { return FakeBounds; } TObjectPtr<USkeleton> FakeSkeleton; TArray<FSkeletalMaterial> FakeMaterials; FBoxSphereBounds FakeBounds = FBoxSphereBounds(FVector(0.0, 0.0, 90.0), FVector(30.0, 30.0, 90.0), 99.5); protected: virtual void FakeVisit(fake::FRefs& r) override; };
