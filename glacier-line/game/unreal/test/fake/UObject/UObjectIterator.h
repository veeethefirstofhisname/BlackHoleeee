// CoreUObject: UObject/UObjectIterator.h
#pragma once
#include "UObject/UObjectHash.h"
template <class T> class TObjectIterator { public: explicit TObjectIterator(EObjectFlags AdditionalExclusionFlags = RF_ClassDefaultObject, bool bIncludeDerivedClasses = true) { GetObjectsOfClass(T::StaticClass(), All, bIncludeDerivedClasses, AdditionalExclusionFlags); } void operator++() { ++i; } explicit operator bool() const { return i < All.Num(); } T* operator*() const { return (T*)All[i]; } T* operator->() const { return (T*)All[i]; } private: TArray<UObject*> All; int32 i = 0; };
