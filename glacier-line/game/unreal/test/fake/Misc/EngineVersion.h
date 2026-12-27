// Core: Misc/EngineVersion.h
#pragma once
#include "Containers/UnrealString.h"
class FEngineVersion { public: CORE_API static const FEngineVersion& Current(); CORE_API FString ToString() const; uint16 GetMajor() const { return 5; } uint16 GetMinor() const { return 9; } uint16 GetPatch() const { return 0; } };
