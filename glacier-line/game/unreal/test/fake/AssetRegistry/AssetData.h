// CoreUObject: AssetRegistry/AssetData.h
#pragma once
#include "CoreMinimal.h"
#include "UObject/SoftObjectPath.h"
#include "UObject/TopLevelAssetPath.h"
#include "Templates/Casts.h"
class UPackage;
struct COREUOBJECT_API FAssetData {
	FName PackageName, PackagePath, AssetName; FTopLevelAssetPath AssetClassPath; uint32 PackageFlags = 0; TMap<FName, FString> TagsAndValuesFake; static bool FakeCarries(FName Key); FAssetData() {} FAssetData(const UObject* InAsset, bool bAllowBlueprintClass = false); FAssetData(FName InPackageName, FName InPackagePath, FName InAssetName, FTopLevelAssetPath c) : PackageName(InPackageName), PackagePath(InPackagePath), AssetName(InAssetName), AssetClassPath(c) {}
	bool IsValid() const { return PackageName != NAME_None; } explicit operator bool() const = delete; bool IsAssetLoaded() const; UObject* GetAsset() const; UClass* GetClass() const; FSoftObjectPath GetSoftObjectPath() const { return FSoftObjectPath(FTopLevelAssetPath(PackageName, AssetName)); } FString GetObjectPathString() const { return PackageName.ToString() + TEXT(".") + AssetName.ToString(); } FString GetFullName() const; UPackage* GetPackage() const; bool IsUAsset() const { return true; } bool IsRedirector() const { return false; }
	bool GetTagValue(const FName Tag, FString& Out) const { const FString* p = TagsAndValuesFake.Find(Tag); if (p) Out = *p; return p; } bool GetTagValue(const FName Tag, FName& Out) const { const FString* p = TagsAndValuesFake.Find(Tag); if (p) Out = FName(**p); return p; } bool GetTagValue(const FName Tag, int32& Out) const { const FString* p = TagsAndValuesFake.Find(Tag); if (p) Out = FCString::Atoi(**p); return p; } bool operator==(const FAssetData& o) const { return PackageName == o.PackageName && AssetName == o.AssetName; }
};
