// Slate: Widgets/Layout/Anchors.h
#pragma once
#include "CoreMinimal.h"
struct SLATE_API FAnchors { FAnchors() : Minimum(0.0, 0.0), Maximum(0.0, 0.0) {} FAnchors(float UnifromAnchors) : Minimum(UnifromAnchors, UnifromAnchors), Maximum(UnifromAnchors, UnifromAnchors) {} FAnchors(float Horizontal, float Vertical) : Minimum(Horizontal, Vertical), Maximum(Horizontal, Vertical) {} FAnchors(float MinX, float MinY, float MaxX, float MaxY) : Minimum(MinX, MinY), Maximum(MaxX, MaxY) {} bool IsStretchedVertical() const { return Minimum.Y != Maximum.Y; } bool IsStretchedHorizontal() const { return Minimum.X != Maximum.X; } FVector2D Minimum, Maximum; };
