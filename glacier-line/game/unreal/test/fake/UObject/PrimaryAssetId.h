// CoreUObject: UObject/PrimaryAssetId.h
#pragma once
#include "UObject/NameTypes.h"
struct FPrimaryAssetType { FName Name; FPrimaryAssetType() {} FPrimaryAssetType(FName n) : Name(n) {} }; struct FPrimaryAssetId { FPrimaryAssetType PrimaryAssetType; FName PrimaryAssetName; FPrimaryAssetId() {} FPrimaryAssetId(FPrimaryAssetType t, FName n) : PrimaryAssetType(t), PrimaryAssetName(n) {} bool IsValid() const { return PrimaryAssetName != NAME_None; } };
