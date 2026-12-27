// Engine: GameFramework/PlayerState.h
#pragma once
#include "CoreMinimal.h"
#include "UObject/ObjectMacros.h"
#include "GameFramework/Info.h"
#include "GameFramework/OnlineReplStructs.h"
class APlayerController; class APawn;
class ENGINE_API APlayerState : public AInfo { FAKE_CLASS(APlayerState, AInfo) APlayerState(const FObjectInitializer& ObjectInitializer = FObjectInitializer::Get()); virtual void SetPlayerName(const FString& S) { FakeName = S; } FString GetPlayerName() const { return FakeName; } int32 GetPlayerId() const { return FakeId; } void SetPlayerId(const int32 NewId) { FakeId = NewId; } float GetScore() const { return FakeScore; } void SetScore(const float NewScore) { FakeScore = NewScore; } float GetPingInMilliseconds() const; APawn* GetPawn() const { return FakePawn; } template <class T> T* GetPawn() const { return Cast<T>((UObject*)FakePawn.Get()); } APlayerController* GetPlayerController() const; AController* GetOwningController() const; const FUniqueNetIdRepl& GetUniqueId() const { return FakeUnique; } void SetUniqueId(const FUniqueNetIdRepl& i) { FakeUnique = i; } bool IsOnlyASpectator() const { return false; } bool IsInactive() const { return false; } virtual void OnRep_PlayerName() {} void FakeSetPawn(APawn* p) { FakePawn = p; } protected: virtual void FakeVisit(fake::FRefs& r) override; virtual void PostInitializeComponents() override; private: FString FakeName; int32 FakeId = 0; float FakeScore = 0.f; TObjectPtr<APawn> FakePawn; FUniqueNetIdRepl FakeUnique; };
