// SlateCore: Application/SlateApplicationBase.h
#pragma once
#include "CoreMinimal.h"
#include "Input/Events.h"
class FSlateRenderer; class SWidget; class SWindow; class SViewport;
class SLATECORE_API FSlateApplicationBase { public: static bool IsInitialized(); static FSlateApplicationBase& Get(); virtual ~FSlateApplicationBase() {} FSlateRenderer* GetRenderer() const; double GetCurrentTime() const; float GetDeltaTime() const; virtual bool IsActive() const = 0; virtual UE::Slate::FDeprecateVector2DResult GetCursorPos() const = 0; };
