// Core: Misc/OutputDevice.h
#pragma once
#include "Containers/UnrealString.h"
#include "Logging/LogMacros.h"
class CORE_API FOutputDevice { public: virtual ~FOutputDevice() {} virtual void Serialize(const TCHAR* V, ELogVerbosity::Type Verbosity, const FName& Category) = 0; void Log(const TCHAR* S) { Serialize(S, ELogVerbosity::Log, FName()); } void Log(const FString& S) { Log(*S); } template <typename... Types> void Logf(UE::Core::TCheckedFormatString<TCHAR, Types...> Fmt, Types... Args) { Log(FString::Printf(Fmt, Args...)); } };
