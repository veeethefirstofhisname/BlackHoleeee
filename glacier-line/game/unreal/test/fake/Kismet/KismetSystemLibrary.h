// Engine: Kismet/KismetSystemLibrary.h
#pragma once
#include "CoreMinimal.h"
#include "Kismet/BlueprintFunctionLibrary.h"
class APlayerController; namespace EQuitPreference { enum Type : int { Quit, Background }; }
class ENGINE_API UKismetSystemLibrary : public UBlueprintFunctionLibrary { FAKE_CLASS(UKismetSystemLibrary, UBlueprintFunctionLibrary) UKismetSystemLibrary(const FObjectInitializer& ObjectInitializer = FObjectInitializer::Get()); static void QuitGame(const UObject* WorldContextObject, APlayerController* SpecificPlayer, TEnumAsByte<EQuitPreference::Type> QuitPreference, bool bIgnorePlatformRestrictions); static void ExecuteConsoleCommand(const UObject* WorldContextObject, const FString& Command, APlayerController* SpecificPlayer = nullptr); static FString GetEngineVersion() { return TEXT("5.9.0"); } static FString GetGameName(); static FString GetPlatformUserName(); static bool IsStandalone(const UObject* WorldContextObject); static bool IsServer(const UObject* WorldContextObject); static FString GetProjectDirectory(); };
