// SlateCore: Rendering/SlateRenderer.h
#pragma once
#include "CoreMinimal.h"
class FSlateFontMeasure;
class SLATECORE_API FSlateRenderer { public: virtual ~FSlateRenderer() {} TSharedRef<FSlateFontMeasure> GetFontMeasureService() const; };
