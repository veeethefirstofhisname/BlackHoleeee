// Core: Misc/CommandLine.h
#pragma once
#include "Containers/UnrealString.h"
struct CORE_API FCommandLine { static const TCHAR* Get(); static const TCHAR* GetOriginal() { return Get(); } static bool Set(const TCHAR* NewCommandLine); static void Append(const TCHAR* AppendString); static bool IsInitialized() { return true; } static void Parse(const TCHAR* CmdLine, TArray<FString>& Tokens, TArray<FString>& Switches); };
