// Core: Templates/UnrealTemplate.h
#pragma once
#include "CoreTypes.h"
#include "Templates/UnrealTypeTraits.h"
template <typename T> std::remove_reference_t<T>&& MoveTemp(T&& Obj) {
	static_assert(std::is_lvalue_reference_v<T>, "MoveTemp called on an rvalue");
	static_assert(!std::is_same_v<std::remove_reference_t<T>&, const std::remove_reference_t<T>&>, "MoveTemp called on a const object");
	return (std::remove_reference_t<T>&&)Obj;
}
template <typename T> std::remove_reference_t<T>&& MoveTempIfPossible(T&& Obj) { return (std::remove_reference_t<T>&&)Obj; }
template <typename T> T CopyTemp(T& Val) { return const_cast<const T&>(Val); }
template <typename T> T CopyTemp(const T& Val) { return Val; }
template <typename T> T&& Forward(std::remove_reference_t<T>& Obj) { return (T&&)Obj; }
template <typename T> T&& Forward(std::remove_reference_t<T>&& Obj) { return (T&&)Obj; }
template <typename T> void Swap(T& A, T& B) { T Temp = MoveTemp(A); A = MoveTemp(B); B = MoveTemp(Temp); }
template <typename T> void Exchange(T& A, T& B) { Swap(A, B); }
template <typename T> const T& AsConst(T& Obj) { return Obj; }
template <typename T> void AsConst(const T&&) = delete;
template <typename T, SIZE_T N> char (&ArrayCountHelper(const T (&)[N]))[N + 1];
#define UE_ARRAY_COUNT(array) (sizeof(ArrayCountHelper(array)) - 1)
#define STRUCT_OFFSET(struc, member) __builtin_offsetof(struc, member)
class FNoncopyable { protected: FNoncopyable() {} ~FNoncopyable() {} private: FNoncopyable(const FNoncopyable&); FNoncopyable& operator=(const FNoncopyable&); };
template <typename RefType, typename AssignedType = RefType> struct TGuardValue : private FNoncopyable {
	[[nodiscard]] TGuardValue(RefType& ReferenceValue, const AssignedType& NewValue) : RefValue(ReferenceValue), OriginalValue(ReferenceValue) { RefValue = NewValue; }
	~TGuardValue() { RefValue = OriginalValue; }
	const AssignedType& operator*() const { return OriginalValue; }
	const AssignedType& GetOriginalValue() const { return OriginalValue; }
private: RefType& RefValue; AssignedType OriginalValue;
};
template <typename KeyType, typename ValueType> struct TKeyValuePair {
	TKeyValuePair(const KeyType& InKey, const ValueType& InValue) : Key(InKey), Value(InValue) {}
	explicit TKeyValuePair(const KeyType& InKey) : Key(InKey) {}
	TKeyValuePair() {}
	bool operator==(const TKeyValuePair& Other) const { return Key == Other.Key; }
	bool operator<(const TKeyValuePair& Other) const { return Key < Other.Key; }
	KeyType Key; ValueType Value;
};
// GetData and GetNum of everything that lies in one piece
template <typename T> auto GetData(T& Container) -> decltype(Container.GetData()) { return Container.GetData(); }
template <typename T> auto GetData(const T& Container) -> decltype(Container.GetData()) { return Container.GetData(); }
template <typename T, SIZE_T N> constexpr T* GetData(T (&Container)[N]) { return Container; }
template <typename T> constexpr const T* GetData(std::initializer_list<T> List) { return List.begin(); }
template <typename T> auto GetNum(const T& Container) -> decltype(Container.Num()) { return Container.Num(); }
template <typename T, SIZE_T N> constexpr SIZE_T GetNum(T (&)[N]) { return N; }
template <typename T> constexpr int32 GetNum(std::initializer_list<T> List) { return static_cast<int32>(List.size()); }
