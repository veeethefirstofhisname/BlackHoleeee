// Engine: Engine/Engine.h
#pragma once
#include "CoreMinimal.h"
#include "UObject/ObjectMacros.h"
#include "UObject/Object.h"
#include "UObject/UObjectGlobals.h"
#include "Engine/EngineBaseTypes.h"
#include "Containers/IndirectArray.h"
#include "Engine/World.h"
#include "Subsystems/EngineSubsystem.h"
#include "Subsystems/SubsystemCollection.h"
#include "Misc/OutputDeviceRedirector.h"
class UFont; class UGameInstance; class UGameUserSettings; class UGameViewportClient; class UNetDriver; class UMaterial; class UTexture2D;
enum class EGetWorldErrorMode { ReturnNull, LogAndReturnNull, Assert };
struct ENGINE_API FWorldContext { TEnumAsByte<EWorldType::Type> WorldType = EWorldType::None; TObjectPtr<UGameInstance> OwningGameInstance; TObjectPtr<UGameViewportClient> GameViewport; UWorld* World() const { return FakeWorld; } UWorld* FakeWorld = nullptr; };
class ENGINE_API UEngine : public UObject { FAKE_CLASS(UEngine, UObject) UEngine(const FObjectInitializer& ObjectInitializer = FObjectInitializer::Get());
	TObjectPtr<UGameViewportClient> GameViewport; float MinDesiredFrameRate = 35.f, NearClipPlane = 10.f, StreamingDistanceFactor = 1.f; uint32 bSmoothFrameRate : 1 = 0; uint32 bUseFixedFrameRate : 1 = 0; float FixedFrameRate = 30.f; TObjectPtr<UTexture2D> DefaultTexture; TObjectPtr<UMaterial> DefaultLightFunctionMaterial; DECLARE_EVENT_FourParams(UEngine, FOnNetworkFailure, UWorld*, UNetDriver*, ENetworkFailure::Type, const FString&); DECLARE_EVENT_ThreeParams(UEngine, FOnTravelFailure, UWorld*, ETravelFailure::Type, const FString&); FOnNetworkFailure& OnNetworkFailure() { return FakeNetworkFailure; } FOnTravelFailure& OnTravelFailure() { return FakeTravelFailure; }
	UWorld* GetWorldFromContextObject(const UObject* Object, EGetWorldErrorMode ErrorMode) const; UWorld* GetWorldFromContextObjectChecked(const UObject* Object) const { return GetWorldFromContextObject(Object, EGetWorldErrorMode::Assert); } void AddOnScreenDebugMessage(uint64 Key, float TimeToDisplay, FColor DisplayColor, const FString& DebugMessage, bool bNewerOnTop = true, const FVector2D& TextScale = FVector2D::UnitVector); void AddOnScreenDebugMessage(int32 Key, float TimeToDisplay, FColor DisplayColor, const FString& DebugMessage, bool bNewerOnTop = true, const FVector2D& TextScale = FVector2D::UnitVector) { AddOnScreenDebugMessage((uint64)(int64)Key, TimeToDisplay, DisplayColor, DebugMessage, bNewerOnTop, TextScale); } void ClearOnScreenDebugMessages(); virtual bool Exec(UWorld* InWorld, const TCHAR* Cmd, FOutputDevice& Ar = *GLog); const UGameUserSettings* GetGameUserSettings() const; UGameUserSettings* GetGameUserSettings(); void SetMaxFPS(const float MaxFPS); float GetMaxFPS() const; static UFont* GetSmallFont(); static UFont* GetMediumFont(); static UFont* GetLargeFont(); void CancelAllPending(); void CancelPending(UWorld* InWorld, class UPendingNetGame* NewPendingNetGame = nullptr); void SetClientTravel(UWorld* InWorld, const TCHAR* NextURL, ETravelType InTravelType); virtual bool IsEditor() const { return GIsEditor; } const TIndirectArray<FWorldContext>& GetWorldContexts() const { return FakeContexts; } UGameViewportClient* GameViewportForWorld(const UWorld* InWorld) const; template <typename TSubsystemClass> TSubsystemClass* GetEngineSubsystem() const { return (TSubsystemClass*)FakeSubsystems.GetSubsystemInternal(TSubsystemClass::StaticClass()); } bool IsInitialized() const { return true; } void PerformGarbageCollectionAndCleanupActors(); void ForceGarbageCollection(bool bFullPurge = false); void TrimMemory() {}
	FSubsystemCollectionBase FakeSubsystems{nullptr}; TIndirectArray<FWorldContext> FakeContexts; TArray<TPair<uint64, FString>> FakeMessages; FString FakeTravel; UWorld* FakeTravelWorld = nullptr;
protected: virtual void FakeVisit(fake::FRefs& r) override; private: FOnNetworkFailure FakeNetworkFailure; FOnTravelFailure FakeTravelFailure; mutable TObjectPtr<UGameUserSettings> FakeSettings; };
extern ENGINE_API UEngine* GEngine;
