// Engine: TextureResource.h
#pragma once
#include "CoreMinimal.h"
#include "PixelFormat.h"
#include "Serialization/BulkData.h"
struct FTexture2DMipMap { int32 SizeX = 0, SizeY = 0, SizeZ = 0; FByteBulkData BulkData; }; struct ENGINE_API FTexturePlatformData { int32 SizeX = 0, SizeY = 0; EPixelFormat PixelFormat = PF_Unknown; TArray<FTexture2DMipMap> Mips; };
