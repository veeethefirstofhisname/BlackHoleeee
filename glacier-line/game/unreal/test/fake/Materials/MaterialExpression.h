// Engine: Materials/MaterialExpression.h
#pragma once
#include "CoreMinimal.h"
#include "MaterialExpressionIO.h"
#include "UObject/Object.h"
#include "UObject/UObjectGlobals.h"
class UMaterial;
class ENGINE_API UMaterialExpression : public UObject { FAKE_CLASS(UMaterialExpression, UObject) UMaterialExpression(const FObjectInitializer& ObjectInitializer = FObjectInitializer::Get());
#if WITH_EDITORONLY_DATA
	int32 MaterialExpressionEditorX = 0, MaterialExpressionEditorY = 0; TArray<FExpressionOutput> Outputs; FString Desc;
#endif
	TObjectPtr<UMaterial> Material;
#if WITH_EDITOR
	virtual TArray<FExpressionOutput>& GetOutputs() { return Outputs; } virtual FString GetDescription() const { return GetName(); }
#endif
protected: virtual void FakeVisit(fake::FRefs& r) override { Super::FakeVisit(r); fake::Refer(r, Material); } };
