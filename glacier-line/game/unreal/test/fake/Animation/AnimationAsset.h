// Engine: Animation/AnimationAsset.h
#pragma once
#include "CoreMinimal.h"
#include "UObject/Object.h"
#include "UObject/UObjectGlobals.h"
class USkeleton;
class ENGINE_API UAnimationAsset : public UObject { FAKE_CLASS(UAnimationAsset, UObject) UAnimationAsset(const FObjectInitializer& ObjectInitializer = FObjectInitializer::Get()); USkeleton* GetSkeleton() const { return FakeSkeleton; } virtual float GetPlayLength() const { return 0.f; } TObjectPtr<USkeleton> FakeSkeleton; protected: virtual void FakeVisit(fake::FRefs& r) override; };
