// CoreUObject: UObject/SoftObjectPath.h
#pragma once
#include "CoreMinimal.h"
#include "UObject/TopLevelAssetPath.h"
class UObject; class UClass;
struct COREUOBJECT_API FSoftObjectPath {
	FSoftObjectPath() {} FSoftObjectPath(const FString& Path) { SetPath(Path); } explicit FSoftObjectPath(FTopLevelAssetPath InAssetPath, FString InSubPathString = FString()) : AssetPath(InAssetPath), SubPathString(MoveTemp(InSubPathString)) {} explicit FSoftObjectPath(const TCHAR* Path) { SetPath(FString(Path)); } FSoftObjectPath(const UObject* InObject); FSoftObjectPath(TYPE_OF_NULLPTR) {}
	FString ToString() const { return SubPathString.IsEmpty() ? AssetPath.ToString() : AssetPath.ToString() + TEXT(":") + SubPathString; } FTopLevelAssetPath GetAssetPath() const { return AssetPath; } FString GetLongPackageName() const { return AssetPath.GetPackageName().ToString(); } FName GetLongPackageFName() const { return AssetPath.GetPackageName(); } FString GetAssetName() const { return AssetPath.GetAssetName().ToString(); } FString GetSubPathString() const { return SubPathString; } FString GetAssetPathString() const { return AssetPath.ToString(); }
	void SetPath(const FString& Path); UObject* TryLoad(void* InLoadContext = nullptr) const; UObject* ResolveObject() const; void Reset() { *this = FSoftObjectPath(); } bool IsValid() const { return AssetPath.IsValid(); } bool IsNull() const { return AssetPath.IsNull(); } bool IsAsset() const { return !IsNull() && SubPathString.IsEmpty(); } bool IsSubobject() const { return !SubPathString.IsEmpty(); } bool operator==(const FSoftObjectPath& o) const { return AssetPath == o.AssetPath && SubPathString == o.SubPathString; } friend uint32 GetTypeHash(const FSoftObjectPath& p) { return GetTypeHash(p.AssetPath); }
private: FTopLevelAssetPath AssetPath; FString SubPathString;
};
struct COREUOBJECT_API FSoftClassPath : public FSoftObjectPath { FSoftClassPath() {} FSoftClassPath(const FString& p) : FSoftObjectPath(p) {} FSoftClassPath(const UClass* c); template <typename T> UClass* TryLoadClass() const { return FakeLoad(T::StaticClass()); } UClass* ResolveClass() const { return FakeLoad(nullptr); } private: UClass* FakeLoad(UClass* Base) const; };
