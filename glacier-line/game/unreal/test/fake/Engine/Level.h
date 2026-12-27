// Engine: Engine/Level.h
#pragma once
#include "CoreMinimal.h"
#include "UObject/Object.h"
#include "UObject/UObjectGlobals.h"
#include "Engine/EngineTypes.h"
class AActor; class UWorld; class AWorldSettings;
class ENGINE_API ULevel : public UObject { FAKE_CLASS(ULevel, UObject) ULevel(const FObjectInitializer& ObjectInitializer = FObjectInitializer::Get()); TArray<TObjectPtr<AActor>> Actors; TObjectPtr<UWorld> OwningWorld; uint8 bIsVisible : 1 = 1; AWorldSettings* GetWorldSettings(bool bChecked = true) const; virtual UWorld* GetWorld() const override final { return OwningWorld; } bool IsPersistentLevel() const { return true; } protected: virtual void FakeVisit(fake::FRefs& r) override { Super::FakeVisit(r); fake::Refer(r, Actors); fake::Refer(r, OwningWorld); fake::Refer(r, WorldSettings); } private: friend class UWorld; TObjectPtr<AWorldSettings> WorldSettings; };
