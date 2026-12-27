// Engine: Curves/RichCurve.h
#pragma once
#include "CoreMinimal.h"
struct FKeyHandle { int32 FakeIndex = -1; }; struct ENGINE_API FRichCurve { FKeyHandle AddKey(float InTime, float InValue, bool bUnwindRotation = false, FKeyHandle KeyHandle = FKeyHandle()); float Eval(float InTime, float InDefaultValue = 0.0f) const; void Reset() { Keys.Reset(); } int32 GetNumKeys() const { return Keys.Num(); } private: TArray<TPair<float, float>> Keys; };
