// Engine: Camera/CameraActor.h
#pragma once
#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
class UCameraComponent;
class ENGINE_API ACameraActor : public AActor { FAKE_CLASS(ACameraActor, AActor) ACameraActor(const FObjectInitializer& ObjectInitializer = FObjectInitializer::Get()); UCameraComponent* GetCameraComponent() const { return CameraComponent; } protected: virtual void FakeVisit(fake::FRefs& r) override { Super::FakeVisit(r); fake::Refer(r, CameraComponent); fake::Refer(r, SceneComponent); } private: TObjectPtr<UCameraComponent> CameraComponent; TObjectPtr<USceneComponent> SceneComponent; };
