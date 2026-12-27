// Engine: Engine/LocalPlayer.h
#pragma once
#include "CoreMinimal.h"
#include "Engine/Player.h"
#include "Subsystems/LocalPlayerSubsystem.h"
#include "Subsystems/SubsystemCollection.h"
class UGameInstance; class UGameViewportClient;
class ENGINE_API ULocalPlayer : public UPlayer { FAKE_CLASS(ULocalPlayer, UPlayer) ULocalPlayer(const FObjectInitializer& ObjectInitializer = FObjectInitializer::Get()); TObjectPtr<UGameViewportClient> ViewportClient; FVector2D Origin = FVector2D::ZeroVector, Size = FVector2D(1.0, 1.0); template <typename TSubsystemClass> TSubsystemClass* GetSubsystem() const { return (TSubsystemClass*)FakeSubsystems.GetSubsystemInternal(TSubsystemClass::StaticClass()); } virtual bool SpawnPlayActor(const FString& URL, FString& OutError, UWorld* InWorld); virtual FString GetNickname() const; UGameInstance* GetGameInstance() const; virtual UWorld* GetWorld() const override; int32 GetControllerId() const { return 0; } bool IsPrimaryPlayer() const { return true; } virtual FString GetGameLoginOptions() const { return TEXT(""); } FSubsystemCollectionBase FakeSubsystems{nullptr}; protected: virtual void FakeVisit(fake::FRefs& r) override; };
