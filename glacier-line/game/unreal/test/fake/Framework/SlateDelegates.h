// Slate: Framework/SlateDelegates.h
#pragma once
#include "CoreMinimal.h"
#include "Input/Events.h"
#include "Input/Reply.h"
#include "Styling/SlateTypes.h"
#include "Types/SlateEnums.h"
DECLARE_DELEGATE_RetVal(FReply, FOnClicked); DECLARE_DELEGATE_OneParam(FOnTextChanged, const FText&); DECLARE_DELEGATE_TwoParams(FOnTextCommitted, const FText&, ETextCommit::Type); DECLARE_DELEGATE_RetVal_TwoParams(bool, FOnVerifyTextChanged, const FText&, FText&); DECLARE_DELEGATE_OneParam(FOnFloatValueChanged, float); DECLARE_DELEGATE_OneParam(FOnCheckStateChanged, ECheckBoxState); DECLARE_DELEGATE_RetVal_TwoParams(FReply, FOnKeyDown, const FGeometry&, const FKeyEvent&); DECLARE_DELEGATE_RetVal_TwoParams(FReply, FOnKeyChar, const FGeometry&, const FCharacterEvent&); DECLARE_DELEGATE_OneParam(FOnUserScrolled, float);
