// Engine: GameFramework/GameStateBase.h
#pragma once
#include "CoreMinimal.h"
#include "Templates/SubclassOf.h"
#include "GameFramework/Info.h"
class AGameModeBase; class APlayerState; class ASpectatorPawn; class AController;
class ENGINE_API AGameStateBase : public AInfo { FAKE_CLASS(AGameStateBase, AInfo) AGameStateBase(const FObjectInitializer& ObjectInitializer = FObjectInitializer::Get()); TSubclassOf<AGameModeBase> GameModeClass; TObjectPtr<AGameModeBase> AuthorityGameMode; TArray<TObjectPtr<APlayerState>> PlayerArray; virtual double GetServerWorldTimeSeconds() const; virtual bool HasBegunPlay() const; virtual bool HasMatchStarted() const { return HasBegunPlay(); } virtual void AddPlayerState(APlayerState* PlayerState); virtual void RemovePlayerState(APlayerState* PlayerState); virtual void HandleBeginPlay(); virtual void PostInitializeComponents() override; protected: virtual void FakeVisit(fake::FRefs& r) override; };
