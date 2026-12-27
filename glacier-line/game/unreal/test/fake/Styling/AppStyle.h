// SlateCore: Styling/AppStyle.h
#pragma once
#include "CoreMinimal.h"
#include "Styling/CoreStyle.h"
#include "Styling/ISlateStyle.h"
#include "Styling/SlateTypes.h"
class SLATECORE_API FAppStyle { public: static const ISlateStyle& Get() { return FCoreStyle::Get(); } static const FName GetAppStyleSetName(); static const FSlateBrush* GetBrush(FName PropertyName, const ANSICHAR* Specifier = nullptr) { return Get().GetBrush(PropertyName, Specifier); } static FSlateFontInfo GetFontStyle(FName PropertyName, const ANSICHAR* Specifier = nullptr) { return Get().GetFontStyle(PropertyName, Specifier); } template <typename WidgetStyleType> static const WidgetStyleType& GetWidgetStyle(FName PropertyName, const ANSICHAR* Specifier = nullptr) { return Get().GetWidgetStyle<WidgetStyleType>(PropertyName, Specifier); } };
