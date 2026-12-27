// Slate: Widgets/Layout/SSpacer.h
#pragma once
#include "CoreMinimal.h"
#include "Widgets/SLeafWidget.h"
class SLATE_API SSpacer : public SLeafWidget { public: SLATE_BEGIN_ARGS(SSpacer) : _Size(FVector2D::ZeroVector) { _Visibility = EVisibility::SelfHitTestInvisible; } SLATE_ATTRIBUTE(FVector2D, Size) SLATE_END_ARGS() SSpacer() { SetCanTick(false); } void Construct(const FArguments& InArgs) { Size = InArgs._Size; } UE::Slate::FDeprecateVector2DResult GetSize() const { return UE::Slate::FDeprecateVector2DResult(Size.Get()); } void SetSize(TAttribute<FVector2D> InSpacerSize) { Size = MoveTemp(InSpacerSize); } virtual int32 OnPaint(const FPaintArgs&, const FGeometry&, const FSlateRect&, FSlateWindowElementList&, int32 LayerId, const FWidgetStyle&, bool) const override { return LayerId; } protected: virtual FVector2D ComputeDesiredSize(float) const override { return Size.Get(); } private: TAttribute<FVector2D> Size; };
