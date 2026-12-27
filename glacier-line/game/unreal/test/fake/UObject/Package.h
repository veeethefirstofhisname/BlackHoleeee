// CoreUObject: UObject/Package.h
#pragma once
#include "UObject/Object.h"
#include "UObject/ObjectMacros.h"
#include "UObject/MetaData.h"
#include "UObject/SavePackage.h"
#include "UObject/UObjectGlobals.h"

class COREUOBJECT_API UPackage : public UObject {
	FAKE_CLASS(UPackage, UObject) UPackage(const FObjectInitializer& I);
	void SetDirtyFlag(bool bInIsDirty) { bDirty = bInIsDirty; } bool IsDirty() const { return bDirty; } void MarkAsFullyLoaded() { bFull = true; } bool IsFullyLoaded() const { return bFull; } void FullyLoad() { bFull = true; } void SetPackageFlags(uint32 f) { Flags |= f; } void ClearPackageFlags(uint32 f) { Flags &= ~f; } bool HasAnyPackageFlags(uint32 f) const { return (Flags & f) != 0; } uint32 GetPackageFlags() const { return Flags; } bool ContainsMap() const { return HasAnyPackageFlags(PKG_ContainsMap); }
#if WITH_METADATA
	FMetaData& GetMetaData() { return Meta; } bool HasMetaData() const { return true; }
#endif
#if WITH_EDITOR
	static bool SavePackage(UPackage* InOuter, UObject* InAsset, const TCHAR* Filename, const FSavePackageArgs& SaveArgs); static FSavePackageResultStruct Save(UPackage* InOuter, UObject* InAsset, const TCHAR* Filename, const FSavePackageArgs& SaveArgs);
#endif
	static bool IsEmptyPackage(UPackage* Package, const UObject* LastReferencer = nullptr);
	bool bFakeOnDisk = false;
private: bool bDirty = false, bFull = false; uint32 Flags = 0;
#if WITH_METADATA
	FMetaData Meta;
#endif
};
