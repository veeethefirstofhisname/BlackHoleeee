// Engine: Animation/AnimSequenceBase.h
#pragma once
#include "CoreMinimal.h"
#include "Animation/AnimationAsset.h"
class ENGINE_API UAnimSequenceBase : public UAnimationAsset { FAKE_CLASS(UAnimSequenceBase, UAnimationAsset) UAnimSequenceBase(const FObjectInitializer& ObjectInitializer = FObjectInitializer::Get()); float RateScale = 1.f; bool bLoop = false; virtual float GetPlayLength() const override { return FakeLength; } float FakeLength = 1.f; };
