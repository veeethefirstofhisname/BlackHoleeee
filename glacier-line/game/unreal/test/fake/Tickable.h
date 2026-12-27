// Engine: Tickable.h
#pragma once
#include "CoreMinimal.h"
#include "Stats/Stats.h"
#include "Engine/EngineBaseTypes.h"
class UWorld; enum class ETickableTickType : uint8 { Conditional, Always, Never, NewObject };
class ENGINE_API FTickableObjectBase { public: virtual ~FTickableObjectBase() {} virtual void Tick(float DeltaTime) = 0; virtual ETickableTickType GetTickableTickType() const { return ETickableTickType::Conditional; } virtual bool IsTickable() const { return true; } virtual bool IsAllowedToTick() const { return true; } virtual TStatId GetStatId() const = 0; };
class ENGINE_API FTickableGameObject : public FTickableObjectBase { public: FTickableGameObject(); virtual ~FTickableGameObject(); virtual bool IsTickableWhenPaused() const { return false; } virtual bool IsTickableInEditor() const { return false; } virtual UWorld* GetTickableGameObjectWorld() const { return nullptr; } void SetTickableTickType(ETickableTickType NewTickType); static void TickObjects(UWorld* World, const int32 LevelTickType, const bool bIsPaused, const float DeltaSeconds); private: ETickableTickType FakeType = ETickableTickType::NewObject; };
