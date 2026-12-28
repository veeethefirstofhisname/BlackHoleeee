// RHI: RHI.h
#pragma once
#include "CoreMinimal.h"
#include "PixelFormat.h"
struct FUpdateTextureRegion2D { uint32 DestX = 0, DestY = 0; int32 SrcX = 0, SrcY = 0; uint32 Width = 0, Height = 0; FUpdateTextureRegion2D() = default; FUpdateTextureRegion2D(uint32 InDestX, uint32 InDestY, int32 InSrcX, int32 InSrcY, uint32 InWidth, uint32 InHeight) : DestX(InDestX), DestY(InDestY), SrcX(InSrcX), SrcY(InSrcY), Width(InWidth), Height(InHeight) {} };
struct FTextureMemoryStats { int64 DedicatedVideoMemory = -1, DedicatedSystemMemory = -1, SharedSystemMemory = -1, TotalGraphicsMemory = -1; uint64 StreamingMemorySize = 0, NonStreamingMemorySize = 0; int64 TexturePoolSize = 0; bool IsUsingLimitedPoolSize() const { return TexturePoolSize > 0; } }; RHI_API void RHIGetTextureMemoryStats(FTextureMemoryStats& OutStats); extern RHI_API FString GRHIAdapterName; extern RHI_API bool GRHISupportsRayTracing;
