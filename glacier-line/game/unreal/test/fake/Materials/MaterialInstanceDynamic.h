// Engine: Materials/MaterialInstanceDynamic.h
#pragma once
#include "CoreMinimal.h"
#include "Materials/MaterialInstance.h"
enum class EMIDCreationFlags : uint8 { None, Transient };
class ENGINE_API UMaterialInstanceDynamic : public UMaterialInstance { FAKE_CLASS(UMaterialInstanceDynamic, UMaterialInstance) UMaterialInstanceDynamic(const FObjectInitializer& ObjectInitializer = FObjectInitializer::Get());
	static UMaterialInstanceDynamic* Create(UMaterialInterface* ParentMaterial, UObject* InOuter); static UMaterialInstanceDynamic* Create(UMaterialInterface* ParentMaterial, UObject* InOuter, FName Name); void SetScalarParameterValue(FName ParameterName, float Value); bool InitializeScalarParameterAndGetIndex(const FName& ParameterName, float Value, int32& OutParameterIndex); bool SetScalarParameterByIndex(int32 ParameterIndex, float Value); void SetVectorParameterValue(FName ParameterName, FLinearColor Value); void SetVectorParameterValue(FName ParameterName, FVector Value) { SetVectorParameterValue(ParameterName, FLinearColor(Value)); } void SetVectorParameterValue(FName ParameterName, FVector4 Value) { SetVectorParameterValue(ParameterName, FLinearColor(Value)); } void SetTextureParameterValue(FName ParameterName, UTexture* Value); void ClearParameterValues(); private: bool FakeHas(FName n, int32 Kind); TArray<FName> FakeIndex; };
