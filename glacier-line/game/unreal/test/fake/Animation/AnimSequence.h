// Engine: Animation/AnimSequence.h
#pragma once
#include "CoreMinimal.h"
#include "Animation/AnimSequenceBase.h"
class ENGINE_API UAnimSequence : public UAnimSequenceBase { FAKE_CLASS(UAnimSequence, UAnimSequenceBase) UAnimSequence(const FObjectInitializer& ObjectInitializer = FObjectInitializer::Get()); bool bEnableRootMotion = false, bForceRootLock = false; };
