// SlateCore: Styling/WidgetStyle.h
#pragma once
#include "CoreMinimal.h"
#include "Misc/Attribute.h"
struct FSlateColor;
class SLATECORE_API FWidgetStyle { public: FWidgetStyle() : Tint(FLinearColor::White), Front(FLinearColor::White), Subdued(FLinearColor::White) {} FWidgetStyle& BlendColorAndOpacityTint(const FLinearColor& c) { Tint *= c; return *this; } FWidgetStyle& BlendOpacity(float o) { Tint.A *= o; return *this; } FWidgetStyle& SetForegroundColor(const TAttribute<struct FSlateColor>& InForeground); FWidgetStyle& SetForegroundColor(const FSlateColor& InForeground); const FLinearColor& GetColorAndOpacityTint() const { return Tint; } const FLinearColor& GetForegroundColor() const { return Front; } const FLinearColor& GetSubduedForegroundColor() const { return Subdued; } private: FLinearColor Tint, Front, Subdued; };
