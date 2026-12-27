// Engine: MaterialExpressionIO.h
#pragma once
#include "CoreMinimal.h"
#include "Containers/EnumAsByte.h"
#include "UObject/ObjectPtr.h"
class UMaterialExpression;
struct ENGINE_API FExpressionInput {
#if WITH_EDITORONLY_DATA
	TObjectPtr<UMaterialExpression> Expression;
#endif
	int32 OutputIndex = INDEX_NONE; FName InputName;
#if WITH_EDITOR
	bool IsConnected() const; void Connect(int32 InOutputIndex, UMaterialExpression* InExpression);
#endif
}; template <class InputType> struct FMaterialInput : FExpressionInput { uint32 UseConstant : 1 = 0; InputType Constant{}; }; struct FColorMaterialInput : FMaterialInput<FLinearColor> {}; struct FScalarMaterialInput : FMaterialInput<float> {}; struct FVectorMaterialInput : FMaterialInput<FVector3f> {}; struct FExpressionOutput { FName OutputName; int32 Mask = 0, MaskR = 0, MaskG = 0, MaskB = 0, MaskA = 0; };
