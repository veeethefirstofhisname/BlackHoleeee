// Engine: Materials/Material.h
#pragma once
#include "CoreMinimal.h"
#include "MaterialDomain.h"
#include "Materials/MaterialInterface.h"
#include "SceneTypes.h"
#include "MaterialExpressionIO.h"
class UMaterialExpression;
class ENGINE_API UMaterialEditorOnlyData : public UObject { FAKE_CLASS(UMaterialEditorOnlyData, UObject) UMaterialEditorOnlyData(const FObjectInitializer& ObjectInitializer = FObjectInitializer::Get());
#if WITH_EDITORONLY_DATA
	FColorMaterialInput BaseColor, EmissiveColor, SubsurfaceColor; FScalarMaterialInput Metallic, Specular, Roughness, Anisotropy, Opacity, OpacityMask, ClearCoat, ClearCoatRoughness, AmbientOcclusion, Refraction, PixelDepthOffset; FVectorMaterialInput Normal, Tangent, WorldPositionOffset;
#endif
};
class ENGINE_API UMaterial : public UMaterialInterface { FAKE_CLASS(UMaterial, UMaterialInterface) UMaterial(const FObjectInitializer& ObjectInitializer = FObjectInitializer::Get()); TEnumAsByte<EMaterialDomain> MaterialDomain = MD_Surface; TEnumAsByte<EBlendMode> BlendMode = BLEND_Opaque; uint8 TwoSided : 1 = 0; uint8 bUsedWithNanite : 1 = 0; uint8 bUsedWithInstancedStaticMeshes : 1 = 0; static UMaterial* GetDefaultMaterial(EMaterialDomain Domain); virtual UMaterial* GetMaterial() override { return this; } virtual const UMaterial* GetMaterial() const override { return this; } virtual EBlendMode GetBlendMode() const override { return BlendMode; } virtual bool IsTwoSided() const override { return TwoSided; } virtual bool IsMasked() const override { return BlendMode == BLEND_Masked; }
#if WITH_EDITOR
	virtual UMaterialEditorOnlyData* GetEditorOnlyData() const; virtual bool SetMaterialUsage(bool& bNeedsRecompile, const EMaterialUsage Usage) { (void)Usage; bNeedsRecompile = false; return true; } FExpressionInput* GetExpressionInputForProperty(EMaterialProperty InProperty);
#endif
protected: virtual void FakeVisit(fake::FRefs& r) override; TObjectPtr<UMaterialEditorOnlyData> FakeData; };
