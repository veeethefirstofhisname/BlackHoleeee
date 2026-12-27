// Core: Templates/Tuple.h
#pragma once
#include "Templates/UnrealTemplate.h"
#include "Templates/TypeHash.h"
#include <tuple>
template <typename... Types> struct TTuple : std::tuple<Types...> {
	using std::tuple<Types...>::tuple;
	template <uint32 Index> decltype(auto) Get() & { return std::get<Index>(static_cast<std::tuple<Types...>&>(*this)); }
	template <uint32 Index> decltype(auto) Get() const& { return std::get<Index>(static_cast<const std::tuple<Types...>&>(*this)); }
	template <uint32 Index> decltype(auto) Get() && { return std::get<Index>(static_cast<std::tuple<Types...>&&>(*this)); }
	bool operator==(const TTuple& B) const { return static_cast<const std::tuple<Types...>&>(*this) == static_cast<const std::tuple<Types...>&>(B); }
};
/// a pair: Key and Value have names
template <typename KeyType, typename ValueType> struct TTuple<KeyType, ValueType> {
	KeyType Key; ValueType Value;
	TTuple() : Key(), Value() {}
	template <typename K, typename V, std::enable_if_t<std::is_constructible_v<KeyType, K&&> && std::is_constructible_v<ValueType, V&&>, int> = 0> explicit(!(std::is_convertible_v<K&&, KeyType> && std::is_convertible_v<V&&, ValueType>)) TTuple(K&& InKey, V&& InValue) : Key(static_cast<K&&>(InKey)), Value(static_cast<V&&>(InValue)) {}
	template <typename K, typename V, std::enable_if_t<!(std::is_same_v<K, KeyType> && std::is_same_v<V, ValueType>) && std::is_constructible_v<KeyType, const K&> && std::is_constructible_v<ValueType, const V&>, int> = 0> TTuple(const TTuple<K, V>& Other) : Key(Other.Key), Value(Other.Value) {}
	template <uint32 Index> decltype(auto) Get() & { if constexpr (Index == 0) return (Key); else return (Value); }
	template <uint32 Index> decltype(auto) Get() const& { if constexpr (Index == 0) return (Key); else return (Value); }
	bool operator==(const TTuple& B) const { return Key == B.Key && Value == B.Value; }
	bool operator<(const TTuple& B) const { return Key < B.Key || (!(B.Key < Key) && Value < B.Value); }
};
template <typename KeyType, typename ValueType> using TPair = TTuple<KeyType, ValueType>;
template <typename K, typename V> uint32 GetTypeHash(const TTuple<K, V>& T) { return HashCombineFast(GetTypeHash(T.Key), GetTypeHash(T.Value)); }
template <typename... Types> TTuple<std::decay_t<Types>...> MakeTuple(Types&&... Args) { return TTuple<std::decay_t<Types>...>(static_cast<Types&&>(Args)...); }
