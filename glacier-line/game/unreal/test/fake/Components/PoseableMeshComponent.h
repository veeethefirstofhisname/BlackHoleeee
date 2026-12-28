// Engine: Components/PoseableMeshComponent.h
#pragma once
#include "CoreMinimal.h"
#include "Components/SkinnedMeshComponent.h"
class ENGINE_API UPoseableMeshComponent : public USkinnedMeshComponent { FAKE_CLASS(UPoseableMeshComponent, USkinnedMeshComponent) UPoseableMeshComponent(const FObjectInitializer& ObjectInitializer = FObjectInitializer::Get());
	TArray<FTransform> BoneSpaceTransforms; void SetBoneTransformByName(FName BoneName, const FTransform& InTransform, EBoneSpaces::Type BoneSpace); FTransform GetBoneTransformByName(FName BoneName, EBoneSpaces::Type BoneSpace); void MarkRefreshTransformDirty() { FakeDirty = true; }
	virtual void RefreshBoneTransforms(FActorComponentTickFunction* TickFunction = nullptr) override; virtual bool AllocateTransformData() override; virtual void TickComponent(float DeltaTime, ELevelTick TickType, FActorComponentTickFunction* ThisTickFunction) override; int32 FakeRefreshed = 0, FakeTimes = 0; uint64 FakePicture = 0; bool FakeDirty = false, FakeOld = false; TArray<FTransform> FakeDrawn; };
