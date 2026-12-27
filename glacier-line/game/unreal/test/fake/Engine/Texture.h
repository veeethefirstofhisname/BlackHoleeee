// Engine: Engine/Texture.h
#pragma once
#include "CoreMinimal.h"
#include "Engine/StreamableRenderAsset.h"
#include "Engine/TextureDefines.h"
#include "Containers/EnumAsByte.h"
struct FTexturePlatformData;
class ENGINE_API UTexture : public UStreamableRenderAsset { FAKE_CLASS(UTexture, UStreamableRenderAsset) UTexture(const FObjectInitializer& ObjectInitializer = FObjectInitializer::Get()); uint8 SRGB : 1 = 1; uint8 bNoTiling : 1 = 0; TEnumAsByte<TextureCompressionSettings> CompressionSettings = TC_Default; TEnumAsByte<TextureFilter> Filter = TF_Default; TEnumAsByte<TextureGroup> LODGroup = TEXTUREGROUP_World; uint8 VirtualTextureStreaming : 1 = 0; int32 LODBias = 0;
#if WITH_EDITORONLY_DATA
	TEnumAsByte<TextureMipGenSettings> MipGenSettings = TMGS_FromTextureGroup; uint8 bFlipGreenChannel : 1 = 0; int32 MaxTextureSize = 0;
#endif
	virtual void UpdateResource() {} virtual float GetSurfaceWidth() const { return 0.f; } virtual float GetSurfaceHeight() const { return 0.f; } };
