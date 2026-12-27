// Slate: Widgets/Layout/SSeparator.h
#pragma once
#include "CoreMinimal.h"
#include "Widgets/Layout/SBorder.h"
class SLATE_API SSeparator : public SBorder { public: SLATE_BEGIN_ARGS(SSeparator) : _SeparatorImage(FCoreStyle::Get().GetBrush("Separator")), _Orientation(Orient_Horizontal), _Thickness(3.0f), _ColorAndOpacity(FLinearColor::White) {} SLATE_ARGUMENT(const FSlateBrush*, SeparatorImage) SLATE_ARGUMENT(EOrientation, Orientation) SLATE_ARGUMENT(float, Thickness) SLATE_ATTRIBUTE(FSlateColor, ColorAndOpacity) SLATE_END_ARGS() void Construct(const FArguments& InArgs); protected: virtual FVector2D ComputeDesiredSize(float) const override { return Way == Orient_Horizontal ? FVector2D(Thick, Thick) : FVector2D(Thick, Thick); } private: EOrientation Way = Orient_Horizontal; float Thick = 3.f; };
