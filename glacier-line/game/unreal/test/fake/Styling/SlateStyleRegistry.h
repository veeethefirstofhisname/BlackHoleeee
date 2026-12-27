// SlateCore: Styling/SlateStyleRegistry.h
#pragma once
#include "CoreMinimal.h"
#include "Styling/ISlateStyle.h"
class SLATECORE_API FSlateStyleRegistry { public: static void RegisterSlateStyle(const ISlateStyle& InSlateStyle); static void UnRegisterSlateStyle(const ISlateStyle& InSlateStyle); static const ISlateStyle* FindSlateStyle(const FName& InSlateStyleName); };
