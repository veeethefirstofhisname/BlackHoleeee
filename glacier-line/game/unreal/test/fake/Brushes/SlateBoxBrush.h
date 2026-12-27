// SlateCore: Brushes/SlateBoxBrush.h
#pragma once
#include "CoreMinimal.h"
#include "Styling/SlateBrush.h"
struct FSlateBoxBrush : public FSlateBrush { FSlateBoxBrush(const FName& InImageName, const FMargin& InMargin, const FSlateColor& InColorAndOpacity = FSlateColor(FLinearColor(1, 1, 1, 1)), ESlateBrushImageType::Type InImageType = ESlateBrushImageType::FullColor) : FSlateBrush(ESlateBrushDrawType::Box, InImageName, InMargin, ESlateBrushTileType::NoTile, InImageType, FVector2f(ForceInit)) { TintColor = InColorAndOpacity; } FSlateBoxBrush(const FString& InImageName, const FMargin& InMargin, const FSlateColor& InColorAndOpacity = FSlateColor(FLinearColor(1, 1, 1, 1)), ESlateBrushImageType::Type InImageType = ESlateBrushImageType::FullColor) : FSlateBoxBrush(FName(*InImageName), InMargin, InColorAndOpacity, InImageType) {} };
