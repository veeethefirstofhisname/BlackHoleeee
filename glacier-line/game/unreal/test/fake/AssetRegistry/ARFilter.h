// CoreUObject: AssetRegistry/ARFilter.h
#pragma once
#include "AssetRegistry/AssetData.h"
struct FARFilter { TArray<FName> PackageNames, PackagePaths; TArray<FSoftObjectPath> SoftObjectPaths; TArray<FTopLevelAssetPath> ClassPaths; TMultiMap<FName, TOptional<FString>> TagsAndValues; bool bRecursivePaths = false, bRecursiveClasses = false, bIncludeOnlyOnDiskAssets = false; };
