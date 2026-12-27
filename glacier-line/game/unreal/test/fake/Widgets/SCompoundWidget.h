// SlateCore: Widgets/SCompoundWidget.h
#pragma once
#include "CoreMinimal.h"
#include "Styling/SlateColor.h"
#include "Widgets/DeclarativeSyntaxSupport.h"
#include "Widgets/SWidget.h"
class SLATECORE_API SCompoundWidget : public SWidget { public: virtual int32 OnPaint(const FPaintArgs& Args, const FGeometry& AllottedGeometry, const FSlateRect& MyCullingRect, FSlateWindowElementList& OutDrawElements, int32 LayerId, const FWidgetStyle& InWidgetStyle, bool bParentEnabled) const override; virtual FChildren* GetChildren() override { return &ChildSlot; } virtual void OnArrangeChildren(const FGeometry& AllottedGeometry, FArrangedChildren& ArrangedChildren) const override; UE::Slate::FDeprecateVector2DResult GetContentScale() const { return UE::Slate::FDeprecateVector2DResult(FakeContentScale.Get()); } void SetColorAndOpacity(TAttribute<FLinearColor> InColorAndOpacity) { FakeColor = MoveTemp(InColorAndOpacity); } FLinearColor GetColorAndOpacity() const { return FakeColor.Get(); } void SetForegroundColor(TAttribute<FSlateColor> InForegroundColor) { FakeFront = MoveTemp(InForegroundColor); }
protected: SCompoundWidget(); virtual FVector2D ComputeDesiredSize(float LayoutScaleMultiplier) const override; void SetContentScale(TAttribute<FVector2D> s) { FakeContentScale = MoveTemp(s); } virtual FSlateColor GetForegroundColor() const { return FakeFront.Get(); } FCompoundWidgetOneChildSlot ChildSlot; TAttribute<FVector2D> FakeContentScale = FVector2D(1.0, 1.0); TAttribute<FLinearColor> FakeColor = FLinearColor::White; TAttribute<FSlateColor> FakeFront = FSlateColor::UseForeground(); };
