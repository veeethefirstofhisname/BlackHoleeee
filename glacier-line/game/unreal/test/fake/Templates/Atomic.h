// Core: Templates/Atomic.h. std::atomic is what the engine asks for in new code
#pragma once
#include <atomic>
#include "CoreTypes.h"
enum class EMemoryOrder { Relaxed, SequentiallyConsistent };
template <typename T> class TAtomic { public: using ElementType = T; TAtomic() : V() {} constexpr TAtomic(T a) : V(a) {} TAtomic(const TAtomic&) = delete; TAtomic& operator=(const TAtomic&) = delete; operator T() const { return V.load(); } T operator=(T a) { V.store(a); return a; } T Load(EMemoryOrder = EMemoryOrder::SequentiallyConsistent) const { return V.load(); } void Store(T a, EMemoryOrder = EMemoryOrder::SequentiallyConsistent) { V.store(a); } T Exchange(T a) { return V.exchange(a); } bool CompareExchange(T& Expected, T a) { return V.compare_exchange_strong(Expected, a); } T IncrementExchange() { return V.fetch_add(1); } T DecrementExchange() { return V.fetch_sub(1); } T AddExchange(T a) { return V.fetch_add(a); } T SubExchange(T a) { return V.fetch_sub(a); } T operator++() { return V.fetch_add(1) + 1; } T operator++(int) { return V.fetch_add(1); } T operator--() { return V.fetch_sub(1) - 1; } T operator--(int) { return V.fetch_sub(1); } private: std::atomic<T> V; };
