// Slate: Widgets/Layout/SSafeZone.h
#pragma once
#include "CoreMinimal.h"
#include "Widgets/Layout/SBox.h"
class SLATE_API SSafeZone : public SBox { public: SLATE_BEGIN_ARGS(SSafeZone) : _HAlign(HAlign_Fill), _VAlign(VAlign_Fill), _Padding(0.0f), _IsTitleSafe(true) {} SLATE_ARGUMENT(EHorizontalAlignment, HAlign) SLATE_ARGUMENT(EVerticalAlignment, VAlign) SLATE_ATTRIBUTE(FMargin, Padding) SLATE_DEFAULT_SLOT(FArguments, Content) SLATE_ARGUMENT(bool, IsTitleSafe) SLATE_END_ARGS() void Construct(const FArguments& InArgs) { SBox::Construct(SBox::FArguments().HAlign(InArgs._HAlign).VAlign(InArgs._VAlign).Padding(InArgs._Padding)[InArgs._Content.Widget]); } };
