// Engine: GameFramework/InputSettings.h
#pragma once
#include "CoreMinimal.h"
#include "UObject/Object.h"
#include "UObject/UObjectGlobals.h"
class ENGINE_API UInputSettings : public UObject { FAKE_CLASS(UInputSettings, UObject) UInputSettings(const FObjectInitializer& ObjectInitializer = FObjectInitializer::Get()); uint8 bEnableMouseSmoothing : 1 = 1; uint8 bEnableFOVScaling : 1 = 1; uint8 bCaptureMouseOnLaunch : 1 = 1; uint8 bUseMouseForTouch : 1 = 0; float FOVScale = .01111f; static UInputSettings* GetInputSettings(); protected: virtual void FakeConfig(bool bRead) override; };
