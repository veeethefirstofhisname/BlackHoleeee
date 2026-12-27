// Engine: Components/PostProcessComponent.h
#pragma once
#include "CoreMinimal.h"
#include "Components/SceneComponent.h"
#include "Engine/BlendableInterface.h"
#include "Engine/Scene.h"
class ENGINE_API UPostProcessComponent : public USceneComponent { FAKE_CLASS(UPostProcessComponent, USceneComponent) UPostProcessComponent(const FObjectInitializer& ObjectInitializer = FObjectInitializer::Get()); FPostProcessSettings Settings; float Priority = 0.f, BlendRadius = 100.f, BlendWeight = 1.f; uint32 bEnabled : 1 = 1; uint32 bUnbound : 1 = 1; void AddOrUpdateBlendable(TScriptInterface<IBlendableInterface> InBlendableObject, float InWeight = 1.0f) { Settings.AddBlendable(InBlendableObject.GetObject(), InWeight); } protected: virtual void FakeVisit(fake::FRefs& r) override { Super::FakeVisit(r); Settings.FakeVisit(r); } };
