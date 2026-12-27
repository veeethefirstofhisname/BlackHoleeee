// Core: Misc/ScopeLock.h
#pragma once
#include "HAL/CriticalSection.h"
template <typename MutexType> class TScopeLock { public: [[nodiscard]] TScopeLock(MutexType* InSynchObject) : P(InSynchObject) { P->Lock(); } ~TScopeLock() { Unlock(); } void Unlock() { if (P) { P->Unlock(); P = nullptr; } } private: TScopeLock(const TScopeLock&) = delete; TScopeLock& operator=(const TScopeLock&) = delete; MutexType* P; };
using FScopeLock = TScopeLock<FCriticalSection>;
