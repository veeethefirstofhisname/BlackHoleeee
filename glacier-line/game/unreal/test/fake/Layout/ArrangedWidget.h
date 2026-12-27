// SlateCore: Layout/ArrangedWidget.h
#pragma once
#include "CoreMinimal.h"
#include "Layout/Geometry.h"
class SWidget;
class SLATECORE_API FArrangedWidget { public: FArrangedWidget(TSharedRef<SWidget> InWidget, const FGeometry& InGeometry) : Geometry(InGeometry), Widget(InWidget) {} FGeometry Geometry; TSharedRef<SWidget> Widget; };
