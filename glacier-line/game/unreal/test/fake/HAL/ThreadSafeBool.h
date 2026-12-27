// Core: HAL/ThreadSafeBool.h
#pragma once
#include <atomic>
#include "CoreTypes.h"
class FThreadSafeBool { public: FThreadSafeBool(bool a = false) : V(a) {} operator bool() const { return V; } bool operator=(bool a) { V = a; return a; } bool AtomicSet(bool a) { return V.exchange(a); } private: std::atomic<bool> V; };
