// Core: Containers/BitArray.h
#pragma once
#include "Containers/Array.h"
template <typename Allocator = FDefaultAllocator> class TBitArray {
public:
	TBitArray() {}
	explicit TBitArray(bool bValue, int32 InNumBits) { Init(bValue, InNumBits); }
	void Init(bool bValue, int32 InNumBits) { B.Init(bValue, InNumBits); }
	int32 Add(const bool Value) { return B.Add(Value); }
	int32 Num() const { return B.Num(); }
	bool IsEmpty() const { return B.IsEmpty(); }
	void Empty(int32 n = 0) { B.Empty(n); }
	void Reset() { B.Reset(); }
	bool IsValidIndex(int32 i) const { return B.IsValidIndex(i); }
	bool& operator[](int32 i) { return B[i]; }          // the real one gives a small reference object
	bool operator[](int32 i) const { return B[i]; }
	int32 CountSetBits() const { int32 n = 0; for (const bool b : B) n += b; return n; }
	int32 Find(bool bValue) const { return B.Find(bValue); }
private: TArray<bool> B;
};
