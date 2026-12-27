// Engine: Subsystems/SubsystemCollection.h
#pragma once
#include "CoreMinimal.h"
#include "Subsystems/Subsystem.h"
#include "Templates/Function.h"
#include "Templates/SubclassOf.h"
class ENGINE_API FSubsystemCollectionBase { public: void Initialize(UObject* NewOuter); void Deinitialize(); USubsystem* InitializeDependency(TSubclassOf<USubsystem> SubsystemClass); template <class TSubsystemClass> TSubsystemClass* InitializeDependency() { return Cast<TSubsystemClass>(InitializeDependency(TSubsystemClass::StaticClass())); } FSubsystemCollectionBase(UClass* InBaseType) : BaseType(InBaseType) {} USubsystem* GetSubsystemInternal(UClass* SubsystemClass) const; void FakeEach(const TFunction<void(USubsystem*)>& f) const { for (USubsystem* s : FakeAll) f(s); } void FakeRefer(fake::FRefs& r) { fake::Refer(r, FakeAll); } private: UClass* BaseType; UObject* Outer = nullptr; TArray<TObjectPtr<USubsystem>> FakeAll; };
