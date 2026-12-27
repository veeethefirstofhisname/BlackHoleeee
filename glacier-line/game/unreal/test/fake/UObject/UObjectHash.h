// CoreUObject: UObject/UObjectHash.h
#pragma once
#include "UObject/UObjectGlobals.h"
enum class EGetObjectsFlags { None = 0, IncludeNestedObjects = 1 << 0, IncludeDerivedClasses = 1 << 1 }; ENUM_CLASS_FLAGS(EGetObjectsFlags)
COREUOBJECT_API void GetObjectsWithOuter(const UObject* Outer, TArray<UObject*>& Results, EGetObjectsFlags Flags = EGetObjectsFlags::IncludeNestedObjects, EObjectFlags ExclusionFlags = RF_NoFlags); COREUOBJECT_API void GetDerivedClasses(const UClass* ClassToLookFor, TArray<UClass*>& Results, bool bRecursive = true); COREUOBJECT_API void GetObjectsOfClass(const UClass* ClassToLookFor, TArray<UObject*>& Results, bool bIncludeDerivedClasses = true, EObjectFlags ExcludeFlags = RF_ClassDefaultObject);
