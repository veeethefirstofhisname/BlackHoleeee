// Slate: Widgets/Layout/SScrollBar.h
#pragma once
#include "CoreMinimal.h"
#include "Widgets/Layout/SBorder.h"
class SLATE_API SScrollBar : public SBorder { public: SLATE_BEGIN_ARGS(SScrollBar) : _Style(&FCoreStyle::Get().GetWidgetStyle<FScrollBarStyle>("ScrollBar")), _AlwaysShowScrollbar(false), _Orientation(Orient_Vertical), _Thickness(FVector2D(0.0, 0.0)) {} SLATE_STYLE_ARGUMENT(FScrollBarStyle, Style) SLATE_ARGUMENT(bool, AlwaysShowScrollbar) SLATE_ARGUMENT(EOrientation, Orientation) SLATE_ATTRIBUTE(FVector2D, Thickness) SLATE_END_ARGS() void Construct(const FArguments& InArgs) { (void)InArgs; } protected: virtual FVector2D ComputeDesiredSize(float) const override { return FVector2D(0.0, 0.0); } };
