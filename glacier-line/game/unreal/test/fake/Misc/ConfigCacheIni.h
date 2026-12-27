// Core: Misc/ConfigCacheIni.h
#pragma once
#include "Containers/UnrealString.h"
#include "Containers/Map.h"
#include "CoreGlobals.h"
class CORE_API FConfigCacheIni {
public:
	bool GetString(const TCHAR* Section, const TCHAR* Key, FString& Value, const FString& Filename); bool GetInt(const TCHAR* Section, const TCHAR* Key, int32& Value, const FString& Filename); bool GetFloat(const TCHAR* Section, const TCHAR* Key, float& Value, const FString& Filename); bool GetDouble(const TCHAR* Section, const TCHAR* Key, double& Value, const FString& Filename); bool GetBool(const TCHAR* Section, const TCHAR* Key, bool& Value, const FString& Filename); int32 GetArray(const TCHAR* Section, const TCHAR* Key, TArray<FString>& out_Arr, const FString& Filename); FString GetStr(const TCHAR* Section, const TCHAR* Key, const FString& Filename);
	void SetString(const TCHAR* Section, const TCHAR* Key, const TCHAR* Value, const FString& Filename); void SetInt(const TCHAR* Section, const TCHAR* Key, int32 Value, const FString& Filename); void SetFloat(const TCHAR* Section, const TCHAR* Key, float Value, const FString& Filename); void SetBool(const TCHAR* Section, const TCHAR* Key, bool Value, const FString& Filename); void Flush(bool bRemoveFromCache, const FString& Filename = TEXT("")); bool DoesSectionExist(const TCHAR* Section, const FString& Filename);
};
