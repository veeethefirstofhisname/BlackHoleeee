// Core: HAL/FileManager.h
#pragma once
#include "Containers/UnrealString.h"
#include "Misc/DateTime.h"
#include "Serialization/Archive.h"
#include "GenericPlatform/GenericPlatformFile.h"
enum EFileWrite { FILEWRITE_None = 0, FILEWRITE_NoFail = 1, FILEWRITE_NoReplaceExisting = 2, FILEWRITE_EvenIfReadOnly = 4, FILEWRITE_Append = 8, FILEWRITE_AllowRead = 0x10, FILEWRITE_Silent = 0x20 };
enum EFileRead { FILEREAD_None = 0, FILEREAD_NoFail = 1, FILEREAD_Silent = 2, FILEREAD_AllowWrite = 4 };
enum ECopyResult { COPY_OK = 0, COPY_Fail = 1, COPY_Canceled = 2 };
class IFileManager {
public:
	CORE_API static IFileManager& Get(); virtual ~IFileManager() {}
	virtual FArchive* CreateFileReader(const TCHAR* Filename, uint32 ReadFlags = 0) = 0; virtual FArchive* CreateFileWriter(const TCHAR* Filename, uint32 WriteFlags = 0) = 0;
	virtual bool Delete(const TCHAR* Filename, bool RequireExists = 0, bool EvenReadOnly = 0, bool Quiet = 0) = 0; virtual bool IsReadOnly(const TCHAR* Filename) = 0;
	virtual uint32 Copy(const TCHAR* Dest, const TCHAR* Src, bool Replace = 1, bool EvenIfReadOnly = 0, bool Attributes = 0, struct FCopyProgress* Progress = nullptr, EFileRead ReadFlags = FILEREAD_None, EFileWrite WriteFlags = FILEWRITE_None) = 0; virtual bool Move(const TCHAR* Dest, const TCHAR* Src, bool Replace = 1, bool EvenIfReadOnly = 0, bool Attributes = 0, bool bDoNotRetryOrError = 0) = 0;
	virtual bool FileExists(const TCHAR* Filename) = 0; virtual bool DirectoryExists(const TCHAR* InDirectory) = 0; virtual bool MakeDirectory(const TCHAR* Path, bool Tree = 0) = 0; virtual bool DeleteDirectory(const TCHAR* Path, bool RequireExists = 0, bool Tree = 0) = 0;
	virtual void FindFiles(TArray<FString>& FileNames, const TCHAR* Filename, bool Files, bool Directories) = 0; virtual void FindFiles(TArray<FString>& FoundFiles, const TCHAR* Directory, const TCHAR* FileExtension = nullptr) = 0; virtual void FindFilesRecursive(TArray<FString>& FileNames, const TCHAR* StartDirectory, const TCHAR* Filename, bool Files, bool Directories, bool bClearFileNames = true) = 0;
	virtual FFileStatData GetStatData(const TCHAR* FilenameOrDirectory) = 0; virtual int64 FileSize(const TCHAR* Filename) = 0; virtual FDateTime GetTimeStamp(const TCHAR* Filename) = 0; virtual bool SetTimeStamp(const TCHAR* Filename, FDateTime Timestamp) = 0; virtual FString ConvertToAbsolutePathForExternalAppForRead(const TCHAR* Filename) = 0; virtual FString ConvertToAbsolutePathForExternalAppForWrite(const TCHAR* Filename) = 0; virtual FString ConvertToRelativePath(const TCHAR* Filename) = 0;
};
