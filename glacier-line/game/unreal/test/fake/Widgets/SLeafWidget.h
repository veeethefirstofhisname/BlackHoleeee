// SlateCore: Widgets/SLeafWidget.h
#pragma once
#include "CoreMinimal.h"
#include "Widgets/DeclarativeSyntaxSupport.h"
#include "Widgets/SWidget.h"
class SLATECORE_API SLeafWidget : public SWidget { public: virtual FChildren* GetChildren() override final { return &FakeNone; } virtual void OnArrangeChildren(const FGeometry&, FArrangedChildren&) const override final {} protected: SLeafWidget() : FakeNone(this) {} private: FNoChildren FakeNone; };
