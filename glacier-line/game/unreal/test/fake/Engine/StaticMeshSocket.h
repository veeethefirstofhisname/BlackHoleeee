// Engine: Engine/StaticMeshSocket.h
#pragma once
#include "CoreMinimal.h"
#include "UObject/Object.h"
#include "UObject/UObjectGlobals.h"
class ENGINE_API UStaticMeshSocket : public UObject { FAKE_CLASS(UStaticMeshSocket, UObject) UStaticMeshSocket(const FObjectInitializer& ObjectInitializer = FObjectInitializer::Get()); FName SocketName; FVector RelativeLocation = FVector::ZeroVector; FRotator RelativeRotation = FRotator::ZeroRotator; FVector RelativeScale = FVector(1.0, 1.0, 1.0); FString Tag; };
