// Core: Containers/StaticArray.h
#pragma once
#include "Containers/ArrayView.h"
template <typename InElementType, uint32 NumElements, uint32 Alignment = alignof(InElementType)> class alignas(Alignment) TStaticArray {
public:
	using ElementType = InElementType;
	TStaticArray() : Storage() {}
	template <typename... ArgTypes> explicit TStaticArray(EInPlace, ArgTypes&&... Args) { for (auto& e : Storage) e = InElementType(Args...); }
	InElementType& operator[](uint32 Index) { checkf(Index < NumElements, TEXT("Array index out of bounds: %d from an array of size %d"), Index, NumElements); return Storage[Index]; }
	const InElementType& operator[](uint32 Index) const { checkf(Index < NumElements, TEXT("Array index out of bounds: %d from an array of size %d"), Index, NumElements); return Storage[Index]; }
	static constexpr int32 Num() { return static_cast<int32>(NumElements); }
	InElementType* GetData() { return Storage; }
	const InElementType* GetData() const { return Storage; }
	InElementType* begin() { return Storage; }
	const InElementType* begin() const { return Storage; }
	InElementType* end() { return Storage + NumElements; }
	const InElementType* end() const { return Storage + NumElements; }
private: InElementType Storage[NumElements];
};
