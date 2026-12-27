// CoreUObject: Misc/PackageName.h
#pragma once
#include "CoreMinimal.h"
class UPackage;
class COREUOBJECT_API FPackageName {
public:
	static FString GetShortName(const FString& LongName); static FString GetShortName(const FName& LongName) { return GetShortName(LongName.ToString()); } static FString GetShortName(const TCHAR* LongName) { return GetShortName(FString(LongName)); } static FString GetShortName(const UPackage* Package); static FName GetShortFName(const FString& LongName) { return FName(*GetShortName(LongName)); }
	static bool DoesPackageExist(const FString& LongPackageName, FString* OutFilename = nullptr, bool InAllowTextFormats = true); static bool IsValidLongPackageName(FStringView InLongPackageName, bool bIncludeReadOnlyRoots = false, FText* OutReason = nullptr); static bool IsShortPackageName(FStringView n); static bool IsValidObjectPath(const FString& InObjectPath, FText* OutReason = nullptr);
	static FString LongPackageNameToFilename(const FString& InLongPackageName, const FString& InExtension = TEXT("")); static bool TryConvertLongPackageNameToFilename(const FString& InLongPackageName, FString& OutFilename, const FString& InExtension = TEXT("")); static FString FilenameToLongPackageName(const FString& InFilename); static bool TryConvertFilenameToLongPackageName(const FString& InFilename, FString& OutPackageName, FString* OutFailureReason = nullptr); static FString GetLongPackagePath(const FString& InLongPackageName); static FString GetLongPackageAssetName(const FString& InLongPackageName) { return GetShortName(InLongPackageName); }
	static const FString& GetAssetPackageExtension(); static const FString& GetMapPackageExtension(); static FString ObjectPathToPackageName(const FString& InObjectPath); static FString ObjectPathToObjectName(const FString& InObjectPath); static FString ExportTextPathToObjectPath(const FString& s);
};
