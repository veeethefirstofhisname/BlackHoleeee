// Engine: GameFramework/OnlineReplStructs.h
#pragma once
#include "CoreMinimal.h"
struct ENGINE_API FUniqueNetIdRepl { bool IsValid() const { return !FakeId.IsEmpty(); } FString ToString() const { return FakeId; } bool operator==(const FUniqueNetIdRepl& o) const { return FakeId == o.FakeId; } FString FakeId; };
