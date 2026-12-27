// Core: Containers/ArrayView.h
#pragma once
#include "Containers/Array.h"
template <typename InElementType, typename InSizeType> class TArrayView {
public:
	using ElementType = InElementType; using SizeType = InSizeType;
	TArrayView() : DataPtr(nullptr), ArrayNum(0) {}
	template <typename OtherRangeType, std::enable_if_t<!std::is_same_v<std::remove_cv_t<std::remove_reference_t<OtherRangeType>>, TArrayView> && std::is_convertible_v<std::remove_pointer_t<decltype(GetData(std::declval<OtherRangeType&>()))> (*)[], ElementType (*)[]>, int> = 0>
	TArrayView(OtherRangeType&& Other) : DataPtr(::GetData(Other)), ArrayNum(static_cast<SizeType>(::GetNum(Other))) {}
	template <typename OtherElementType, std::enable_if_t<std::is_convertible_v<OtherElementType (*)[], ElementType (*)[]>, int> = 0> TArrayView(OtherElementType* InData, SizeType InCount) : DataPtr(InData), ArrayNum(InCount) { check(ArrayNum >= 0); }
	template <typename E = ElementType, std::enable_if_t<std::is_const_v<E>, int> = 0> TArrayView(std::initializer_list<std::remove_const_t<E>> List) : DataPtr(List.begin()), ArrayNum(static_cast<SizeType>(List.size())) {}
	ElementType* GetData() const { return DataPtr; }
	static constexpr SIZE_T GetTypeSize() { return sizeof(ElementType); }
	void RangeCheck(SizeType Index) const { checkf((Index >= 0) & (Index < ArrayNum), TEXT("Array index out of bounds: %lld from an array of size %lld"), (int64)Index, (int64)ArrayNum); (void)Index; }
	bool IsValidIndex(SizeType Index) const { return Index >= 0 && Index < ArrayNum; }
	bool IsEmpty() const { return ArrayNum == 0; }
	SizeType Num() const { return ArrayNum; }
	SIZE_T NumBytes() const { return static_cast<SIZE_T>(ArrayNum) * sizeof(ElementType); }
	ElementType& operator[](SizeType Index) const { RangeCheck(Index); return DataPtr[Index]; }
	ElementType& Last(SizeType IndexFromTheEnd = 0) const { RangeCheck(ArrayNum - IndexFromTheEnd - 1); return DataPtr[ArrayNum - IndexFromTheEnd - 1]; }
	TArrayView Slice(SizeType Index, SizeType InNum) const { check(InNum > 0 && IsValidIndex(Index) && IsValidIndex(Index + InNum - 1)); return TArrayView(DataPtr + Index, InNum); }
	TArrayView Left(SizeType Count) const { return TArrayView(DataPtr, FakeClamp(Count)); }
	TArrayView LeftChop(SizeType Count) const { return TArrayView(DataPtr, FakeClamp(ArrayNum - Count)); }
	TArrayView Right(SizeType Count) const { const SizeType n = FakeClamp(Count); return TArrayView(DataPtr + ArrayNum - n, n); }
	TArrayView RightChop(SizeType Count) const { const SizeType n = FakeClamp(ArrayNum - Count); return TArrayView(DataPtr + ArrayNum - n, n); }
	TArrayView Mid(SizeType Index, SizeType Count = 0x7fffffff) const { const SizeType a = FakeClamp(Index), n = Count < ArrayNum - a ? (Count > 0 ? Count : 0) : ArrayNum - a; return TArrayView(DataPtr + a, n); }
	SizeType Find(const ElementType& Item) const { for (SizeType i = 0; i < ArrayNum; ++i) if (DataPtr[i] == Item) return i; return INDEX_NONE; }
	template <typename ComparisonType> bool Contains(const ComparisonType& Item) const { for (SizeType i = 0; i < ArrayNum; ++i) if (DataPtr[i] == Item) return true; return false; }
	template <typename Predicate> ElementType* FindByPredicate(Predicate Pred) const { for (SizeType i = 0; i < ArrayNum; ++i) if (Pred(DataPtr[i])) return DataPtr + i; return nullptr; }
	template <typename Predicate> SizeType IndexOfByPredicate(Predicate Pred) const { for (SizeType i = 0; i < ArrayNum; ++i) if (Pred(DataPtr[i])) return i; return INDEX_NONE; }
	ElementType* begin() const { return DataPtr; }
	ElementType* end() const { return DataPtr + ArrayNum; }
private:
	SizeType FakeClamp(SizeType n) const { return n < 0 ? 0 : (n > ArrayNum ? ArrayNum : n); }
	ElementType* DataPtr; SizeType ArrayNum;
};
template <typename T, typename A> auto MakeArrayView(TArray<T, A>& Other) { return TArrayView<T, typename A::SizeType>(Other); }
template <typename T, typename A> auto MakeArrayView(const TArray<T, A>& Other) { return TArrayView<const T, typename A::SizeType>(Other); }
template <typename T, SIZE_T N> auto MakeArrayView(T (&Other)[N]) { return TArrayView<T>(Other, static_cast<int32>(N)); }
template <typename ElementType> auto MakeArrayView(ElementType* Pointer, int32 Size) { return TArrayView<ElementType>(Pointer, Size); }
template <typename ElementType> auto MakeArrayView(std::initializer_list<ElementType> List) { return TArrayView<const ElementType>(List.begin(), static_cast<int32>(List.size())); }
template <typename T, typename A> auto MakeConstArrayView(const TArray<T, A>& Other) { return TArrayView<const T, typename A::SizeType>(Other); }
template <typename ElementType> auto MakeConstArrayView(const ElementType* Pointer, int32 Size) { return TArrayView<const ElementType>(Pointer, Size); }
