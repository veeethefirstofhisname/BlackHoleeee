// Engine: Components/InputComponent.h
#pragma once
#include "CoreMinimal.h"
#include "UObject/ObjectMacros.h"
#include "InputCoreTypes.h"
#include "Components/ActorComponent.h"
#include "Framework/Commands/InputChord.h"
DECLARE_DELEGATE(FInputActionHandlerSignature); DECLARE_DELEGATE_OneParam(FInputAxisHandlerSignature, float);
struct FInputKeyBinding { FInputChord Chord; TEnumAsByte<EInputEvent> KeyEvent = IE_Pressed; uint8 bConsumeInput : 1 = 1; uint8 bExecuteWhenPaused : 1 = 0; FInputActionHandlerSignature KeyDelegate; };
class ENGINE_API UInputComponent : public UActorComponent { FAKE_CLASS(UInputComponent, UActorComponent) UInputComponent(const FObjectInitializer& ObjectInitializer = FObjectInitializer::Get()); TArray<FInputKeyBinding> KeyBindings; int32 Priority = 0; uint8 bBlockInput : 1 = 0;
	template <class UserClass> FInputKeyBinding& BindKey(const FInputChord InputChord, const EInputEvent KeyEvent, UserClass* Object, typename FInputActionHandlerSignature::template TMethodPtr<UserClass> Func) { FInputKeyBinding b; b.Chord = InputChord; b.KeyEvent = KeyEvent; b.KeyDelegate.BindUObject(Object, Func); KeyBindings.Add(MoveTemp(b)); return KeyBindings.Last(); } template <class UserClass> FInputKeyBinding& BindKey(const FKey Key, const EInputEvent KeyEvent, UserClass* Object, typename FInputActionHandlerSignature::template TMethodPtr<UserClass> Func) { return BindKey(FInputChord(Key), KeyEvent, Object, Func); } };
