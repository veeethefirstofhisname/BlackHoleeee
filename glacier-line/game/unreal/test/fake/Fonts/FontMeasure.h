// SlateCore: Fonts/FontMeasure.h
#pragma once
#include "CoreMinimal.h"
#include "Fonts/SlateFontInfo.h"
#include "Types/SlateVector2.h"
/// widths of letters come from a table of an ordinary sans serif font, so sizes are near the truth, not exact
class SLATECORE_API FSlateFontMeasure { public: UE::Slate::FDeprecateVector2DResult Measure(FStringView Text, const FSlateFontInfo& InFontInfo, float FontScale = 1.0f) const; UE::Slate::FDeprecateVector2DResult Measure(const FText& Text, const FSlateFontInfo& InFontInfo, float FontScale = 1.0f) const { return Measure(FStringView(Text.ToString()), InFontInfo, FontScale); } uint16 GetMaxCharacterHeight(const FSlateFontInfo& InFontInfo, float FontScale = 1.0f) const; int16 GetBaseline(const FSlateFontInfo& InFontInfo, float FontScale = 1.0f) const; };
