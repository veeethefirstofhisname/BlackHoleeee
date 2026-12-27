// RHI: RHI.h
#pragma once
#include "CoreMinimal.h"
#include "PixelFormat.h"
struct FTextureMemoryStats { int64 DedicatedVideoMemory = -1, DedicatedSystemMemory = -1, SharedSystemMemory = -1, TotalGraphicsMemory = -1; uint64 StreamingMemorySize = 0, NonStreamingMemorySize = 0; int64 TexturePoolSize = 0; bool IsUsingLimitedPoolSize() const { return TexturePoolSize > 0; } }; RHI_API void RHIGetTextureMemoryStats(FTextureMemoryStats& OutStats); extern RHI_API FString GRHIAdapterName; extern RHI_API bool GRHISupportsRayTracing;
