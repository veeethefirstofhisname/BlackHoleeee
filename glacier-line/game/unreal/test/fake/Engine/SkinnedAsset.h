// Engine: Engine/SkinnedAsset.h
#pragma once
#include "CoreMinimal.h"
#include "Engine/StreamableRenderAsset.h"
class USkeleton; class UMaterialInterface;
class ENGINE_API USkinnedAsset : public UStreamableRenderAsset { FAKE_CLASS(USkinnedAsset, UStreamableRenderAsset) USkinnedAsset(const FObjectInitializer& ObjectInitializer = FObjectInitializer::Get()); };
