// CoreUObject: UObject/MetaData.h
#pragma once
#include "CoreMinimal.h"
class UObject;
#if WITH_METADATA
class COREUOBJECT_API FMetaData {
public:
	bool HasValue(const UObject* Object, const TCHAR* Key); bool HasValue(const UObject* Object, FName Key) { return HasValue(Object, *Key.ToString()); } const FString& GetValue(const UObject* Object, const TCHAR* Key); const FString& GetValue(const UObject* Object, FName Key) { return GetValue(Object, *Key.ToString()); } void SetValue(const UObject* Object, const TCHAR* Key, const TCHAR* Value); void SetValue(const UObject* Object, FName Key, const TCHAR* Value) { SetValue(Object, *Key.ToString(), Value); } void RemoveValue(const UObject* Object, const TCHAR* Key); static TMap<FName, FString>* GetMapForObject(const UObject* Object); TMap<FName, FString> RootMetaDataMap;
	TMap<uint64, TMap<FName, FString>> FakeAll;
};
#endif
