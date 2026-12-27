// CoreUObject: UObject/SavePackage.h
#pragma once
#include "CoreMinimal.h"
#include "Misc/DateTime.h"
#include "UObject/ObjectMacros.h"
#include "CoreGlobals.h"
class FOutputDevice; class FSavePackageContext; class ITargetPlatform;
struct FSavePackageArgs {
	const ITargetPlatform* TargetPlatform = nullptr; EObjectFlags TopLevelFlags = RF_NoFlags; uint32 SaveFlags = SAVE_None; bool bForceByteSwapping = false, bWarnOfLongFilename = true, bSlowTask = true; FDateTime FinalTimeStamp; FOutputDevice* Error = nullptr; FSavePackageContext* SavePackageContext = nullptr;
};
enum class ESavePackageResult { Success, Canceled, Error, DifferentContent, GenerateStub, MissingFile, ContainsEditorOnlyData, ReferencedOnlyByEditorOnlyData, ValidatorSuppress, ValidatorError }; struct FSavePackageResultStruct { ESavePackageResult Result; int64 TotalFileSize = 0; FSavePackageResultStruct() : Result(ESavePackageResult::Error) {} FSavePackageResultStruct(ESavePackageResult r) : Result(r) {} bool operator==(const FSavePackageResultStruct& o) const { return Result == o.Result; } bool IsSuccessful() const { return Result == ESavePackageResult::Success; } };
