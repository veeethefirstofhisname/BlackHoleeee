// SlateCore: Brushes/SlateNoResource.h
#pragma once
#include "CoreMinimal.h"
#include "Styling/SlateBrush.h"
struct FSlateNoResource : public FSlateBrush { FSlateNoResource(const UE::Slate::FDeprecateVector2DParameter& InImageSize = FVector2f(ForceInit)) : FSlateBrush(ESlateBrushDrawType::NoDrawType, NAME_None, FMargin(0.0f), ESlateBrushTileType::NoTile, ESlateBrushImageType::NoImage, InImageSize) {} };
