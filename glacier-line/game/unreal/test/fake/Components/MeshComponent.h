// Engine: Components/MeshComponent.h
#pragma once
#include "CoreMinimal.h"
#include "UObject/ObjectMacros.h"
#include "Components/PrimitiveComponent.h"
class UMaterialInterface;
class ENGINE_API UMeshComponent : public UPrimitiveComponent { FAKE_CLASS(UMeshComponent, UPrimitiveComponent)
	UMeshComponent(const FObjectInitializer& ObjectInitializer = FObjectInitializer::Get());
	TArray<TObjectPtr<UMaterialInterface>> OverrideMaterials; float OverlayMaterialMaxDrawDistance = 0.f;
	virtual TArray<UMaterialInterface*> GetMaterials() const; virtual int32 GetNumOverrideMaterials() const { return OverrideMaterials.Num(); } void EmptyOverrideMaterials() { OverrideMaterials.Reset(); } virtual void SetMaterial(int32 ElementIndex, UMaterialInterface* Material) override; virtual UMaterialInterface* GetMaterial(int32 ElementIndex) const override { return OverrideMaterials.IsValidIndex(ElementIndex) ? OverrideMaterials[ElementIndex].Get() : nullptr; } virtual UMaterialInterface* GetOverlayMaterial() const { return OverlayMaterial; } void SetOverlayMaterial(UMaterialInterface* NewOverlayMaterial) { OverlayMaterial = NewOverlayMaterial; } void SetOverlayMaterialMaxDrawDistance(float InMaxDrawDistance) { OverlayMaterialMaxDrawDistance = InMaxDrawDistance; }
	void SetScalarParameterValueOnMaterials(const FName ParameterName, const float ParameterValue); void SetVectorParameterValueOnMaterials(const FName ParameterName, const FVector ParameterValue); void SetColorParameterValueOnMaterials(const FName ParameterName, const FLinearColor ParameterValue); virtual void PrestreamTextures(float Seconds, bool bPrioritizeCharacterTextures, int32 CinematicTextureGroups = 0) { (void)Seconds; (void)bPrioritizeCharacterTextures; (void)CinematicTextureGroups; }
protected: virtual void FakeVisit(fake::FRefs& r) override { Super::FakeVisit(r); fake::Refer(r, OverrideMaterials); fake::Refer(r, OverlayMaterial); } TObjectPtr<UMaterialInterface> OverlayMaterial;
};
