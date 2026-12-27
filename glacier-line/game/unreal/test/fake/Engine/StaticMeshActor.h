// Engine: Engine/StaticMeshActor.h
#pragma once
#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
class UStaticMeshComponent;
class ENGINE_API AStaticMeshActor : public AActor { FAKE_CLASS(AStaticMeshActor, AActor) AStaticMeshActor(const FObjectInitializer& ObjectInitializer = FObjectInitializer::Get()); void SetMobility(EComponentMobility::Type InMobility); UStaticMeshComponent* GetStaticMeshComponent() const { return StaticMeshComponent; } bool bStaticMeshReplicateMovement = false; protected: virtual void FakeVisit(fake::FRefs& r) override { Super::FakeVisit(r); fake::Refer(r, StaticMeshComponent); } private: TObjectPtr<UStaticMeshComponent> StaticMeshComponent; };
