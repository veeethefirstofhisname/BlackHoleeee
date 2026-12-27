// Engine: Engine/GameInstance.h
#pragma once
#include "CoreMinimal.h"
#include "UObject/ObjectMacros.h"
#include "UObject/Object.h"
#include "UObject/UObjectGlobals.h"
#include "Engine/EngineBaseTypes.h"
#include "Subsystems/GameInstanceSubsystem.h"
#include "Subsystems/SubsystemCollection.h"
class APlayerController; class FTimerManager; class UGameViewportClient; class ULocalPlayer; class UWorld; class AGameModeBase;
class ENGINE_API UGameInstance : public UObject { FAKE_CLASS(UGameInstance, UObject) UGameInstance(const FObjectInitializer& ObjectInitializer = FObjectInitializer::Get()); virtual ~UGameInstance();
	FString PIEMapName; virtual void Init(); virtual void Shutdown(); void InitializeStandalone(const FName InPackageName = NAME_None, UPackage* InWorldPackage = nullptr); void StartGameInstance(); virtual void OnStart() {} virtual UWorld* GetWorld() const final { return FakeWorld; } FTimerManager& GetTimerManager() const { return *TimerManager; } template <typename TSubsystemClass> TSubsystemClass* GetSubsystem() const { return (TSubsystemClass*)FakeSubsystems.GetSubsystemInternal(TSubsystemClass::StaticClass()); } template <typename TSubsystemClass> static FORCEINLINE TSubsystemClass* GetSubsystem(const UGameInstance* GameInstance) { return GameInstance ? GameInstance->GetSubsystem<TSubsystemClass>() : nullptr; }
	int32 GetNumLocalPlayers() const { return LocalPlayers.Num(); } ULocalPlayer* GetFirstGamePlayer() const { return LocalPlayers.Num() ? LocalPlayers[0].Get() : nullptr; } ULocalPlayer* GetLocalPlayerByIndex(const int32 Index) const { return LocalPlayers.IsValidIndex(Index) ? LocalPlayers[Index].Get() : nullptr; } const TArray<ULocalPlayer*>& GetLocalPlayers() const { return ObjectPtrDecay(LocalPlayers); } APlayerController* GetFirstLocalPlayerController(const UWorld* World = nullptr) const; APlayerController* GetPrimaryPlayerController(bool bRequiresValidUniqueId = true) const { (void)bRequiresValidUniqueId; return GetFirstLocalPlayerController(); } UGameViewportClient* GetGameViewportClient() const { return FakeViewport; } ULocalPlayer* CreateLocalPlayer(int32 ControllerId, FString& OutError, bool bSpawnPlayerController); virtual int32 AddLocalPlayer(ULocalPlayer* NewPlayer, int32 ControllerId); virtual void ReturnToMainMenu(); virtual void OnWorldChanged(UWorld* OldWorld, UWorld* NewWorld) { (void)OldWorld; (void)NewWorld; } bool IsDedicatedServerInstance() const { return false; } virtual void LoadComplete(const float LoadTime, const FString& MapName) { (void)LoadTime; (void)MapName; } bool EnableListenServer(bool bEnable, int32 PortOverride = 0);
	TObjectPtr<UWorld> FakeWorld; TObjectPtr<UGameViewportClient> FakeViewport; FSubsystemCollectionBase FakeSubsystems{nullptr};
protected: virtual void FakeVisit(fake::FRefs& r) override; TArray<TObjectPtr<ULocalPlayer>> LocalPlayers; FTimerManager* TimerManager = nullptr; };
