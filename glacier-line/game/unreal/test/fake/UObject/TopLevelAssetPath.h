// CoreUObject: UObject/TopLevelAssetPath.h
#pragma once
#include "CoreMinimal.h"
struct COREUOBJECT_API FTopLevelAssetPath {
	FTopLevelAssetPath() {} FTopLevelAssetPath(FName InPackageName, FName InAssetName) : PackageName(InPackageName), AssetName(InAssetName) {} explicit FTopLevelAssetPath(const FString& Path) { TrySetPath(Path); } explicit FTopLevelAssetPath(const UObject* InObject);
	bool TrySetPath(const FString& Path); bool TrySetPath(FName p, FName a) { PackageName = p; AssetName = a; return IsValid(); } FName GetPackageName() const { return PackageName; } FName GetAssetName() const { return AssetName; } FString ToString() const { return IsNull() ? FString() : AssetName.IsNone() ? PackageName.ToString() : PackageName.ToString() + TEXT(".") + AssetName.ToString(); } bool IsValid() const { return !PackageName.IsNone(); } bool IsNull() const { return PackageName.IsNone(); } void Reset() { *this = FTopLevelAssetPath(); } bool operator==(const FTopLevelAssetPath& o) const { return PackageName == o.PackageName && AssetName == o.AssetName; } friend uint32 GetTypeHash(const FTopLevelAssetPath& p) { return HashCombineFast(GetTypeHash(p.PackageName), GetTypeHash(p.AssetName)); }
private: FName PackageName, AssetName;
};
