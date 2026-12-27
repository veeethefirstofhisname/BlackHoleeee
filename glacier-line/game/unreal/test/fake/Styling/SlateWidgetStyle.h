// SlateCore: Styling/SlateWidgetStyle.h
#pragma once
#include "CoreMinimal.h"
struct FSlateBrush;
struct SLATECORE_API FSlateWidgetStyle { FSlateWidgetStyle() {} virtual ~FSlateWidgetStyle() {} virtual const FName GetTypeName() const = 0; };
