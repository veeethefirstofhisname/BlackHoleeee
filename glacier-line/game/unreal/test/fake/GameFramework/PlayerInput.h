// Engine: GameFramework/PlayerInput.h
#pragma once
#include "CoreMinimal.h"
#include "InputCoreTypes.h"
#include "UObject/Object.h"
#include "UObject/UObjectGlobals.h"
#include "Engine/EngineBaseTypes.h"
struct FKeyState { FVector Value = FVector::ZeroVector, RawValue = FVector::ZeroVector; double LastUpDownTransitionTime = 0; uint8 bDown : 1 = 0; uint8 FakePressed = 0, FakeReleased = 0, FakeNextPressed = 0, FakeNextReleased = 0; FVector FakeSum = FVector::ZeroVector; bool bFakeDown = false; };
class ENGINE_API UPlayerInput : public UObject { FAKE_CLASS(UPlayerInput, UObject) UPlayerInput(const FObjectInitializer& ObjectInitializer = FObjectInitializer::Get()); bool IsPressed(FKey InKey) const; bool WasJustPressed(FKey InKey) const; bool WasJustReleased(FKey InKey) const; float GetKeyValue(FKey InKey) const; float GetRawKeyValue(FKey InKey) const; float GetTimeDown(FKey InKey) const; FVector GetVectorKeyValue(FKey InKey) const; void FlushPressedKeys(); FKeyState* GetKeyState(FKey InKey) { return KeyStateMap.Find(InKey); } void FakeKey(FKey k, bool bDown); void FakeAxis(FKey k, float v); void FakeFrame(float dt); private: TMap<FKey, FKeyState> KeyStateMap; float FakeShape(FKey k, float v) const; double Now = 0; };
