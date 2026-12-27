// Core: Serialization/MemoryReader.h
#pragma once
#include "Serialization/Archive.h"
class FMemoryReader final : public FArchive { public: explicit FMemoryReader(const TArray<uint8>& InBytes, bool = false) : Bytes(InBytes) { SetIsLoading(true); } virtual FString GetArchiveName() const override { return TEXT("FMemoryReader"); } virtual int64 TotalSize() override { return Bytes.Num(); } virtual int64 Tell() override { return Offset; } virtual void Seek(int64 p) override { Offset = p; } virtual void Serialize(void* Data, int64 Num) override { if (!Num || IsError()) return; if (Offset + Num <= Bytes.Num()) { FMemory::Memcpy(Data, Bytes.GetData() + Offset, (SIZE_T)Num); Offset += Num; } else SetError(); } private: const TArray<uint8>& Bytes; int64 Offset = 0; };
