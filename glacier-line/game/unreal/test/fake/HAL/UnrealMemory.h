// Core: HAL/UnrealMemory.h
#pragma once
#include "CoreTypes.h"
#include <cstdlib>
#include <cstring>
enum { DEFAULT_ALIGNMENT = 0 };
struct FMemory {
	static void* Memmove(void* Dest, const void* Src, SIZE_T Count) { return Count ? std::memmove(Dest, Src, Count) : Dest; }
	static int32 Memcmp(const void* Buf1, const void* Buf2, SIZE_T Count) { return Count ? std::memcmp(Buf1, Buf2, Count) : 0; }
	static void* Memset(void* Dest, uint8 Char, SIZE_T Count) { return Count ? std::memset(Dest, Char, Count) : Dest; }
	template <class T> static void Memset(T& Src, uint8 ValueToSet) { static_assert(!std::is_pointer_v<T>, "For pointers use the three parameters function"); Memset(&Src, ValueToSet, sizeof(T)); }
	static void* Memzero(void* Dest, SIZE_T Count) { return Memset(Dest, 0, Count); }
	template <class T> static void Memzero(T& Src) { static_assert(!std::is_pointer_v<T>, "For pointers use the two parameters function"); Memset(static_cast<void*>(&Src), 0, sizeof(T)); }
	static void* Memcpy(void* Dest, const void* Src, SIZE_T Count) { return Count ? std::memcpy(Dest, Src, Count) : Dest; }
	template <class T> static void Memcpy(T& Dest, const T& Src) { static_assert(!std::is_pointer_v<T>, "For pointers use the three parameters function"); Memcpy(&Dest, &Src, sizeof(T)); }
	static void Memswap(void* Ptr1, void* Ptr2, SIZE_T Size) { auto* a = static_cast<uint8*>(Ptr1); auto* b = static_cast<uint8*>(Ptr2); for (SIZE_T i = 0; i < Size; ++i) { const uint8 t = a[i]; a[i] = b[i]; b[i] = t; } }
	static void* Malloc(SIZE_T Count, uint32 = DEFAULT_ALIGNMENT) { return std::malloc(Count); }
	static void* MallocZeroed(SIZE_T Count, uint32 = DEFAULT_ALIGNMENT) { return std::calloc(Count, 1); }
	static void* Realloc(void* Original, SIZE_T Count, uint32 = DEFAULT_ALIGNMENT) { return std::realloc(Original, Count); }
	static void Free(void* Original) { std::free(Original); }
};
