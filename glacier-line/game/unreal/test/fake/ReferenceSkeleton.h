// Engine: ReferenceSkeleton.h
#pragma once
#include "CoreMinimal.h"
struct FMeshBoneInfo { FName Name; int32 ParentIndex = INDEX_NONE; };
/// bones with their places seen from their parents; a parent always stands before its children
struct ENGINE_API FReferenceSkeleton {
	int32 GetNum() const { return FakeInfo.Num(); } int32 GetRawBoneNum() const { return FakeInfo.Num(); } const TArray<FMeshBoneInfo>& GetRefBoneInfo() const { return FakeInfo; } const TArray<FTransform>& GetRefBonePose() const { return FakePose; }
	FName GetBoneName(const int32 BoneIndex) const { return FakeInfo[BoneIndex].Name; } int32 GetParentIndex(const int32 BoneIndex) const { return FakeInfo[BoneIndex].ParentIndex; } bool IsValidIndex(int32 Index) const { return FakeInfo.IsValidIndex(Index); }
	int32 FindBoneIndex(const FName& BoneName) const { return FakeInfo.IndexOfByPredicate([&BoneName](const FMeshBoneInfo& b) { return b.Name == BoneName; }); }
	int32 FakeAdd(FName Name, int32 Parent, const FTransform& Pose) { check(Parent < FakeInfo.Num()); FakeInfo.Add({Name, Parent}); FakePose.Add(Pose); return FakeInfo.Num() - 1; }
	TArray<FMeshBoneInfo> FakeInfo; TArray<FTransform> FakePose;
};
namespace fake { ENGINE_API void Bones(FReferenceSkeleton& s); ENGINE_API void BonesDrawn(); }      // the bones of a person of the rules (core/gl_body.h), every one with axes of its own
