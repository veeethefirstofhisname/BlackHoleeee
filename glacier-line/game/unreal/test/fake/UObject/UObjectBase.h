// CoreUObject: UObject/UObjectBase.h
#pragma once
#include "CoreMinimal.h"
#include "UObject/ObjectMacros.h"
class UPackage;
class COREUOBJECT_API UObjectBase {
	friend struct fake::FAccess;
protected:
	UObjectBase(); UObjectBase(EObjectFlags InFlags);
public:
	virtual ~UObjectBase(); virtual void RegisterDependencies() {} bool IsValidLowLevel() const; bool IsValidLowLevelFast(bool bRecursive = true) const;
	inline uint32 GetUniqueID() const { return (uint32)InternalIndex; } inline UClass* GetClass() const { return ClassPrivate; } inline UObject* GetOuter() const { return OuterPrivate; } inline FName GetFName() const { return NamePrivate; } inline EObjectFlags GetFlags() const { return ObjectFlags; }
protected:
	inline void SetFlagsTo(EObjectFlags NewFlags) { ObjectFlags = NewFlags; }
private:
	EObjectFlags ObjectFlags; int32 InternalIndex; UClass* ClassPrivate; FName NamePrivate; UObject* OuterPrivate;
	int32 FakeSerial = 0, FakeRoots = 0; bool bFakeGarbage = false, bFakeMark = false, bFakeNew = false;          // number for weak pointers; how often it was added to the roots; marked for the end; reached by the collector; its constructor runs
};
