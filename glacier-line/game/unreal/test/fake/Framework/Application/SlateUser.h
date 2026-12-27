// Slate: Framework/Application/SlateUser.h
#pragma once
#include "CoreMinimal.h"
#include "Types/SlateEnums.h"
#include "Types/SlateVector2.h"
class SWidget;
class SLATE_API FSlateUser { public: int32 GetUserIndex() const { return 0; } TSharedPtr<SWidget> GetFocusedWidget() const; bool HasFocus(TSharedPtr<const SWidget> Widget) const; bool SetFocus(const TSharedRef<SWidget>& WidgetToFocus, EFocusCause ReasonFocusIsChanging = EFocusCause::SetDirectly); void ClearFocus(EFocusCause ReasonFocusIsChanging = EFocusCause::SetDirectly); };
