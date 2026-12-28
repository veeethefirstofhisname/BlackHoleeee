// SlateCore: Layout/Visibility.h
#pragma once
#include "CoreMinimal.h"
struct SLATECORE_API EVisibility { static const EVisibility Visible, Collapsed, Hidden, HitTestInvisible, SelfHitTestInvisible, All; EVisibility() : Value(7) {} bool operator==(const EVisibility& o) const { return Value == o.Value; } bool AreChildrenHitTestVisible() const { return (Value & 2) != 0; } bool IsHitTestVisible() const { return (Value & 4) != 0; } bool IsVisible() const { return (Value & 1) != 0; } FString ToString() const; static bool DoesVisibilityPassFilter(const EVisibility InVisibility, const EVisibility InVisibilityFilter) { return (InVisibility.Value & InVisibilityFilter.Value) != 0; } private: explicit EVisibility(uint8 v) : Value(v) {} uint8 Value; };
