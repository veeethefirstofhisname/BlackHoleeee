// Engine: Engine/StreamableRenderAsset.h
#pragma once
#include "CoreMinimal.h"
#include "UObject/Object.h"
#include "UObject/UObjectGlobals.h"
class ENGINE_API UStreamableRenderAsset : public UObject { FAKE_CLASS(UStreamableRenderAsset, UObject) UStreamableRenderAsset(const FObjectInitializer& ObjectInitializer = FObjectInitializer::Get()); void SetForceMipLevelsToBeResident(float Seconds, int32 CinematicLODGroupMask = 0) { (void)Seconds; (void)CinematicLODGroupMask; } uint8 NeverStream : 1 = 0; };
