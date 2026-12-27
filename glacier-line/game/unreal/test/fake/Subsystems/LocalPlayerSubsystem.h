// Engine: Subsystems/LocalPlayerSubsystem.h
#pragma once
#include "CoreMinimal.h"
#include "Subsystems/Subsystem.h"
class ULocalPlayer;
class ENGINE_API ULocalPlayerSubsystem : public USubsystem { FAKE_CLASS(ULocalPlayerSubsystem, USubsystem) ULocalPlayerSubsystem(); template <typename LocalPlayerType = ULocalPlayer> LocalPlayerType* GetLocalPlayer() const { return Cast<LocalPlayerType>(GetOuter()); } };
