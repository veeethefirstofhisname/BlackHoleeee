// SlateCore: Brushes/SlateColorBrush.h
#pragma once
#include "CoreMinimal.h"
#include "Styling/SlateBrush.h"
struct FSlateColorBrush : public FSlateBrush { FSlateColorBrush(const FLinearColor& InColor) : FSlateBrush(ESlateBrushDrawType::Image, NAME_None, FMargin(0.0f), ESlateBrushTileType::NoTile, ESlateBrushImageType::NoImage, FVector2f(ForceInit), InColor) {} FSlateColorBrush(const FColor& InColor) : FSlateColorBrush(InColor.ReinterpretAsLinear()) {} };
