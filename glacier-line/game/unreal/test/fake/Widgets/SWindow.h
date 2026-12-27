// SlateCore: Widgets/SWindow.h
#pragma once
#include "CoreMinimal.h"
#include "Widgets/SCompoundWidget.h"
class SLATECORE_API SWindow : public SCompoundWidget { public: SLATE_BEGIN_ARGS(SWindow) : _ClientSize(FVector2D(1920.0, 1080.0)) {} SLATE_ATTRIBUTE(FText, Title) SLATE_ARGUMENT(FVector2D, ClientSize) SLATE_DEFAULT_SLOT(FArguments, Content) SLATE_END_ARGS() void Construct(const FArguments& InArgs) { FakeSize = InArgs._ClientSize; ChildSlot[InArgs._Content.Widget]; } UE::Slate::FDeprecateVector2DResult GetClientSizeInScreen() const { return UE::Slate::FDeprecateVector2DResult(FakeSize); } UE::Slate::FDeprecateVector2DResult GetPositionInScreen() const { return FVector2f(0.f, 0.f); } float GetDPIScaleFactor() const { return 1.f; } bool IsActive() const; void SetContent(TSharedRef<SWidget> InContent) { ChildSlot[InContent]; } void BringToFront(bool bForce = false) { (void)bForce; } FVector2D FakeSize = FVector2D(1920.0, 1080.0); };
