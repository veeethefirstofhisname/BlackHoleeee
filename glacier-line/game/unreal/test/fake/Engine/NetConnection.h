// Engine: Engine/NetConnection.h
#pragma once
#include "CoreMinimal.h"
#include "Engine/EngineBaseTypes.h"
#include "Engine/Player.h"
class UNetDriver; class AActor; enum EConnectionState { USOCK_Invalid = 0, USOCK_Closed = 1, USOCK_Pending = 2, USOCK_Open = 3 };
class ENGINE_API UNetConnection : public UPlayer { FAKE_CLASS(UNetConnection, UPlayer) UNetConnection(const FObjectInitializer& ObjectInitializer = FObjectInitializer::Get()); TObjectPtr<UNetDriver> Driver; TObjectPtr<AActor> OwningActor, ViewTarget; FURL URL; double AvgLag = 0; virtual FString LowLevelGetRemoteAddress(bool bAppendPort = false) { return bAppendPort ? TEXT("127.0.0.1:7777") : TEXT("127.0.0.1"); } EConnectionState GetConnectionState() const { return bFakeClosed ? USOCK_Closed : USOCK_Open; } uint32 bPendingDestroy : 1 = 0; bool bFakeClosed = false; UWorld* FakeOther = nullptr; TWeakObjectPtr<UWorld> FakeOtherNow; protected: virtual void FakeVisit(fake::FRefs& r) override; };
