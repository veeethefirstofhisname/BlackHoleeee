// Engine: Curves/CurveFloat.h
#pragma once
#include "CoreMinimal.h"
#include "UObject/ObjectPtr.h"
#include "Curves/RichCurve.h"
class UCurveFloat; struct ENGINE_API FRuntimeFloatCurve { FRichCurve EditorCurveData; TObjectPtr<UCurveFloat> ExternalCurve; FRichCurve* GetRichCurve() { return &EditorCurveData; } const FRichCurve* GetRichCurveConst() const { return &EditorCurveData; } };
