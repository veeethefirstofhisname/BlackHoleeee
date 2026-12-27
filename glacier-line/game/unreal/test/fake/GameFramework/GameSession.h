// Engine: GameFramework/GameSession.h
#pragma once
#include "CoreMinimal.h"
#include "GameFramework/Info.h"
class APlayerController;
class ENGINE_API AGameSession : public AInfo { FAKE_CLASS(AGameSession, AInfo) AGameSession(const FObjectInitializer& ObjectInitializer = FObjectInitializer::Get()); int32 MaxSpectators = 2, MaxPlayers = 16; virtual bool KickPlayer(APlayerController* KickedPlayer, const FText& KickReason) { (void)KickedPlayer; (void)KickReason; return false; } virtual FString ApproveLogin(const FString& Options); };
