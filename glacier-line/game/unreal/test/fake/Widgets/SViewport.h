// Slate: Widgets/SViewport.h
#pragma once
#include "CoreMinimal.h"
#include "Widgets/SCompoundWidget.h"
/// the picture of the game. The widgets of the game lie on it
class SLATE_API SViewport : public SCompoundWidget { public: SLATE_BEGIN_ARGS(SViewport) {} SLATE_DEFAULT_SLOT(FArguments, Content) SLATE_END_ARGS() void Construct(const FArguments& InArgs) { ChildSlot[InArgs._Content.Widget]; } virtual bool SupportsKeyboardFocus() const override { return true; } void SetContent(TSharedPtr<SWidget> InContent) { ChildSlot[InContent.IsValid() ? InContent.ToSharedRef() : SNullWidget::NullWidget]; } TWeakPtr<SWidget> FakeGame; };
