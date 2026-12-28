// Engine: Engine/SkinnedAsset.h
#pragma once
#include "CoreMinimal.h"
#include "Engine/StreamableRenderAsset.h"
#include "ReferenceSkeleton.h"
class USkeleton; class UMaterialInterface;
class ENGINE_API USkinnedAsset : public UStreamableRenderAsset { FAKE_CLASS(USkinnedAsset, UStreamableRenderAsset) USkinnedAsset(const FObjectInitializer& ObjectInitializer = FObjectInitializer::Get()); virtual const FReferenceSkeleton& GetRefSkeleton() const { return FakeRef; } virtual FBoxSphereBounds GetBounds() const { return FBoxSphereBounds(FVector::ZeroVector, FVector::ZeroVector, 0.0); } FReferenceSkeleton FakeRef; };
