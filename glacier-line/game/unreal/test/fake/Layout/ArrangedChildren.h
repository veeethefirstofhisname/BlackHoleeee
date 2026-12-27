// SlateCore: Layout/ArrangedChildren.h
#pragma once
#include "CoreMinimal.h"
#include "Layout/Visibility.h"
#include "Layout/ArrangedWidget.h"
class FArrangedChildren { public: FArrangedChildren(EVisibility InVisibilityFilter, bool bInAllow3DWidgets = false) : VisibilityFilter(InVisibilityFilter), b3D(bInAllow3DWidgets) {} void AddWidget(EVisibility VisibilityOverride, const FArrangedWidget& InWidgetGeometry) { if (Accepts(VisibilityOverride)) Array.Add(InWidgetGeometry); } SLATECORE_API void AddWidget(const FArrangedWidget& InWidgetGeometry); bool Accepts(EVisibility v) const { return EVisibility::DoesVisibilityPassFilter(v, VisibilityFilter); } EVisibility GetFilter() const { return VisibilityFilter; } int32 Num() const { return Array.Num(); } const FArrangedWidget& operator[](int32 i) const { return Array[i]; } FArrangedWidget& operator[](int32 i) { return Array[i]; } bool Allows3DWidgets() const { return b3D; } private: EVisibility VisibilityFilter; TArray<FArrangedWidget> Array; bool b3D; };
