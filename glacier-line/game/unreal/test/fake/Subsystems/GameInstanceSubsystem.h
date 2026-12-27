// Engine: Subsystems/GameInstanceSubsystem.h
#pragma once
#include "CoreMinimal.h"
#include "Subsystems/Subsystem.h"
class UGameInstance;
class ENGINE_API UGameInstanceSubsystem : public USubsystem { FAKE_CLASS(UGameInstanceSubsystem, USubsystem) UGameInstanceSubsystem(); UGameInstance* GetGameInstance() const; virtual UWorld* GetWorld() const override; };
