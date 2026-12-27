// Slate: Widgets/Images/SThrobber.h
#pragma once
#include "CoreMinimal.h"
#include "Styling/CoreStyle.h"
#include "Widgets/SCompoundWidget.h"
class SLATE_API SCircularThrobber : public SCompoundWidget { public: SLATE_BEGIN_ARGS(SCircularThrobber) : _PieceImage(FCoreStyle::Get().GetBrush("Throbber.CircleChunk")), _NumPieces(6), _Period(.75f), _Radius(16.f), _ColorAndOpacity(FLinearColor::White) {} SLATE_ARGUMENT(const FSlateBrush*, PieceImage) SLATE_ARGUMENT(int32, NumPieces) SLATE_ARGUMENT(float, Period) SLATE_ARGUMENT(float, Radius) SLATE_ATTRIBUTE(FSlateColor, ColorAndOpacity) SLATE_END_ARGS() void Construct(const FArguments& InArgs) { Radius = InArgs._Radius; } protected: virtual FVector2D ComputeDesiredSize(float) const override { return FVector2D(Radius * 2, Radius * 2); } private: float Radius = 16.f; };
