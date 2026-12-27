// Engine: Materials/MaterialParameterCollectionInstance.h
#pragma once
#include "CoreMinimal.h"
#include "UObject/Object.h"
#include "UObject/UObjectGlobals.h"
class UMaterialParameterCollection; class UWorld;
class ENGINE_API UMaterialParameterCollectionInstance : public UObject { FAKE_CLASS(UMaterialParameterCollectionInstance, UObject) UMaterialParameterCollectionInstance(const FObjectInitializer& ObjectInitializer = FObjectInitializer::Get()); void SetCollection(UMaterialParameterCollection* InCollection, UWorld* InWorld); bool SetScalarParameterValue(FName ParameterName, float ParameterValue); bool SetVectorParameterValue(FName ParameterName, const FLinearColor& ParameterValue); bool GetScalarParameterValue(FName ParameterName, float& OutParameterValue) const; bool GetVectorParameterValue(FName ParameterName, FLinearColor& OutParameterValue) const; const UMaterialParameterCollection* GetCollection() const { return Collection; } TMap<FName, float> FakeScalars; TMap<FName, FLinearColor> FakeVectors; protected: virtual void FakeVisit(fake::FRefs& r) override; TObjectPtr<UMaterialParameterCollection> Collection; UWorld* World = nullptr; };
