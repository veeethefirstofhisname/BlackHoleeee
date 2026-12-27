// Engine: Materials/MaterialParameterCollection.h
#pragma once
#include "CoreMinimal.h"
#include "UObject/Object.h"
#include "UObject/UObjectGlobals.h"
#include "Misc/Guid.h"
struct FCollectionParameterBase { FName ParameterName; FGuid Id; }; struct FCollectionScalarParameter : public FCollectionParameterBase { float DefaultValue = 0.f; }; struct FCollectionVectorParameter : public FCollectionParameterBase { FLinearColor DefaultValue = FLinearColor(0.f, 0.f, 0.f, 0.f); };
class ENGINE_API UMaterialParameterCollection : public UObject { FAKE_CLASS(UMaterialParameterCollection, UObject) UMaterialParameterCollection(const FObjectInitializer& ObjectInitializer = FObjectInitializer::Get()); TArray<FCollectionScalarParameter> ScalarParameters; TArray<FCollectionVectorParameter> VectorParameters; const FCollectionScalarParameter* GetScalarParameterByName(FName ParameterName) const; const FCollectionVectorParameter* GetVectorParameterByName(FName ParameterName) const; };
