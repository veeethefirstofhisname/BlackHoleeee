// Engine: GameFramework/HUD.h
#pragma once
#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
class APlayerController; class UCanvas;
class ENGINE_API AHUD : public AActor { FAKE_CLASS(AHUD, AActor) AHUD(const FObjectInitializer& ObjectInitializer = FObjectInitializer::Get()); TObjectPtr<APlayerController> PlayerOwner; uint8 bShowHUD : 1 = 1; TObjectPtr<UCanvas> Canvas; virtual void DrawHUD() {} APlayerController* GetOwningPlayerController() const { return PlayerOwner; } virtual void PostInitializeComponents() override; protected: virtual void FakeVisit(fake::FRefs& r) override; };
