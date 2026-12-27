// Engine: Kismet/KismetMaterialLibrary.h
#pragma once
#include "CoreMinimal.h"
#include "Kismet/BlueprintFunctionLibrary.h"
class UMaterialInstanceDynamic; class UMaterialInterface; class UMaterialParameterCollection;
class ENGINE_API UKismetMaterialLibrary : public UBlueprintFunctionLibrary { FAKE_CLASS(UKismetMaterialLibrary, UBlueprintFunctionLibrary) UKismetMaterialLibrary(const FObjectInitializer& ObjectInitializer = FObjectInitializer::Get()); static void SetScalarParameterValue(UObject* WorldContextObject, UMaterialParameterCollection* Collection, FName ParameterName, float ParameterValue); static void SetVectorParameterValue(UObject* WorldContextObject, UMaterialParameterCollection* Collection, FName ParameterName, const FLinearColor& ParameterValue); };
