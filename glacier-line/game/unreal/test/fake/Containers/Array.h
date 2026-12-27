// Core: Containers/Array.h
#pragma once
#include "Containers/AllowShrinking.h"
#include "Containers/ContainerAllocationPolicies.h"
#include "HAL/UnrealMemory.h"
#include "Misc/AssertionMacros.h"
#include "Templates/Sorting.h"
#include <new>

/// notices when the field changes while a loop runs over it
template <typename ElementType, typename SizeType> struct TCheckedPointerIterator {
	explicit TCheckedPointerIterator(const SizeType& InNum, ElementType* InPtr) : Ptr(InPtr), CurrentNum(InNum), InitialNum(InNum) {}
	ElementType& operator*() const { return *Ptr; }
	ElementType* operator->() const { return Ptr; }
	TCheckedPointerIterator& operator++() { ++Ptr; return *this; }
	TCheckedPointerIterator& operator--() { --Ptr; return *this; }
	bool operator!=(const TCheckedPointerIterator& Rhs) const { if (CurrentNum != InitialNum) FDebug::FakeFailed("Ensure condition failed", "Array has changed during ranged-for iteration!", __FILE__, __LINE__, false); return Ptr != Rhs.Ptr; }
	bool operator==(const TCheckedPointerIterator& Rhs) const { return !(*this != Rhs); }
private: ElementType* Ptr; const SizeType& CurrentNum; SizeType InitialNum;
};

template <typename ContainerType, typename ElementType, typename SizeType> class TIndexedContainerIterator {
public:
	TIndexedContainerIterator(ContainerType& InContainer, SizeType StartIndex = 0) : Container(InContainer), Index(StartIndex) {}
	TIndexedContainerIterator& operator++() { ++Index; return *this; }
	TIndexedContainerIterator& operator--() { --Index; return *this; }
	ElementType& operator*() const { return Container[Index]; }
	ElementType* operator->() const { return &Container[Index]; }
	explicit operator bool() const { return Container.IsValidIndex(Index); }
	SizeType GetIndex() const { return Index; }
	void Reset() { Index = 0; }
	void RemoveCurrent() { Container.RemoveAt(Index); Index--; }
	void RemoveCurrentSwap() { Container.RemoveAtSwap(Index); Index--; }
private: ContainerType& Container; SizeType Index;
};

template <typename InElementType, typename InAllocatorType> class TArray {
	template <typename OtherInElementType, typename OtherAllocator> friend class TArray;
public:
	typedef typename InAllocatorType::SizeType SizeType;
	typedef InElementType ElementType;
	typedef InAllocatorType AllocatorType;
	typedef InAllocatorType Allocator;

	TArray() {}
	TArray(const ElementType* Ptr, SizeType Count) { check(Ptr != nullptr || Count == 0); FakeCopy(Ptr, Count); }
	TArray(std::initializer_list<InElementType> InitList) { FakeCopy(InitList.begin(), (SizeType)InitList.size()); }
	template <typename OtherElementType, typename OtherSizeType> explicit TArray(const TArrayView<OtherElementType, OtherSizeType>& Other) { Reserve((SizeType)Other.Num()); for (const auto& e : Other) Emplace(e); }
	template <typename OtherElementType, typename OtherAllocator, std::enable_if_t<!std::is_same_v<TArray<OtherElementType, OtherAllocator>, TArray> && std::is_constructible_v<ElementType, const OtherElementType&>, int> = 0>
	explicit TArray(const TArray<OtherElementType, OtherAllocator>& Other) { Reserve((SizeType)Other.Num()); for (SizeType i = 0; i < (SizeType)Other.Num(); ++i) Emplace(Other[(typename OtherAllocator::SizeType)i]); }
	TArray(const TArray& Other) { FakeCopy(Other.Data, Other.ArrayNum); }
	TArray(const TArray& Other, SizeType ExtraSlack) { Reserve(Other.ArrayNum + ExtraSlack); FakeCopy(Other.Data, Other.ArrayNum); }
	TArray(TArray&& Other) : Data(Other.Data), ArrayNum(Other.ArrayNum), ArrayMax(Other.ArrayMax) { Other.Data = nullptr; Other.ArrayNum = Other.ArrayMax = 0; }
	~TArray() { FakeFree(); }
	TArray& operator=(std::initializer_list<InElementType> InitList) { FakeClear(); FakeCopy(InitList.begin(), (SizeType)InitList.size()); return *this; }
	template <typename OtherAllocatorType, std::enable_if_t<!std::is_same_v<OtherAllocatorType, InAllocatorType>, int> = 0> TArray& operator=(const TArray<ElementType, OtherAllocatorType>& Other) { FakeClear(); FakeCopy(Other.GetData(), (SizeType)Other.Num()); return *this; }
	template <typename OtherElementType, typename OtherSizeType> TArray& operator=(const TArrayView<OtherElementType, OtherSizeType>& Other) { TArray Copy(Other); return *this = MoveTemp(Copy); }
	TArray& operator=(const TArray& Other) { if (this != &Other) { FakeClear(); FakeCopy(Other.Data, Other.ArrayNum); } return *this; }
	TArray& operator=(TArray&& Other) { if (this != &Other) { FakeFree(); Data = Other.Data; ArrayNum = Other.ArrayNum; ArrayMax = Other.ArrayMax; Other.Data = nullptr; Other.ArrayNum = Other.ArrayMax = 0; } return *this; }

	ElementType* GetData() { return Data; }
	const ElementType* GetData() const { return Data; }
	static constexpr uint32 GetTypeSize() { return sizeof(ElementType); }
	SIZE_T GetAllocatedSize() const { return (SIZE_T)ArrayMax * sizeof(ElementType); }
	SizeType GetSlack() const { return ArrayMax - ArrayNum; }
	void CheckAddress([[maybe_unused]] const ElementType* Addr) const { checkf(Addr < Data || Addr >= Data + ArrayMax, TEXT("Attempting to use a container element (%p) which already comes from the container being modified (%p, ArrayMax: %lld, ArrayNum: %lld, SizeofElement: %d)!"), (const void*)Addr, (const void*)Data, (int64)ArrayMax, (int64)ArrayNum, (int32)sizeof(ElementType)); }
	void RangeCheck(SizeType Index) const { checkf((Index >= 0) & (Index < ArrayNum), TEXT("Array index out of bounds: %lld into an array of size %lld"), (int64)Index, (int64)ArrayNum); (void)Index; }
	bool IsValidIndex(SizeType Index) const { return Index >= 0 && Index < ArrayNum; }
	bool IsEmpty() const { return ArrayNum == 0; }
	SizeType Num() const { return ArrayNum; }
	SIZE_T NumBytes() const { return (SIZE_T)ArrayNum * sizeof(ElementType); }
	SizeType Max() const { return ArrayMax; }
	ElementType& operator[](SizeType Index) { RangeCheck(Index); return Data[Index]; }
	const ElementType& operator[](SizeType Index) const { RangeCheck(Index); return Data[Index]; }
	ElementType Pop(EAllowShrinking AllowShrinking = EAllowShrinking::Default) { RangeCheck(0); ElementType Result = MoveTempIfPossible(Data[ArrayNum - 1]); RemoveAt(ArrayNum - 1, 1, AllowShrinking); return Result; }
	void Push(ElementType&& Item) { Add(MoveTempIfPossible(Item)); }
	void Push(const ElementType& Item) { Add(Item); }
	ElementType& Top() { return Last(); }
	const ElementType& Top() const { return Last(); }
	ElementType& Last(SizeType IndexFromTheEnd = 0) { RangeCheck(ArrayNum - IndexFromTheEnd - 1); return Data[ArrayNum - IndexFromTheEnd - 1]; }
	const ElementType& Last(SizeType IndexFromTheEnd = 0) const { RangeCheck(ArrayNum - IndexFromTheEnd - 1); return Data[ArrayNum - IndexFromTheEnd - 1]; }
	void Shrink() { if (ArrayMax != ArrayNum) FakeResize(ArrayNum); }
	bool Find(const ElementType& Item, SizeType& Index) const { Index = Find(Item); return Index != INDEX_NONE; }
	SizeType Find(const ElementType& Item) const { for (SizeType i = 0; i < ArrayNum; ++i) if (Data[i] == Item) return i; return INDEX_NONE; }
	bool FindLast(const ElementType& Item, SizeType& Index) const { Index = FindLast(Item); return Index != INDEX_NONE; }
	SizeType FindLast(const ElementType& Item) const { for (SizeType i = ArrayNum; i--;) if (Data[i] == Item) return i; return INDEX_NONE; }
	template <typename Predicate> SizeType FindLastByPredicate(Predicate Pred) const { for (SizeType i = ArrayNum; i--;) if (Pred(Data[i])) return i; return INDEX_NONE; }
	template <typename KeyType> SizeType IndexOfByKey(const KeyType& Key) const { for (SizeType i = 0; i < ArrayNum; ++i) if (Data[i] == Key) return i; return INDEX_NONE; }
	template <typename Predicate> SizeType IndexOfByPredicate(Predicate Pred) const { for (SizeType i = 0; i < ArrayNum; ++i) if (Pred(static_cast<const ElementType&>(Data[i]))) return i; return INDEX_NONE; }
	template <typename KeyType> const ElementType* FindByKey(const KeyType& Key) const { return const_cast<TArray*>(this)->FindByKey(Key); }
	template <typename KeyType> ElementType* FindByKey(const KeyType& Key) { for (SizeType i = 0; i < ArrayNum; ++i) if (Data[i] == Key) return Data + i; return nullptr; }
	template <typename Predicate> const ElementType* FindByPredicate(Predicate Pred) const { return const_cast<TArray*>(this)->FindByPredicate(Pred); }
	template <typename Predicate> ElementType* FindByPredicate(Predicate Pred) { for (SizeType i = 0; i < ArrayNum; ++i) if (Pred(static_cast<const ElementType&>(Data[i]))) return Data + i; return nullptr; }
	template <typename Predicate> TArray<ElementType> FilterByPredicate(Predicate Pred) const { TArray<ElementType> R; for (SizeType i = 0; i < ArrayNum; ++i) if (Pred(Data[i])) R.Add(Data[i]); return R; }
	template <typename ComparisonType> bool Contains(const ComparisonType& Item) const { for (SizeType i = 0; i < ArrayNum; ++i) if (Data[i] == Item) return true; return false; }
	template <typename Predicate> bool ContainsByPredicate(Predicate Pred) const { return FindByPredicate(Pred) != nullptr; }
	bool operator==(const TArray& OtherArray) const { if (ArrayNum != OtherArray.ArrayNum) return false; for (SizeType i = 0; i < ArrayNum; ++i) if (!(Data[i] == OtherArray.Data[i])) return false; return true; }

	SizeType AddUninitialized() { return AddUninitialized(1); }
	SizeType AddUninitialized(SizeType Count) { check(Count >= 0); const SizeType Old = ArrayNum; if (Old + Count > ArrayMax) FakeGrow(Old + Count); ArrayNum = Old + Count; return Old; }
	void InsertUninitialized(SizeType Index, SizeType Count = 1) { check(Count >= 0 && Index >= 0 && Index <= ArrayNum); const SizeType Old = AddUninitialized(Count); if (Count) for (SizeType i = Old; i-- > Index;) { ::new ((void*)(Data + i + Count)) ElementType(MoveTempIfPossible(Data[i])); Data[i].~ElementType(); } }
	void InsertZeroed(SizeType Index, SizeType Count = 1) { InsertUninitialized(Index, Count); FMemory::Memzero((void*)(Data + Index), (SIZE_T)Count * sizeof(ElementType)); }
	void InsertDefaulted(SizeType Index, SizeType Count = 1) { InsertUninitialized(Index, Count); for (SizeType i = 0; i < Count; ++i) ::new ((void*)(Data + Index + i)) ElementType(); }
	ElementType& InsertDefaulted_GetRef(SizeType Index) { InsertDefaulted(Index); return Data[Index]; }
	SizeType Insert(std::initializer_list<ElementType> InitList, const SizeType InIndex) { return Insert(InitList.begin(), (SizeType)InitList.size(), InIndex); }
	template <typename OtherAllocator> SizeType Insert(const TArray<ElementType, OtherAllocator>& Items, const SizeType InIndex) { check((const void*)this != (const void*)&Items); return Insert(Items.GetData(), (SizeType)Items.Num(), InIndex); }
	SizeType Insert(const ElementType* Ptr, SizeType Count, SizeType Index) { InsertUninitialized(Index, Count); for (SizeType i = 0; i < Count; ++i) ::new ((void*)(Data + Index + i)) ElementType(Ptr[i]); return Index; }
	SizeType Insert(ElementType&& Item, SizeType Index) { CheckAddress(&Item); InsertUninitialized(Index, 1); ::new ((void*)(Data + Index)) ElementType(MoveTempIfPossible(Item)); return Index; }
	SizeType Insert(const ElementType& Item, SizeType Index) { CheckAddress(&Item); InsertUninitialized(Index, 1); ::new ((void*)(Data + Index)) ElementType(Item); return Index; }
	void RemoveAt(SizeType Index, EAllowShrinking AllowShrinking = EAllowShrinking::Default) { RemoveAt(Index, 1, AllowShrinking); }
	template <typename CountType, std::enable_if_t<std::is_integral_v<CountType> && !std::is_same_v<CountType, bool>, int> = 0> void RemoveAt(SizeType Index, CountType NumToRemove, EAllowShrinking AllowShrinking = EAllowShrinking::Default) {
		const SizeType Count = (SizeType)NumToRemove; if (!Count) return; checkf((Count >= 0) & (Index >= 0) & (Index + Count <= ArrayNum), TEXT("Invalid range: %lld count %lld in an array of size %lld"), (int64)Index, (int64)Count, (int64)ArrayNum);
		for (SizeType i = Index; i + Count < ArrayNum; ++i) Data[i] = MoveTempIfPossible(Data[i + Count]); for (SizeType i = ArrayNum - Count; i < ArrayNum; ++i) Data[i].~ElementType(); ArrayNum -= Count; FakeShrink(AllowShrinking);
	}
	void RemoveAtSwap(SizeType Index, EAllowShrinking AllowShrinking = EAllowShrinking::Default) { RemoveAtSwap(Index, 1, AllowShrinking); }
	template <typename CountType, std::enable_if_t<std::is_integral_v<CountType> && !std::is_same_v<CountType, bool>, int> = 0> void RemoveAtSwap(SizeType Index, CountType NumToRemove, EAllowShrinking AllowShrinking = EAllowShrinking::Default) {
		const SizeType Count = (SizeType)NumToRemove; if (!Count) return; check((Count >= 0) & (Index >= 0) & (Index + Count <= ArrayNum)); const SizeType Behind = ArrayNum - (Index + Count), Move = Count < Behind ? Count : Behind;
		for (SizeType i = 0; i < Move; ++i) Data[Index + i] = MoveTempIfPossible(Data[ArrayNum - Move + i]); for (SizeType i = ArrayNum - Count; i < ArrayNum; ++i) Data[i].~ElementType(); ArrayNum -= Count; FakeShrink(AllowShrinking);
	}
	void Reset(SizeType NewSize = 0) { FakeClear(); if (NewSize > ArrayMax) FakeResize(NewSize); }
	void Empty(SizeType ExpectedUseSize = 0) { FakeClear(); if (ArrayMax != ExpectedUseSize) FakeResize(ExpectedUseSize); }
	void SetNum(SizeType NewNum, EAllowShrinking AllowShrinking = EAllowShrinking::Default) { if (NewNum > ArrayNum) AddDefaulted(NewNum - ArrayNum); else if (NewNum < ArrayNum) RemoveAt(NewNum, ArrayNum - NewNum, AllowShrinking); }
	void SetNumZeroed(SizeType NewNum, EAllowShrinking AllowShrinking = EAllowShrinking::Default) { if (NewNum > ArrayNum) AddZeroed(NewNum - ArrayNum); else if (NewNum < ArrayNum) RemoveAt(NewNum, ArrayNum - NewNum, AllowShrinking); }
	void SetNumUninitialized(SizeType NewNum, EAllowShrinking AllowShrinking = EAllowShrinking::Default) { if (NewNum > ArrayNum) AddUninitialized(NewNum - ArrayNum); else if (NewNum < ArrayNum) RemoveAt(NewNum, ArrayNum - NewNum, AllowShrinking); }
	void SetNumUnsafeInternal(SizeType NewNum) { ArrayNum = NewNum; }
	template <typename OtherElementType, typename OtherAllocator, std::enable_if_t<std::is_constructible_v<ElementType, const OtherElementType&>, int> = 0> void Append(const TArray<OtherElementType, OtherAllocator>& Source) { check((const void*)this != (const void*)&Source); FakeRoom((SizeType)Source.Num()); for (SizeType i = 0; i < (SizeType)Source.Num(); ++i) Emplace(Source.GetData()[i]); }
	template <typename OtherAllocator> void Append(TArray<ElementType, OtherAllocator>&& Source) { check((void*)this != (void*)&Source); FakeRoom((SizeType)Source.Num()); for (SizeType i = 0; i < (SizeType)Source.Num(); ++i) Emplace(MoveTempIfPossible(Source.GetData()[i])); Source.Reset(); }
	template <typename OtherElementType, typename OtherSizeType> void Append(const TArrayView<OtherElementType, OtherSizeType>& Source) { FakeRoom((SizeType)Source.Num()); for (const auto& e : Source) Emplace(e); }
	void Append(const ElementType* Ptr, SizeType Count) { check(Ptr != nullptr || Count == 0); const SizeType Pos = AddUninitialized(Count); for (SizeType i = 0; i < Count; ++i) ::new ((void*)(Data + Pos + i)) ElementType(Ptr[i]); }
	void Append(std::initializer_list<ElementType> InitList) { Append(InitList.begin(), (SizeType)InitList.size()); }
	TArray& operator+=(TArray&& Other) { Append(MoveTemp(Other)); return *this; }
	TArray& operator+=(const TArray& Other) { Append(Other); return *this; }
	TArray& operator+=(std::initializer_list<ElementType> InitList) { Append(InitList); return *this; }
	template <typename... ArgsType> SizeType Emplace(ArgsType&&... Args) { if constexpr (std::is_constructible_v<ElementType, ArgsType&&...> || sizeof...(ArgsType) == 0) { const SizeType i = AddUninitialized(1); ::new ((void*)(Data + i)) ElementType(static_cast<ArgsType&&>(Args)...); return i; } else { static_assert(std::is_constructible_v<ElementType, ArgsType&&...>, "Emplace: the element cannot be made from this"); return 0; } }
	template <typename... ArgsType> ElementType& Emplace_GetRef(ArgsType&&... Args) { const SizeType i = Emplace(static_cast<ArgsType&&>(Args)...); return Data[i]; }
	template <typename... ArgsType> void EmplaceAt(SizeType Index, ArgsType&&... Args) { InsertUninitialized(Index, 1); ::new ((void*)(Data + Index)) ElementType(static_cast<ArgsType&&>(Args)...); }
	SizeType Add(ElementType&& Item) { CheckAddress(&Item); return Emplace(MoveTempIfPossible(Item)); }
	SizeType Add(const ElementType& Item) { CheckAddress(&Item); return Emplace(Item); }
	ElementType& Add_GetRef(ElementType&& Item) { const SizeType i = Add(MoveTempIfPossible(Item)); return Data[i]; }
	ElementType& Add_GetRef(const ElementType& Item) { const SizeType i = Add(Item); return Data[i]; }
	SizeType AddZeroed(SizeType Count = 1) { const SizeType i = AddUninitialized(Count); FMemory::Memzero((void*)(Data + i), (SIZE_T)Count * sizeof(ElementType)); return i; }
	ElementType& AddZeroed_GetRef() { const SizeType i = AddZeroed(); return Data[i]; }
	SizeType AddDefaulted(SizeType Count = 1) { const SizeType k = AddUninitialized(Count); for (SizeType i = 0; i < Count; ++i) ::new ((void*)(Data + k + i)) ElementType(); return k; }
	ElementType& AddDefaulted_GetRef() { const SizeType i = AddDefaulted(); return Data[i]; }
	SizeType AddUnique(ElementType&& Item) { const SizeType i = Find(Item); return i != INDEX_NONE ? i : Add(MoveTempIfPossible(Item)); }
	SizeType AddUnique(const ElementType& Item) { const SizeType i = Find(Item); return i != INDEX_NONE ? i : Add(Item); }
	void Reserve(SizeType Number) { check(Number >= 0); if (Number > ArrayMax) FakeResize(Number); }
	void Init(const ElementType& Element, SizeType Number) { Empty(Number); for (SizeType i = 0; i < Number; ++i) Add(Element); }
	SizeType RemoveSingle(const ElementType& Item) { const SizeType i = Find(Item); if (i == INDEX_NONE) return 0; RemoveAt(i, 1, EAllowShrinking::No); return 1; }
	SizeType Remove(const ElementType& Item) { CheckAddress(&Item); return RemoveAll([&Item](const ElementType& Element) { return Element == Item; }); }
	template <class PREDICATE_CLASS> SizeType RemoveAll(const PREDICATE_CLASS& Predicate) { SizeType k = 0; const SizeType Old = ArrayNum; for (SizeType i = 0; i < Old; ++i) if (!Predicate(Data[i])) { if (k != i) Data[k] = MoveTempIfPossible(Data[i]); ++k; } for (SizeType i = k; i < Old; ++i) Data[i].~ElementType(); ArrayNum = k; return Old - k; }
	template <class PREDICATE_CLASS> SizeType RemoveAllSwap(const PREDICATE_CLASS& Predicate, EAllowShrinking AllowShrinking = EAllowShrinking::Default) { SizeType n = 0; for (SizeType i = 0; i < ArrayNum;) if (Predicate(Data[i])) { RemoveAtSwap(i, 1, AllowShrinking); ++n; } else ++i; return n; }
	SizeType RemoveSingleSwap(const ElementType& Item, EAllowShrinking AllowShrinking = EAllowShrinking::Default) { const SizeType i = Find(Item); if (i == INDEX_NONE) return 0; RemoveAtSwap(i, 1, AllowShrinking); return 1; }
	SizeType RemoveSwap(const ElementType& Item, EAllowShrinking AllowShrinking = EAllowShrinking::Default) { return RemoveAllSwap([&Item](const ElementType& Element) { return Element == Item; }, AllowShrinking); }
	void SwapMemory(SizeType FirstIndexToSwap, SizeType SecondIndexToSwap) { Swap(FirstIndexToSwap, SecondIndexToSwap); }
	void Swap(SizeType FirstIndexToSwap, SizeType SecondIndexToSwap) { RangeCheck(FirstIndexToSwap); RangeCheck(SecondIndexToSwap); if (FirstIndexToSwap != SecondIndexToSwap) ::Swap(Data[FirstIndexToSwap], Data[SecondIndexToSwap]); }
	typedef TIndexedContainerIterator<TArray, ElementType, SizeType> TIterator;
	typedef TIndexedContainerIterator<const TArray, const ElementType, SizeType> TConstIterator;
	TIterator CreateIterator() { return TIterator(*this); }
	TConstIterator CreateConstIterator() const { return TConstIterator(*this); }
#if !UE_BUILD_SHIPPING
	TCheckedPointerIterator<ElementType, SizeType> begin() { return TCheckedPointerIterator<ElementType, SizeType>(ArrayNum, Data); }
	TCheckedPointerIterator<const ElementType, SizeType> begin() const { return TCheckedPointerIterator<const ElementType, SizeType>(ArrayNum, Data); }
	TCheckedPointerIterator<ElementType, SizeType> end() { return TCheckedPointerIterator<ElementType, SizeType>(ArrayNum, Data + ArrayNum); }
	TCheckedPointerIterator<const ElementType, SizeType> end() const { return TCheckedPointerIterator<const ElementType, SizeType>(ArrayNum, Data + ArrayNum); }
#else
	ElementType* begin() { return Data; }
	const ElementType* begin() const { return Data; }
	ElementType* end() { return Data + ArrayNum; }
	const ElementType* end() const { return Data + ArrayNum; }
#endif
	void Sort() { ::Sort(Data, (int32)ArrayNum); }
	template <class PREDICATE_CLASS> void Sort(const PREDICATE_CLASS& Predicate) { ::Sort(Data, (int32)ArrayNum, Predicate); }
	void StableSort() { ::StableSort(Data, (int32)ArrayNum, TLess<std::remove_pointer_t<ElementType>>()); }
	template <class PREDICATE_CLASS> void StableSort(const PREDICATE_CLASS& Predicate) { ::StableSort(Data, (int32)ArrayNum, Predicate); }
	// the first element is the one that comes before all others
	template <class PREDICATE_CLASS> void Heapify(const PREDICATE_CLASS& Predicate) { std::make_heap(Data, Data + ArrayNum, FakeBehind(Predicate)); }
	void Heapify() { Heapify(TLess<ElementType>()); }
	template <class PREDICATE_CLASS> SizeType HeapPush(const ElementType& InItem, const PREDICATE_CLASS& Predicate) { Add(InItem); std::push_heap(Data, Data + ArrayNum, FakeBehind(Predicate)); return 0; }
	SizeType HeapPush(const ElementType& InItem) { return HeapPush(InItem, TLess<ElementType>()); }
	template <class PREDICATE_CLASS> void HeapPop(ElementType& OutItem, const PREDICATE_CLASS& Predicate, EAllowShrinking AllowShrinking = EAllowShrinking::Default) { RangeCheck(0); std::pop_heap(Data, Data + ArrayNum, FakeBehind(Predicate)); OutItem = MoveTempIfPossible(Data[ArrayNum - 1]); RemoveAt(ArrayNum - 1, 1, AllowShrinking); }
	void HeapPop(ElementType& OutItem, EAllowShrinking AllowShrinking = EAllowShrinking::Default) { HeapPop(OutItem, TLess<ElementType>(), AllowShrinking); }
	const ElementType& HeapTop() const { return (*this)[0]; }

private:
	ElementType* Data = nullptr; SizeType ArrayNum = 0, ArrayMax = 0;
	template <class P> static auto FakeBehind(const P& Predicate) { return [&Predicate](const ElementType& A, const ElementType& B) { return Predicate(B, A); }; }
	void FakeRoom(SizeType More) { if (ArrayNum + More > ArrayMax) FakeGrow(ArrayNum + More); }
	void FakeGrow(SizeType Need) { SizeType n = Need; if (ArrayMax || Need > 4) n = Need + 3 * Need / 8 + 16; else n = 4; FakeResize(n); }
	void FakeShrink(EAllowShrinking Allow) { if (Allow == EAllowShrinking::Yes && ArrayMax > 64 && 3 * ArrayNum < 2 * ArrayMax) FakeResize(ArrayNum); }
	void FakeResize(SizeType n) {
		if (InAllocatorType::FakeMost) { checkf(ArrayNum <= (SizeType)InAllocatorType::FakeMost, TEXT("TFixedAllocator is full: %lld"), (int64)ArrayNum); }
		if (n < ArrayNum) n = ArrayNum; ElementType* const p = n ? static_cast<ElementType*>(::operator new((SIZE_T)n * sizeof(ElementType), std::align_val_t(alignof(ElementType) > 16 ? alignof(ElementType) : 16))) : nullptr;
		if constexpr (std::is_trivially_copyable_v<ElementType>) { if (ArrayNum) std::memcpy((void*)p, (const void*)Data, (SIZE_T)ArrayNum * sizeof(ElementType)); } else for (SizeType i = 0; i < ArrayNum; ++i) { ::new ((void*)(p + i)) ElementType(MoveTempIfPossible(Data[i])); Data[i].~ElementType(); }
		FakeRelease(); Data = p; ArrayMax = n;
	}
	void FakeRelease() { if (Data) ::operator delete((void*)Data, std::align_val_t(alignof(ElementType) > 16 ? alignof(ElementType) : 16)); }
	void FakeClear() { if constexpr (!std::is_trivially_destructible_v<ElementType>) for (SizeType i = 0; i < ArrayNum; ++i) Data[i].~ElementType(); ArrayNum = 0; }
	void FakeFree() { FakeClear(); FakeRelease(); Data = nullptr; ArrayMax = 0; }
	void FakeCopy(const ElementType* Ptr, SizeType Count) { if (Count > ArrayMax) FakeResize(Count); if constexpr (std::is_trivially_copyable_v<ElementType>) { if (Count > 0) std::memcpy((void*)Data, (const void*)Ptr, (SIZE_T)Count * sizeof(ElementType)); } else for (SizeType i = 0; i < Count; ++i) ::new ((void*)(Data + i)) ElementType(Ptr[i]); ArrayNum = Count; }
};
template <typename E, typename A> uint32 GetTypeHash(const TArray<E, A>& R) { uint32 h = 0; for (const auto& v : R) h = HashCombine(h, GetTypeHash(v)); return h; }
