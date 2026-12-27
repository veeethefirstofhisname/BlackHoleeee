// Engine: Components/HierarchicalInstancedStaticMeshComponent.h
#pragma once
#include "CoreMinimal.h"
#include "Components/InstancedStaticMeshComponent.h"
class ENGINE_API UHierarchicalInstancedStaticMeshComponent : public UInstancedStaticMeshComponent { FAKE_CLASS(UHierarchicalInstancedStaticMeshComponent, UInstancedStaticMeshComponent) UHierarchicalInstancedStaticMeshComponent(const FObjectInitializer& ObjectInitializer = FObjectInitializer::Get()); uint8 bAutoRebuildTreeOnInstanceChanges : 1 = 1; bool BuildTreeIfOutdated(bool Async, bool ForceUpdate) { (void)Async; (void)ForceUpdate; return true; } };
