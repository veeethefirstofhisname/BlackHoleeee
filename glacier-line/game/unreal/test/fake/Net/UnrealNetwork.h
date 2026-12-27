// Engine: Net/UnrealNetwork.h
#pragma once
#include "CoreMinimal.h"
#include "UObject/Class.h"
#include "UObject/UnrealType.h"
#include "UObject/CoreNet.h"
#include "Engine/EngineTypes.h"
namespace fake { ENGINE_API void Lifetime(TArray<FLifetimeProperty>& Out, UClass* c, const TCHAR* Name, ELifetimeCondition Condition); }
#define DOREPLIFETIME(c, v) fake::Lifetime(OutLifetimeProps, c::StaticClass(), TEXT(#v), COND_None); (void)sizeof(((c*)nullptr)->v);
#define DOREPLIFETIME_CONDITION(c, v, cond) fake::Lifetime(OutLifetimeProps, c::StaticClass(), TEXT(#v), cond); (void)sizeof(((c*)nullptr)->v);
