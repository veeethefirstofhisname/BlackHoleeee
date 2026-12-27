// SlateCore: Animation/CurveHandle.h
#pragma once
#include "CoreMinimal.h"
struct FCurveSequence; namespace ECurveEaseFunction { enum Type : int { Linear, QuadIn, QuadOut, QuadInOut, CubicIn, CubicOut, CubicInOut }; }
struct SLATECORE_API FCurveHandle { FCurveHandle(const FCurveSequence* InOwnerSequence = nullptr, int32 InCurveIndex = INDEX_NONE) : Owner(InOwnerSequence), Index(InCurveIndex) {} float GetLerp() const; private: const FCurveSequence* Owner; int32 Index; };
