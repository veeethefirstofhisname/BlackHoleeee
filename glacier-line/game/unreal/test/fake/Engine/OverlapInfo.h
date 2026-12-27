// Engine: Engine/OverlapInfo.h
#pragma once
#include "CoreMinimal.h"
#include "Engine/HitResult.h"
struct ENGINE_API FOverlapInfo { FOverlapInfo() {} bool bFromSweep = false; FHitResult OverlapInfo; };
