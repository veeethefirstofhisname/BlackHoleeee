// CoreUObject: UObject/ObjectSaveContext.h
#pragma once
#include "CoreMinimal.h"
class ITargetPlatform; class FObjectPreSaveContext { public: bool IsCooking() const { return false; } bool IsProceduralSave() const { return false; } const TCHAR* GetTargetFilename() const { return TEXT(""); } }; class FObjectPostSaveContext { public: bool SaveSucceeded() const { return true; } };
