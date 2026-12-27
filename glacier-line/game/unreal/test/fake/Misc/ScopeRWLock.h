// Core: Misc/ScopeRWLock.h
#pragma once
#include "HAL/CriticalSection.h"
class FReadScopeLock { public: [[nodiscard]] explicit FReadScopeLock(FRWLock& L) : R(L) { R.ReadLock(); } ~FReadScopeLock() { R.ReadUnlock(); } private: FReadScopeLock(const FReadScopeLock&) = delete; FRWLock& R; };
class FWriteScopeLock { public: [[nodiscard]] explicit FWriteScopeLock(FRWLock& L) : R(L) { R.WriteLock(); } ~FWriteScopeLock() { R.WriteUnlock(); } private: FWriteScopeLock(const FWriteScopeLock&) = delete; FRWLock& R; };
