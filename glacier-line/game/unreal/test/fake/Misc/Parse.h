// Core: Misc/Parse.h
#pragma once
#include "Containers/UnrealString.h"
#include "UObject/NameTypes.h"
struct CORE_API FParse {
	static bool Value(const TCHAR* Stream, const TCHAR* Match, FName& Name); static bool Value(const TCHAR* Stream, const TCHAR* Match, uint32& Value); static bool Value(const TCHAR* Stream, const TCHAR* Match, uint8& Value); static bool Value(const TCHAR* Stream, const TCHAR* Match, float& Value); static bool Value(const TCHAR* Stream, const TCHAR* Match, double& Value); static bool Value(const TCHAR* Stream, const TCHAR* Match, FString& Value, bool bShouldStopOnSeparator = true); static bool Value(const TCHAR* Stream, const TCHAR* Match, int32& Value); static bool Value(const TCHAR* Stream, const TCHAR* Match, int64& Value);
	static bool Bool(const TCHAR* Stream, const TCHAR* Match, bool& OnOff); static bool Param(const TCHAR* Stream, const TCHAR* Param); static bool Command(const TCHAR** Stream, const TCHAR* Match, bool bParseMightTriggerExecution = true); static FString Token(const TCHAR*& Str, bool UseEscape); static bool Token(const TCHAR*& Str, FString& Arg, bool UseEscape); static bool Line(const TCHAR** Stream, FString& Result, bool Exact = 0); static void Next(const TCHAR** Stream); static uint32 HexNumber(const TCHAR* HexString);
};
