// Slate: Widgets/Text/SRichTextBlock.h
#pragma once
#include "CoreMinimal.h"
#include "Framework/Text/TextLayout.h"
#include "Styling/CoreStyle.h"
#include "Widgets/SCompoundWidget.h"
#include "Widgets/Text/STextBlock.h"
class ISlateStyle;
/// the marks <Name>...</> are only taken out, not drawn
class SLATE_API SRichTextBlock : public SCompoundWidget { public: SLATE_BEGIN_ARGS(SRichTextBlock) : _TextStyle(&FCoreStyle::Get().GetWidgetStyle<FTextBlockStyle>("NormalText")), _DecoratorStyleSet(&FCoreStyle::Get()) {} SLATE_ATTRIBUTE(FText, Text) SLATE_ATTRIBUTE(FText, HighlightText) SLATE_ATTRIBUTE(float, WrapTextAt) SLATE_ATTRIBUTE(bool, AutoWrapText) SLATE_ATTRIBUTE(ETextWrappingPolicy, WrappingPolicy) SLATE_ATTRIBUTE(FMargin, Margin) SLATE_ATTRIBUTE(float, LineHeightPercentage) SLATE_ATTRIBUTE(ETextJustify::Type, Justification) SLATE_STYLE_ARGUMENT(FTextBlockStyle, TextStyle) SLATE_ARGUMENT(const ISlateStyle*, DecoratorStyleSet) SLATE_ATTRIBUTE(float, MinDesiredWidth) SLATE_END_ARGS() void Construct(const FArguments& InArgs); const FText& GetText() const { return Text.Get(); } void SetText(const TAttribute<FText>& InTextAttr) { Text = InTextAttr; } private: FText Plain() const; TAttribute<FText> Text; };
