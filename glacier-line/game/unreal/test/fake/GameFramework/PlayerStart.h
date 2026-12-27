// Engine: GameFramework/PlayerStart.h
#pragma once
#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
class ENGINE_API ANavigationObjectBase : public AActor { FAKE_CLASS(ANavigationObjectBase, AActor) ANavigationObjectBase(const FObjectInitializer& ObjectInitializer = FObjectInitializer::Get()); }; class ENGINE_API APlayerStart : public ANavigationObjectBase { FAKE_CLASS(APlayerStart, ANavigationObjectBase) APlayerStart(const FObjectInitializer& ObjectInitializer = FObjectInitializer::Get()); FName PlayerStartTag; };
