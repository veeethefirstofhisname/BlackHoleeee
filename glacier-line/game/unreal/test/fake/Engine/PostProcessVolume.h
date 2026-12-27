// Engine: Engine/PostProcessVolume.h
#pragma once
#include "CoreMinimal.h"
#include "GameFramework/Volume.h"
#include "Engine/Scene.h"
class ENGINE_API APostProcessVolume : public AVolume { FAKE_CLASS(APostProcessVolume, AVolume) APostProcessVolume(const FObjectInitializer& ObjectInitializer = FObjectInitializer::Get()); FPostProcessSettings Settings; float Priority = 0.f, BlendRadius = 100.f, BlendWeight = 1.f; uint32 bEnabled : 1 = 1; uint32 bUnbound : 1 = 0; protected: virtual void FakeVisit(fake::FRefs& r) override { Super::FakeVisit(r); Settings.FakeVisit(r); } };
