// Engine: Subsystems/WorldSubsystem.h
#pragma once
#include "CoreMinimal.h"
#include "Subsystems/Subsystem.h"
#include "Tickable.h"
#include "Engine/EngineTypes.h"
class UWorld;
class ENGINE_API UWorldSubsystem : public USubsystem { FAKE_CLASS(UWorldSubsystem, USubsystem) UWorldSubsystem(); virtual UWorld* GetWorld() const override final; UWorld& GetWorldRef() const; virtual void PostInitialize() {} virtual void OnWorldBeginPlay(UWorld& InWorld) { (void)InWorld; } virtual void OnWorldComponentsUpdated(UWorld& World) { (void)World; } virtual void PreDeinitialize() {} virtual void UpdateStreamingState() {} virtual bool ShouldCreateSubsystem(UObject* Outer) const override; protected: virtual bool DoesSupportWorldType(const EWorldType::Type WorldType) const; };
class ENGINE_API UTickableWorldSubsystem : public UWorldSubsystem, public FTickableGameObject { FAKE_CLASS(UTickableWorldSubsystem, UWorldSubsystem) UTickableWorldSubsystem(); virtual UWorld* GetTickableGameObjectWorld() const override { return GetWorld(); } virtual ETickableTickType GetTickableTickType() const override; virtual bool IsAllowedToTick() const override final; virtual void Tick(float DeltaTime) override; virtual TStatId GetStatId() const override PURE_VIRTUAL(UTickableWorldSubsystem::GetStatId, return TStatId();); virtual void Initialize(FSubsystemCollectionBase& Collection) override; virtual void Deinitialize() override; bool IsInitialized() const { return bInitialized; } private: bool bInitialized = false; };
