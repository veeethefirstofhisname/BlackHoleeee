// Engine: Engine/LatentActionManager.h
#pragma once
#include "CoreMinimal.h"
#include "UObject/ObjectPtr.h"
struct FLatentActionInfo { int32 Linkage = INDEX_NONE, UUID = INDEX_NONE; FName ExecutionFunction; TObjectPtr<UObject> CallbackTarget; };
