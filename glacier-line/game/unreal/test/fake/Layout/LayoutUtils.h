// SlateCore: Layout/LayoutUtils.h
#pragma once
#include "CoreMinimal.h"
#include "Layout/Margin.h"
struct AlignmentArrangeResult { AlignmentArrangeResult(float InOffset, float InSize) : Offset(InOffset), Size(InSize) {} float Offset, Size; };
/// where a child stands in the room it has got: alignment 0 fill, 1 start, 2 middle, 3 end
inline AlignmentArrangeResult FakeAlign(int32 Align, float Room, float Wanted, float Before, float After) { const float free = FMath::Max(Room - Before - After, 0.f), s = Align == 0 ? free : FMath::Min(free, Wanted); return Align == 2 ? AlignmentArrangeResult((Room - s) / 2 + Before / 2 - After / 2, s) : Align == 3 ? AlignmentArrangeResult(Room - s - After, s) : AlignmentArrangeResult(Before, s); }
