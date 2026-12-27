// Slate: Widgets/SInvalidationPanel.h
#pragma once
#include "CoreMinimal.h"
#include "Widgets/SCompoundWidget.h"
class SLATE_API SInvalidationPanel : public SCompoundWidget { public: SLATE_BEGIN_ARGS(SInvalidationPanel) { _Visibility = EVisibility::SelfHitTestInvisible; } SLATE_DEFAULT_SLOT(FArguments, Content) SLATE_END_ARGS() void Construct(const FArguments& InArgs) { ChildSlot[InArgs._Content.Widget]; } void SetCanCache(bool InCanCache) { (void)InCanCache; } };
