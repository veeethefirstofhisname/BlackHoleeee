// Engine: EngineUtils.h
#pragma once
#include "CoreMinimal.h"
#include "Engine/EngineTypes.h"
#include "Engine/World.h"
#include "Engine/Level.h"
#include "GameFramework/Actor.h"
enum class EActorIteratorFlags { AllActors = 0x0, SkipPendingKill = 0x1, OnlySelectedActors = 0x2, OnlyActiveLevels = 0x4 }; ENUM_CLASS_FLAGS(EActorIteratorFlags)
/// all actors of one class in a world. Like in Unreal the list is made at the beginning: actors that come later are not in it
template <typename ActorType> class TActorIterator { public: explicit TActorIterator(const UWorld* InWorld, TSubclassOf<ActorType> InClass = ActorType::StaticClass(), EActorIteratorFlags InFlags = EActorIteratorFlags::OnlyActiveLevels | EActorIteratorFlags::SkipPendingKill) { (void)InFlags; check(InWorld); for (AActor* a : InWorld->PersistentLevel->Actors) if (IsValid(a) && a->IsA(InClass.Get())) List.Add(a); Skip(); } void operator++() { ++At; Skip(); } explicit operator bool() const { return At < List.Num(); } bool operator!() const { return !(bool)*this; } ActorType* operator*() const { return CastChecked<ActorType>(List[At].Get()); } ActorType* operator->() const { return **this; } private: void Skip() { while (At < List.Num() && !List[At].IsValid()) ++At; } TArray<TWeakObjectPtr<AActor>> List; int32 At = 0; };
typedef TActorIterator<AActor> FActorIterator; template <typename ActorType> struct TActorRange { explicit TActorRange(const UWorld* InWorld, TSubclassOf<ActorType> InClass = ActorType::StaticClass()) : W(InWorld), C(InClass) {} struct FEnd {}; struct FIt { TActorIterator<ActorType> I; bool operator!=(FEnd) const { return (bool)I; } void operator++() { ++I; } ActorType* operator*() const { return *I; } }; FIt begin() const { return FIt{TActorIterator<ActorType>(W, C)}; } FEnd end() const { return FEnd(); } private: const UWorld* W; TSubclassOf<ActorType> C; };
