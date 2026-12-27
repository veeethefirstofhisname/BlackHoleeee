// Core: Serialization/Archive.h
#pragma once
#include "Containers/Array.h"
#include "Containers/EnumAsByte.h"
#include "Containers/UnrealString.h"
#include "UObject/NameTypes.h"
/// reads or writes the same data with the same lines: Ar << Value
class FArchive {
public:
	virtual ~FArchive() {} virtual void Serialize(void* V, int64 Length) = 0; virtual int64 Tell() { return INDEX_NONE; } virtual int64 TotalSize() { return INDEX_NONE; } virtual bool AtEnd() { const int64 p = Tell(); return p != INDEX_NONE && p >= TotalSize(); } virtual void Seek(int64) {} virtual void Flush() {} virtual bool Close() { return !bError; } virtual FString GetArchiveName() const { return TEXT("FArchive"); } void ByteOrderSerialize(void* V, int64 Length) { Serialize(V, Length); }
	bool IsLoading() const { return bLoading; } bool IsSaving() const { return bSaving; } bool IsError() const { return bError; } bool GetError() const { return bError; } void SetError() { bError = true; } void ClearError() { bError = false; }
	friend FArchive& operator<<(FArchive& Ar, uint8& V) { Ar.Serialize(&V, 1); return Ar; } friend FArchive& operator<<(FArchive& Ar, int8& V) { Ar.Serialize(&V, 1); return Ar; } friend FArchive& operator<<(FArchive& Ar, uint16& V) { Ar.Serialize(&V, 2); return Ar; } friend FArchive& operator<<(FArchive& Ar, int16& V) { Ar.Serialize(&V, 2); return Ar; } friend FArchive& operator<<(FArchive& Ar, uint32& V) { Ar.Serialize(&V, 4); return Ar; } friend FArchive& operator<<(FArchive& Ar, int32& V) { Ar.Serialize(&V, 4); return Ar; } friend FArchive& operator<<(FArchive& Ar, uint64& V) { Ar.Serialize(&V, 8); return Ar; } friend FArchive& operator<<(FArchive& Ar, int64& V) { Ar.Serialize(&V, 8); return Ar; } friend FArchive& operator<<(FArchive& Ar, float& V) { Ar.Serialize(&V, 4); return Ar; } friend FArchive& operator<<(FArchive& Ar, double& V) { Ar.Serialize(&V, 8); return Ar; }
	friend FArchive& operator<<(FArchive& Ar, bool& V) { uint32 u = V; Ar << u; if (Ar.IsLoading()) V = u != 0; return Ar; }
	CORE_API friend FArchive& operator<<(FArchive& Ar, FString& V);
	template <typename T, typename A> friend FArchive& operator<<(FArchive& Ar, TArray<T, A>& V) { int32 n = V.Num(); Ar << n; if (Ar.IsLoading()) { if (n < 0 || (int64)n > Ar.TotalSize()) { Ar.SetError(); return Ar; } V.SetNum(n); } for (int32 i = 0; i < n; ++i) Ar << V[i]; return Ar; }
protected: bool bLoading = false, bSaving = false, bError = false; void SetIsLoading(bool b) { bLoading = b; } void SetIsSaving(bool b) { bSaving = b; }
};
