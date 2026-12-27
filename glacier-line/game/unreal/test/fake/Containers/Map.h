// Core: Containers/Map.h
#pragma once
#include "Containers/Set.h"
template <typename KeyType, typename ValueType, bool bInAllowDuplicateKeys> struct TDefaultMapHashableKeyFuncs : BaseKeyFuncs<KeyType, TPair<KeyType, ValueType>, bInAllowDuplicateKeys> {
	static const KeyType& GetSetKey(const TPair<KeyType, ValueType>& Element) { return Element.Key; }
	static bool Matches(const KeyType& A, const KeyType& B) { return A == B; }
	static uint32 GetKeyHash(const KeyType& Key) { return GetTypeHash(Key); }
};
template <typename KeyType, typename ValueType, typename SetAllocator, typename KeyFuncs> class TMapBase {
public:
	typedef TPair<KeyType, ValueType> ElementType; typedef const KeyType& KeyConstPointerType;
	int32 Num() const { return Pairs.Num(); }
	int32 GetMaxIndex() const { return Pairs.GetMaxIndex(); }
	bool IsEmpty() const { return Pairs.IsEmpty(); }
	void Empty(int32 ExpectedNumElements = 0) { Pairs.Empty(ExpectedNumElements); }
	void Reset() { Pairs.Reset(); }
	void Shrink() { Pairs.Shrink(); }
	void Compact() { Pairs.Compact(); }
	void Reserve(int32 Number) { Pairs.Reserve(Number); }
	SIZE_T GetAllocatedSize() const { return Pairs.GetAllocatedSize(); }
	ValueType& Add(const KeyType& InKey, const ValueType& InValue) { return Emplace(InKey, InValue); }
	ValueType& Add(const KeyType& InKey, ValueType&& InValue) { return Emplace(InKey, MoveTempIfPossible(InValue)); }
	ValueType& Add(KeyType&& InKey, const ValueType& InValue) { return Emplace(MoveTempIfPossible(InKey), InValue); }
	ValueType& Add(KeyType&& InKey, ValueType&& InValue) { return Emplace(MoveTempIfPossible(InKey), MoveTempIfPossible(InValue)); }
	ValueType& Add(const KeyType& InKey) { return Emplace(InKey, ValueType()); }
	ValueType& Add(KeyType&& InKey) { return Emplace(MoveTempIfPossible(InKey), ValueType()); }
	template <typename InitKeyType, typename InitValueType> ValueType& Emplace(InitKeyType&& InKey, InitValueType&& InValue) { return Pairs[Pairs.Emplace(ElementType(static_cast<InitKeyType&&>(InKey), static_cast<InitValueType&&>(InValue)))].Value; }
	int32 Remove(const KeyType& InKey) { return Pairs.Remove(InKey); }
	const KeyType* FindKey(const ValueType& Value) const { for (const auto& p : Pairs) if (p.Value == Value) return &p.Key; return nullptr; }
	ValueType* Find(const KeyType& Key) { ElementType* p = Pairs.Find(Key); return p ? &p->Value : nullptr; }
	const ValueType* Find(const KeyType& Key) const { const ElementType* p = Pairs.Find(Key); return p ? &p->Value : nullptr; }
	ValueType& FindOrAdd(const KeyType& Key) { if (ValueType* v = Find(Key)) return *v; return Add(Key); }
	ValueType& FindOrAdd(KeyType&& Key) { if (ValueType* v = Find(Key)) return *v; return Add(MoveTempIfPossible(Key)); }
	ValueType& FindOrAdd(const KeyType& Key, const ValueType& Value) { if (ValueType* v = Find(Key)) return *v; return Add(Key, Value); }
	ValueType FindRef(const KeyType& Key) const { const ValueType* v = Find(Key); return v ? *v : ValueType(); }
	ValueType FindRef(const KeyType& Key, ValueType DefaultValue) const { const ValueType* v = Find(Key); return v ? *v : DefaultValue; }
	bool Contains(const KeyType& Key) const { return Pairs.Contains(Key); }
	template <typename Alloc> int32 GetKeys(TArray<KeyType, Alloc>& OutKeys) const { OutKeys.Reset(); TSet<KeyType> s; for (const auto& p : Pairs) { bool b = false; s.Add(p.Key, &b); if (!b) OutKeys.Add(p.Key); } return OutKeys.Num(); }
	int32 GetKeys(TSet<KeyType>& OutKeys) const { OutKeys.Reset(); for (const auto& p : Pairs) OutKeys.Add(p.Key); return OutKeys.Num(); }
	template <typename Alloc> void GenerateKeyArray(TArray<KeyType, Alloc>& OutArray) const { OutArray.Empty(Num()); for (const auto& p : Pairs) OutArray.Add(p.Key); }
	template <typename Alloc> void GenerateValueArray(TArray<ValueType, Alloc>& OutArray) const { OutArray.Empty(Num()); for (const auto& p : Pairs) OutArray.Add(p.Value); }
	using PairSet = TSet<ElementType, KeyFuncs, SetAllocator>;
	class TIterator : public PairSet::TIterator { public: TIterator(TMapBase& InMap) : PairSet::TIterator(InMap.Pairs) {} KeyType& Key() const { return (**this).Key; } ValueType& Value() const { return (**this).Value; } };
	class TConstIterator : public PairSet::TConstIterator { public: TConstIterator(const TMapBase& InMap) : PairSet::TConstIterator(InMap.Pairs) {} const KeyType& Key() const { return (**this).Key; } const ValueType& Value() const { return (**this).Value; } };
	TIterator CreateIterator() { return TIterator(*this); }
	TConstIterator CreateConstIterator() const { return TConstIterator(*this); }
	auto begin() { return Pairs.begin(); }
	auto begin() const { return Pairs.begin(); }
	auto end() { return Pairs.end(); }
	auto end() const { return Pairs.end(); }
protected: PairSet Pairs;
};
template <typename KeyType, typename ValueType, typename SetAllocator, typename KeyFuncs> class TMap : public TMapBase<KeyType, ValueType, SetAllocator, KeyFuncs> {
	typedef TMapBase<KeyType, ValueType, SetAllocator, KeyFuncs> Super;
public:
	TMap() = default; TMap(TMap&&) = default; TMap(const TMap&) = default; TMap& operator=(TMap&&) = default; TMap& operator=(const TMap&) = default;
	TMap(std::initializer_list<TPair<const KeyType, const ValueType>> InitList) { for (const auto& p : InitList) this->Add(p.Key, p.Value); }
	/// stops the game when the key is missing: std::map would add it, this one does not
	ValueType& operator[](const KeyType& Key) { return this->FindChecked(Key); }
	const ValueType& operator[](const KeyType& Key) const { return this->FindChecked(Key); }
	ValueType& FindChecked(const KeyType& Key) { ValueType* const v = this->Find(Key); check(v != nullptr); return *v; }
	const ValueType& FindChecked(const KeyType& Key) const { const ValueType* const v = this->Find(Key); check(v != nullptr); return *v; }
	bool RemoveAndCopyValue(const KeyType& Key, ValueType& OutRemovedValue) { ValueType* const v = this->Find(Key); if (!v) return false; OutRemovedValue = MoveTempIfPossible(*v); this->Remove(Key); return true; }
	ValueType FindAndRemoveChecked(const KeyType& Key) { ValueType* const v = this->Find(Key); check(v != nullptr); ValueType r = MoveTempIfPossible(*v); this->Remove(Key); return r; }
	void Append(const TMap& Other) { for (const auto& p : Other) this->Add(p.Key, p.Value); }
	TMap FilterByPredicate(auto Pred) const { TMap r; for (const auto& p : *this) if (Pred(p)) r.Add(p.Key, p.Value); return r; }
	template <typename PREDICATE_CLASS> void KeySort(const PREDICATE_CLASS& Predicate) { this->Pairs.Sort([&](const auto& A, const auto& B) { return Predicate(A.Key, B.Key); }); }
	template <typename PREDICATE_CLASS> void KeyStableSort(const PREDICATE_CLASS& Predicate) { this->Pairs.StableSort([&](const auto& A, const auto& B) { return Predicate(A.Key, B.Key); }); }
	template <typename PREDICATE_CLASS> void ValueSort(const PREDICATE_CLASS& Predicate) { this->Pairs.Sort([&](const auto& A, const auto& B) { return Predicate(A.Value, B.Value); }); }
	template <typename PREDICATE_CLASS> void ValueStableSort(const PREDICATE_CLASS& Predicate) { this->Pairs.StableSort([&](const auto& A, const auto& B) { return Predicate(A.Value, B.Value); }); }
};
template <typename KeyType, typename ValueType, typename SetAllocator, typename KeyFuncs> class TMultiMap : public TMapBase<KeyType, ValueType, SetAllocator, KeyFuncs> {
public:
	int32 Num() const { return this->Pairs.Num(); }
	int32 Num(const KeyType& Key) const { int32 n = 0; for (const auto& p : this->Pairs) n += KeyFuncs::Matches(p.Key, Key); return n; }
	template <typename Alloc> void MultiFind(const KeyType& InKey, TArray<ValueType, Alloc>& OutValues, bool = false) const { for (const auto& p : this->Pairs) if (KeyFuncs::Matches(p.Key, InKey)) OutValues.Add(p.Value); }
	ValueType& AddUnique(const KeyType& InKey, const ValueType& InValue) { for (auto& p : this->Pairs) if (KeyFuncs::Matches(p.Key, InKey) && p.Value == InValue) return p.Value; return this->Add(InKey, InValue); }
	int32 Remove(const KeyType& InKey) { return this->Pairs.Remove(InKey); }
	int32 Remove(const KeyType& InKey, const ValueType& InValue) { int32 n = 0; for (auto It = this->CreateIterator(); It; ++It) if (KeyFuncs::Matches(It.Key(), InKey) && It.Value() == InValue) { It.RemoveCurrent(); ++n; } return n; }
};
