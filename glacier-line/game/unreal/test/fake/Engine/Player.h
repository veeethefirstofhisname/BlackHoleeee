// Engine: Engine/Player.h
#pragma once
#include "CoreMinimal.h"
#include "UObject/Object.h"
#include "UObject/UObjectGlobals.h"
class APlayerController; class UWorld;
class ENGINE_API UPlayer : public UObject { FAKE_CLASS(UPlayer, UObject) UPlayer(const FObjectInitializer& ObjectInitializer = FObjectInitializer::Get()); TObjectPtr<APlayerController> PlayerController; int32 CurrentNetSpeed = 0; virtual APlayerController* GetPlayerController(const UWorld* const InWorld) const { (void)InWorld; return PlayerController; } void SwitchController(APlayerController* PC); FString ConsoleCommand(const FString& Cmd, bool bWriteToLog = true); protected: virtual void FakeVisit(fake::FRefs& r) override; };
