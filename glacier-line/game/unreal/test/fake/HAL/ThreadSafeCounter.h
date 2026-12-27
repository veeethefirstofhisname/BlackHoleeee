// Core: HAL/ThreadSafeCounter.h
#pragma once
#include <atomic>
#include "CoreTypes.h"
class FThreadSafeCounter { public: typedef int32 IntegerType; FThreadSafeCounter() : V(0) {} FThreadSafeCounter(int32 a) : V(a) {} FThreadSafeCounter(const FThreadSafeCounter& O) : V(O.GetValue()) {} int32 Increment() { return ++V; } int32 Add(int32 a) { return V.fetch_add(a); } int32 Decrement() { return --V; } int32 Subtract(int32 a) { return V.fetch_sub(a); } int32 Set(int32 a) { return V.exchange(a); } int32 Reset() { return V.exchange(0); } int32 GetValue() const { return V; } private: std::atomic<int32> V; };
