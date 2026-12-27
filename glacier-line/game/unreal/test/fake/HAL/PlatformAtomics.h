// Core: HAL/PlatformAtomics.h
#pragma once
#include "CoreTypes.h"
struct FPlatformAtomics { static int32 InterlockedIncrement(volatile int32* V) { return __sync_add_and_fetch(V, 1); } static int32 InterlockedDecrement(volatile int32* V) { return __sync_sub_and_fetch(V, 1); } static int32 InterlockedAdd(volatile int32* V, int32 A) { return __sync_fetch_and_add(V, A); } static int32 InterlockedExchange(volatile int32* V, int32 E) { return __sync_lock_test_and_set(V, E); } static int32 InterlockedCompareExchange(volatile int32* D, int32 E, int32 C) { return __sync_val_compare_and_swap(D, C, E); } static int64 InterlockedIncrement(volatile int64* V) { return __sync_add_and_fetch(V, 1); } };
