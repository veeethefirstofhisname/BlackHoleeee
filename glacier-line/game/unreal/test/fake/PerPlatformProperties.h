// Engine: PerPlatformProperties.h
#pragma once
#include "CoreMinimal.h"
#include "UObject/ObjectMacros.h"
struct ENGINE_API FPerPlatformFloat { float Default = 0.f; FPerPlatformFloat() {} FPerPlatformFloat(float InDefaultValue) : Default(InDefaultValue) {} float GetValue() const { return Default; } }; struct ENGINE_API FPerPlatformInt { int32 Default = 0; FPerPlatformInt() {} FPerPlatformInt(int32 InDefaultValue) : Default(InDefaultValue) {} int32 GetValue() const { return Default; } }; struct ENGINE_API FPerPlatformBool { bool Default = false; FPerPlatformBool() {} FPerPlatformBool(bool InDefaultValue) : Default(InDefaultValue) {} };
