// Engine: GameFramework/WorldSettings.h
#pragma once
#include "CoreMinimal.h"
#include "GameFramework/Info.h"
#include "Templates/SubclassOf.h"
class AGameModeBase; class APlayerState;
class ENGINE_API AWorldSettings : public AInfo { FAKE_CLASS(AWorldSettings, AInfo) AWorldSettings(const FObjectInitializer& ObjectInitializer = FObjectInitializer::Get()); TSubclassOf<AGameModeBase> DefaultGameMode; float KillZ = -1048575.f, WorldGravityZ = 0.f, GlobalGravityZ = 0.f, TimeDilation = 1.f, DefaultMaxDistanceFieldOcclusionDistance = 600.f; uint8 bEnableWorldBoundsChecks : 1 = 1; uint8 bForceNoPrecomputedLighting : 1 = 0; uint8 bEnableNavigationSystem : 1 = 1; uint8 bEnableAISystem : 1 = 1; APlayerState* GetPauserPlayerState() const { return FakePauser; } void SetPauserPlayerState(APlayerState* s) { FakePauser = s; } float GetEffectiveTimeDilation() const { return TimeDilation; } virtual float SetTimeDilation(float NewTimeDilation) { return TimeDilation = NewTimeDilation; } private: APlayerState* FakePauser = nullptr; };
