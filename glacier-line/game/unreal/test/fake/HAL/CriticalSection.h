// Core: HAL/CriticalSection.h
#pragma once
#include <mutex>
#include <shared_mutex>
#include "CoreTypes.h"
class FCriticalSection { public: FCriticalSection() = default; FCriticalSection(const FCriticalSection&) = delete; FCriticalSection& operator=(const FCriticalSection&) = delete; void Lock() { M.lock(); } bool TryLock() { return M.try_lock(); } void Unlock() { M.unlock(); } private: std::recursive_mutex M; };
class FRWLock { public: FRWLock() = default; FRWLock(const FRWLock&) = delete; FRWLock& operator=(const FRWLock&) = delete; void ReadLock() { M.lock_shared(); } void WriteLock() { M.lock(); } bool TryReadLock() { return M.try_lock_shared(); } bool TryWriteLock() { return M.try_lock(); } void ReadUnlock() { M.unlock_shared(); } void WriteUnlock() { M.unlock(); } private: std::shared_mutex M; };
