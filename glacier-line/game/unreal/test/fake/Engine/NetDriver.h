// Engine: Engine/NetDriver.h
#pragma once
#include "CoreMinimal.h"
#include "UObject/Object.h"
#include "UObject/UObjectGlobals.h"
#include "Engine/EngineBaseTypes.h"
class UNetConnection; class UWorld;
class ENGINE_API UNetDriver : public UObject { FAKE_CLASS(UNetDriver, UObject) UNetDriver(const FObjectInitializer& ObjectInitializer = FObjectInitializer::Get()); TObjectPtr<UNetConnection> ServerConnection; TArray<TObjectPtr<UNetConnection>> ClientConnections; int32 MaxClientRate = 100000, MaxInternetClientRate = 100000; virtual bool IsServer() const { return !ServerConnection; } virtual UWorld* GetWorld() const override final { return World; } TObjectPtr<UWorld> World; int32 GetNetServerMaxTickRate() const { return 30; } protected: virtual void FakeVisit(fake::FRefs& r) override; };
