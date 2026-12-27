// Core: GenericPlatform/GenericPlatformFile.h
#pragma once
#include "Containers/UnrealString.h"
#include "Misc/DateTime.h"
#include "Templates/Function.h"
struct FFileStatData { FFileStatData() : CreationTime(FDateTime::MinValue()), AccessTime(FDateTime::MinValue()), ModificationTime(FDateTime::MinValue()), FileSize(-1), bIsDirectory(false), bIsReadOnly(false), bIsValid(false) {} FDateTime CreationTime, AccessTime, ModificationTime; int64 FileSize; bool bIsDirectory : 1; bool bIsReadOnly : 1; bool bIsValid : 1; };
class IFileHandle { public: virtual ~IFileHandle() {} virtual int64 Tell() = 0; virtual bool Seek(int64 NewPosition) = 0; virtual bool SeekFromEnd(int64 NewPositionRelativeToEnd = 0) = 0; virtual bool Read(uint8* Destination, int64 BytesToRead) = 0; virtual bool Write(const uint8* Source, int64 BytesToWrite) = 0; virtual bool Flush(const bool bFullFlush = false) = 0; virtual bool Truncate(int64 NewSize) = 0; virtual int64 Size() = 0; };
class IPlatformFile {
public:
	CORE_API static IPlatformFile& GetPlatformPhysical(); virtual ~IPlatformFile() {}
	class FDirectoryVisitor { public: virtual ~FDirectoryVisitor() {} virtual bool Visit(const TCHAR* FilenameOrDirectory, bool bIsDirectory) = 0; };
	typedef TFunctionRef<bool(const TCHAR*, bool)> FDirectoryVisitorFunc;
	virtual bool FileExists(const TCHAR* Filename) = 0; virtual int64 FileSize(const TCHAR* Filename) = 0; virtual bool DeleteFile(const TCHAR* Filename) = 0; virtual bool IsReadOnly(const TCHAR* Filename) = 0; virtual bool MoveFile(const TCHAR* To, const TCHAR* From) = 0; virtual FDateTime GetTimeStamp(const TCHAR* Filename) = 0;
	virtual IFileHandle* OpenRead(const TCHAR* Filename, bool bAllowWrite = false) = 0; virtual IFileHandle* OpenWrite(const TCHAR* Filename, bool bAppend = false, bool bAllowRead = false) = 0; virtual bool DirectoryExists(const TCHAR* Directory) = 0; virtual bool CreateDirectory(const TCHAR* Directory) = 0; virtual bool DeleteDirectory(const TCHAR* Directory) = 0; virtual bool CreateDirectoryTree(const TCHAR* Directory) = 0; virtual bool DeleteDirectoryRecursively(const TCHAR* Directory) = 0; virtual bool CopyFile(const TCHAR* To, const TCHAR* From) = 0;
	virtual bool IterateDirectory(const TCHAR* Directory, FDirectoryVisitor& Visitor) = 0; virtual bool IterateDirectory(const TCHAR* Directory, FDirectoryVisitorFunc Visitor) = 0; virtual bool IterateDirectoryRecursively(const TCHAR* Directory, FDirectoryVisitor& Visitor) = 0; virtual bool IterateDirectoryRecursively(const TCHAR* Directory, FDirectoryVisitorFunc Visitor) = 0; virtual void FindFiles(TArray<FString>& FoundFiles, const TCHAR* Directory, const TCHAR* FileExtension) = 0; virtual void FindFilesRecursively(TArray<FString>& FoundFiles, const TCHAR* Directory, const TCHAR* FileExtension) = 0;
};
