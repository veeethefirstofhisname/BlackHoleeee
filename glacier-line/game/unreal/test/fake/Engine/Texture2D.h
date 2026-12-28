// Engine: Engine/Texture2D.h
#pragma once
#include "CoreMinimal.h"
#include "Engine/Texture.h"
#include "PixelFormat.h"
#include "TextureResource.h"
struct FUpdateTextureRegion2D;
class ENGINE_API UTexture2D : public UTexture { FAKE_CLASS(UTexture2D, UTexture) UTexture2D(const FObjectInitializer& ObjectInitializer = FObjectInitializer::Get()); TEnumAsByte<TextureAddress> AddressX = TA_Wrap, AddressY = TA_Wrap; void UpdateTextureRegions(int32 MipIndex, uint32 NumRegions, const FUpdateTextureRegion2D* Regions, uint32 SrcPitch, uint32 SrcBpp, uint8* SrcData, TFunction<void(uint8* SrcData, const FUpdateTextureRegion2D* Regions)> DataCleanupFunc = [](uint8*, const FUpdateTextureRegion2D*) {}); inline static int32 FakeUpdates = 0; inline static TArray<uint8> FakeLast; static UTexture2D* CreateTransient(int32 InSizeX, int32 InSizeY, EPixelFormat InFormat = PF_B8G8R8A8, const FName InName = NAME_None); FTexturePlatformData* GetPlatformData() { return &FakeData; } const FTexturePlatformData* GetPlatformData() const { return &FakeData; } int32 GetSizeX() const { return FakeData.SizeX; } int32 GetSizeY() const { return FakeData.SizeY; } virtual float GetSurfaceWidth() const override { return (float)FakeData.SizeX; } virtual float GetSurfaceHeight() const override { return (float)FakeData.SizeY; } FTexturePlatformData FakeData; };
