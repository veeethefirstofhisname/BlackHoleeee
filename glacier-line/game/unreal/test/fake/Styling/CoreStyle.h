// SlateCore: Styling/CoreStyle.h
#pragma once
#include "CoreMinimal.h"
#include "Styling/ISlateStyle.h"
#include "Styling/SlateTypes.h"
class SLATECORE_API FCoreStyle { public: static const ISlateStyle& Get(); static TSharedRef<const FCompositeFont> GetDefaultFont(); static FSlateFontInfo GetDefaultFontStyle(const FName InTypefaceFontName, const float InSize, const FFontOutlineSettings& InOutlineSettings = FFontOutlineSettings()); static void ResetToDefault() {} };
