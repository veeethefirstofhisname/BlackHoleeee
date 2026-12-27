// Core: Containers/Set.h
#pragma once
#include "Containers/Array.h"
#include "Containers/ContainersFwd.h"
#include "Templates/TypeHash.h"
#include "Templates/Tuple.h"
class FSetElementId { public: FSetElementId() = default; bool IsValidId() const { return Index != INDEX_NONE; } int32 AsInteger() const { return Index; } static FSetElementId FromInteger(int32 Integer) { FSetElementId r; r.Index = Integer; return r; } bool operator==(const FSetElementId& B) const { return Index == B.Index; } private: int32 Index = INDEX_NONE; };
template <typename KeyType, typename ElementTypeIn, bool bInAllowDuplicateKeys = false> struct BaseKeyFuncs { typedef const KeyType& KeyInitType; typedef const ElementTypeIn& ElementInitType; typedef KeyType FakeKey; enum { bAllowDuplicateKeys = bInAllowDuplicateKeys }; };
template <typename ElementType, bool bInAllowDuplicateKeys> struct DefaultKeyFuncs : BaseKeyFuncs<ElementType, ElementType, bInAllowDuplicateKeys> {
	static const ElementType& GetSetKey(const ElementType& Element) { return Element; }
	static bool Matches(const ElementType& A, const ElementType& B) { return A == B; }
	static uint32 GetKeyHash(const ElementType& Key) { return GetTypeHash(Key); }
};
/// Elements stay where they are when others are removed, and holes are filled again: the order is the one of adding only as long as nothing is removed
template <typename InElementType, typename KeyFuncs, typename Allocator> class TSet {
	struct FSlot { alignas(InElementType) unsigned char Raw[sizeof(InElementType)]; int32 Next; int32 Hash; bool bUsed; InElementType& Get() { return *reinterpret_cast<InElementType*>(Raw); } const InElementType& Get() const { return *reinterpret_cast<const InElementType*>(Raw); } };
public:
	typedef InElementType ElementType; typedef KeyFuncs KeyFuncsType; typedef typename KeyFuncs::FakeKey FakeKey;
	TSet() {}
	TSet(const TSet& B) { FakeCopy(B); }
	TSet(TSet&& B) { FakeSwap(B); }
	explicit TSet(const TArray<ElementType>& InArray) { Append(InArray); }
	TSet(std::initializer_list<ElementType> InitList) { for (const auto& e : InitList) Add(e); }
	~TSet() { FakeFree(); }
	TSet& operator=(const TSet& B) { if (this != &B) { FakeFree(); FakeCopy(B); } return *this; }
	TSet& operator=(TSet&& B) { if (this != &B) { FakeFree(); FakeSwap(B); } return *this; }
	TSet& operator=(std::initializer_list<ElementType> InitList) { Empty(); for (const auto& e : InitList) Add(e); return *this; }
	void Empty(int32 ExpectedNumElements = 0) { FakeFree(); if (ExpectedNumElements) Reserve(ExpectedNumElements); }
	void Reset() { FakeFree(); }
	void Shrink() {}
	void Compact() { TSet n; for (const auto& e : *this) n.Add(e); *this = MoveTemp(n); }
	void Reserve(int32 Number) { if (Number > Room) FakeGrow(Number); }
	int32 Num() const { return Used; }
	int32 GetMaxIndex() const { return High; }
	bool IsEmpty() const { return Used == 0; }
	bool IsValidId(FSetElementId Id) const { return Id.AsInteger() >= 0 && Id.AsInteger() < High && Slots[Id.AsInteger()].bUsed; }
	ElementType& operator[](FSetElementId Id) { check(IsValidId(Id)); return Slots[Id.AsInteger()].Get(); }
	const ElementType& operator[](FSetElementId Id) const { check(IsValidId(Id)); return Slots[Id.AsInteger()].Get(); }
	SIZE_T GetAllocatedSize() const { return (SIZE_T)Room * (sizeof(FSlot) + 4); }
	FSetElementId Add(const ElementType& InElement, bool* bIsAlreadyInSetPtr = nullptr) { return Emplace(InElement, bIsAlreadyInSetPtr); }
	FSetElementId Add(ElementType&& InElement, bool* bIsAlreadyInSetPtr = nullptr) { return Emplace(MoveTempIfPossible(InElement), bIsAlreadyInSetPtr); }
	template <typename ArgsType> FSetElementId Emplace(ArgsType&& Args, bool* bIsAlreadyInSetPtr = nullptr) {
		ElementType n(static_cast<ArgsType&&>(Args)); const uint32 h = KeyFuncs::GetKeyHash(KeyFuncs::GetSetKey(n)); if (!KeyFuncs::bAllowDuplicateKeys) { const int32 i = FakeFind(h, KeyFuncs::GetSetKey(n)); if (i >= 0) { if (bIsAlreadyInSetPtr) *bIsAlreadyInSetPtr = true; Slots[i].Get().~ElementType(); ::new ((void*)Slots[i].Raw) ElementType(MoveTempIfPossible(n)); return FSetElementId::FromInteger(i); } }
		if (bIsAlreadyInSetPtr) *bIsAlreadyInSetPtr = false; return FSetElementId::FromInteger(FakePut(h, MoveTempIfPossible(n)));
	}
	template <typename OtherAllocator> void Append(const TArray<ElementType, OtherAllocator>& InElements) { for (const auto& e : InElements) Add(e); }
	void Append(const TSet& Other) { for (const auto& e : Other) Add(e); }
	void Remove(FSetElementId Id) { check(IsValidId(Id)); FakeDrop(Id.AsInteger()); }
	int32 Remove(const FakeKey& Key) { int32 n = 0; const uint32 h = KeyFuncs::GetKeyHash(Key); for (int32 i; (i = FakeFind(h, Key)) >= 0; ++n) { FakeDrop(i); if (!KeyFuncs::bAllowDuplicateKeys) return 1; } return n; }
	FSetElementId FindId(const FakeKey& Key) const { return FSetElementId::FromInteger(Used ? FakeFind(KeyFuncs::GetKeyHash(Key), Key) : INDEX_NONE); }
	ElementType* Find(const FakeKey& Key) { const FSetElementId i = FindId(Key); return i.IsValidId() ? &Slots[i.AsInteger()].Get() : nullptr; }
	const ElementType* Find(const FakeKey& Key) const { const FSetElementId i = FindId(Key); return i.IsValidId() ? &Slots[i.AsInteger()].Get() : nullptr; }
	ElementType& FindOrAdd(const ElementType& InElement, bool* bIsAlreadyInSetPtr = nullptr) { if (ElementType* e = Find(KeyFuncs::GetSetKey(InElement))) { if (bIsAlreadyInSetPtr) *bIsAlreadyInSetPtr = true; return *e; } return (*this)[Add(InElement, bIsAlreadyInSetPtr)]; }
	bool Contains(const FakeKey& Key) const { return FindId(Key).IsValidId(); }
	TSet Intersect(const TSet& Other) const { TSet r; for (const auto& e : *this) if (Other.Contains(KeyFuncs::GetSetKey(e))) r.Add(e); return r; }
	TSet Union(const TSet& Other) const { TSet r(*this); r.Append(Other); return r; }
	TSet Difference(const TSet& Other) const { TSet r; for (const auto& e : *this) if (!Other.Contains(KeyFuncs::GetSetKey(e))) r.Add(e); return r; }
	bool Includes(const TSet& Other) const { for (const auto& e : Other) if (!Contains(KeyFuncs::GetSetKey(e))) return false; return true; }
	TArray<ElementType> Array() const { TArray<ElementType> r; r.Reserve(Used); for (const auto& e : *this) r.Add(e); return r; }
	template <typename PREDICATE_CLASS> void Sort(const PREDICATE_CLASS& Predicate) { TArray<ElementType> a = Array(); a.Sort(Predicate); Empty(a.Num()); for (auto& e : a) Add(MoveTemp(e)); }
	template <typename PREDICATE_CLASS> void StableSort(const PREDICATE_CLASS& Predicate) { TArray<ElementType> a = Array(); a.StableSort(Predicate); Empty(a.Num()); for (auto& e : a) Add(MoveTemp(e)); }
	template <bool bConst> class TBaseIterator {
	public:
		using SetType = std::conditional_t<bConst, const TSet, TSet>; using ItElementType = std::conditional_t<bConst, const InElementType, InElementType>;
		TBaseIterator(SetType& InSet, int32 At) : Set(InSet), Index(At) { FakeSkip(); }
		TBaseIterator& operator++() { ++Index; FakeSkip(); return *this; }
		explicit operator bool() const { return Index < Set.High; }
		ItElementType& operator*() const { return Set.Slots[Index].Get(); }
		ItElementType* operator->() const { return &Set.Slots[Index].Get(); }
		FSetElementId GetId() const { return FSetElementId::FromInteger(Index); }
		bool operator==(const TBaseIterator& B) const { return Index == B.Index; }
		bool operator!=(const TBaseIterator& B) const { return Index != B.Index; }
	protected: void FakeSkip() { while (Index < Set.High && !Set.Slots[Index].bUsed) ++Index; } SetType& Set; int32 Index;
	};
	class TIterator : public TBaseIterator<false> { public: TIterator(TSet& InSet) : TBaseIterator<false>(InSet, 0) {} TIterator(TSet& InSet, int32 At) : TBaseIterator<false>(InSet, At) {} void RemoveCurrent() { this->Set.FakeDrop(this->Index); } };
	class TConstIterator : public TBaseIterator<true> { public: TConstIterator(const TSet& InSet) : TBaseIterator<true>(InSet, 0) {} };
	TIterator CreateIterator() { return TIterator(*this); }
	TConstIterator CreateConstIterator() const { return TConstIterator(*this); }
	TBaseIterator<false> begin() { return TBaseIterator<false>(*this, 0); }
	TBaseIterator<true> begin() const { return TBaseIterator<true>(*this, 0); }
	TBaseIterator<false> end() { return TBaseIterator<false>(*this, High); }
	TBaseIterator<true> end() const { return TBaseIterator<true>(*this, High); }
	int32 FakeFind(uint32 h, const FakeKey& Key) const { if (!Room) return INDEX_NONE; for (int32 i = Heads[h & (Room - 1)]; i >= 0; i = Slots[i].Next) if ((uint32)Slots[i].Hash == h && KeyFuncs::Matches(KeyFuncs::GetSetKey(Slots[i].Get()), Key)) return i; return INDEX_NONE; }
	template <typename V> int32 FakePut(uint32 h, V&& Value) {
		int32 i; if (Free >= 0) { i = Free; Free = Slots[i].Next; } else { if (High == Room) FakeGrow(Room ? Room * 2 : 4); i = High++; }
		FSlot& s = Slots[i]; ::new ((void*)s.Raw) InElementType(static_cast<V&&>(Value)); s.bUsed = true; s.Hash = (int32)h; s.Next = Heads[h & (Room - 1)]; Heads[h & (Room - 1)] = i; ++Used; return i;
	}
	void FakeDrop(int32 i) { FSlot& s = Slots[i]; int32* p = &Heads[(uint32)s.Hash & (Room - 1)]; while (*p != i) p = &Slots[*p].Next; *p = s.Next; s.Get().~InElementType(); s.bUsed = false; s.Next = Free; Free = i; if (!--Used) { High = 0; Free = -1; } }
private:
	FSlot* Slots = nullptr; int32* Heads = nullptr; int32 Room = 0, High = 0, Used = 0, Free = -1;
	void FakeGrow(int32 n) {
		int32 r = Room ? Room : 4; while (r < n) r *= 2; FSlot* const s = static_cast<FSlot*>(::operator new(sizeof(FSlot) * (SIZE_T)r, std::align_val_t(alignof(FSlot) > 16 ? alignof(FSlot) : 16))); int32* const t = new int32[(SIZE_T)r]; for (int32 i = 0; i < r; ++i) t[i] = -1;
		for (int32 i = 0; i < High; ++i) { FSlot& a = Slots[i]; s[i].bUsed = a.bUsed; s[i].Hash = a.Hash; s[i].Next = a.Next; if (a.bUsed) { ::new ((void*)s[i].Raw) InElementType(MoveTempIfPossible(a.Get())); a.Get().~InElementType(); s[i].Next = t[(uint32)a.Hash & (r - 1)]; t[(uint32)a.Hash & (r - 1)] = i; } }
		FakeRelease(); Slots = s; Heads = t; Room = r;
	}
	void FakeRelease() { if (Slots) ::operator delete((void*)Slots, std::align_val_t(alignof(FSlot) > 16 ? alignof(FSlot) : 16)); delete[] Heads; Slots = nullptr; Heads = nullptr; }
	void FakeFree() { for (int32 i = 0; i < High; ++i) if (Slots[i].bUsed) Slots[i].Get().~InElementType(); FakeRelease(); Room = High = Used = 0; Free = -1; }
	void FakeCopy(const TSet& B) { if (B.Used) { Reserve(B.Used); for (int32 i = 0; i < B.High; ++i) if (B.Slots[i].bUsed) FakePut((uint32)B.Slots[i].Hash, B.Slots[i].Get()); } }
	void FakeSwap(TSet& B) { std::swap(Slots, B.Slots); std::swap(Heads, B.Heads); std::swap(Room, B.Room); std::swap(High, B.High); std::swap(Used, B.Used); std::swap(Free, B.Free); }
};
