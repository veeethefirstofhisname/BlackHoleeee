// CoreUObject: UObject/UObjectBaseUtility.h
#pragma once
#include "UObject/UObjectBase.h"
class COREUOBJECT_API UObjectBaseUtility : public UObjectBase {
public:
	UObjectBaseUtility() {} UObjectBaseUtility(EObjectFlags InFlags) : UObjectBase(InFlags) {}
	void SetFlags(EObjectFlags NewFlags) { check(!(NewFlags & (RF_MarkAsNative | RF_MarkAsRootSet))); SetFlagsTo(GetFlags() | NewFlags); } void ClearFlags(EObjectFlags NewFlags) { SetFlagsTo(GetFlags() & ~NewFlags); } bool HasAnyFlags(EObjectFlags FlagsToCheck) const { return (GetFlags() & FlagsToCheck) != RF_NoFlags; } bool HasAllFlags(EObjectFlags FlagsToCheck) const { return (GetFlags() & FlagsToCheck) == FlagsToCheck; } EObjectFlags GetMaskedFlags(EObjectFlags Mask = (EObjectFlags)0xffffffffu) const { return GetFlags() & Mask; }
	void AddToRoot(); void RemoveFromRoot(); bool IsRooted() const; void MarkAsGarbage(); void ClearGarbage(); bool IsUnreachable() const { return false; } virtual bool CanBeClusterRoot() const { return false; } virtual bool CanBeInCluster() const { return true; }
	FString GetFullName(const UObject* StopOuter = nullptr) const; FString GetPathName(const UObject* StopOuter = nullptr) const; FString GetName() const { return GetFName().ToString(); } void GetName(FString& ResultString) const { ResultString = GetName(); } FString GetFullGroupName(bool bStartWithOuter) const;
	UPackage* GetPackage() const; UPackage* GetOutermost() const { return GetPackage(); } UObject* GetTypedOuter(UClass* Target) const; template <typename T> T* GetTypedOuter() const { return (T*)GetTypedOuter(T::StaticClass()); } bool IsIn(const UObject* SomeOuter) const; bool IsInOuter(const UObject* SomeOuter) const { return IsIn(SomeOuter); }
	bool MarkPackageDirty() const; bool IsTemplate(EObjectFlags TemplateTypes = RF_ArchetypeObject | RF_ClassDefaultObject) const; bool IsDefaultSubobject() const { return HasAnyFlags(RF_DefaultSubObject); }
	template <class OtherClassType> bool IsA(OtherClassType SomeBase) const { return FakeIsA(SomeBase); } template <class T> bool IsA() const { return FakeIsA(T::StaticClass()); }
private:
	bool FakeIsA(const UClass* C) const;
};
