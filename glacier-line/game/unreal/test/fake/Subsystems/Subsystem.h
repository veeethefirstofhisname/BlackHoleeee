// Engine: Subsystems/Subsystem.h
#pragma once
#include "CoreMinimal.h"
#include "UObject/Object.h"
#include "UObject/UObjectGlobals.h"
#include "Templates/SubclassOf.h"
class FSubsystemCollectionBase; class USubsystem;
class ENGINE_API USubsystem : public UObject { FAKE_CLASS(USubsystem, UObject) USubsystem(); virtual bool ShouldCreateSubsystem(UObject* Outer) const { (void)Outer; return true; } virtual void Initialize(FSubsystemCollectionBase& Collection) { (void)Collection; } virtual void Deinitialize() {} private: friend class FSubsystemCollectionBase; FSubsystemCollectionBase* InternalOwningSubsystem = nullptr; }; class ENGINE_API UDynamicSubsystem : public USubsystem { FAKE_CLASS(UDynamicSubsystem, USubsystem) UDynamicSubsystem(); };
