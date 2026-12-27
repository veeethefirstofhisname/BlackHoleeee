// SlateCore: Styling/StyleDefaults.h
#pragma once
#include "CoreMinimal.h"
#include "Fonts/SlateFontInfo.h"
#include "Styling/SlateBrush.h"
class SLATECORE_API FStyleDefaults { public: static const FSlateBrush* GetNoBrush(); static FSlateFontInfo GetFontInfo(float Size = 10); };
