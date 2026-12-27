// CoreUObject: Serialization/BulkData.h
#pragma once
#include "CoreMinimal.h"
#include "Containers/Array.h"
enum EBulkDataLockFlags { LOCK_READ_ONLY = 1, LOCK_READ_WRITE = 2 }; class COREUOBJECT_API FBulkData { public: void* Lock(uint32 LockFlags) { (void)LockFlags; return Bytes.GetData(); } void Unlock() const {} void* Realloc(int64 InElementCount) { Bytes.SetNumZeroed((int32)InElementCount); return Bytes.GetData(); } int64 GetBulkDataSize() const { return Bytes.Num(); } private: TArray<uint8> Bytes; }; using FByteBulkData = FBulkData;
