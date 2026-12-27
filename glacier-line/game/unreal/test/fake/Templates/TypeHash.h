// Core: Templates/TypeHash.h
#pragma once
#include "CoreTypes.h"
#include <cstring>
constexpr uint32 HashCombine(uint32 A, uint32 C) {
	uint32 B = 0x9e3779b9; A += B; A -= B; A -= C; A ^= (C >> 13); B -= C; B -= A; B ^= (A << 8); C -= A; C -= B; C ^= (B >> 13); A -= B; A -= C; A ^= (C >> 12); B -= C; B -= A; B ^= (A << 16);
	C -= A; C -= B; C ^= (B >> 5); A -= B; A -= C; A ^= (C >> 3); B -= C; B -= A; B ^= (A << 10); C -= A; C -= B; C ^= (B >> 15); return C;
}
constexpr uint32 HashCombineFast(uint32 A, uint32 B) { return A ^ (B + 0x9e3779b9 + (A << 6) + (A >> 2)); }
inline uint32 PointerHash(const void* Key) { const UPTRINT PtrInt = reinterpret_cast<UPTRINT>(Key) >> 4; return static_cast<uint32>(PtrInt ^ (PtrInt >> 32)) * 0x9e3779b1u; }
inline uint32 PointerHash(const void* Key, uint32 C) { return HashCombine(PointerHash(Key), C); }
inline uint32 GetTypeHash(const uint8 A) { return A; }
inline uint32 GetTypeHash(const int8 A) { return static_cast<uint32>(A); }
inline uint32 GetTypeHash(const uint16 A) { return A; }
inline uint32 GetTypeHash(const int16 A) { return static_cast<uint32>(A); }
inline uint32 GetTypeHash(const int32 A) { return static_cast<uint32>(A); }
inline uint32 GetTypeHash(const uint32 A) { return A; }
inline uint32 GetTypeHash(const uint64 A) { return static_cast<uint32>(A) + (static_cast<uint32>(A >> 32) * 23); }
inline uint32 GetTypeHash(const int64 A) { return static_cast<uint32>(A) + (static_cast<uint32>(A >> 32) * 23); }
inline uint32 GetTypeHash(const unsigned long A) { return GetTypeHash(static_cast<uint64>(A)); }          // std::uint64_t is this type on Linux
inline uint32 GetTypeHash(const long A) { return GetTypeHash(static_cast<int64>(A)); }
inline uint32 GetTypeHash(float Value) { uint32 u; const float f = Value + 0.f; std::memcpy(&u, &f, 4); return u; }
inline uint32 GetTypeHash(double Value) { uint64 u; const double f = Value + 0.0; std::memcpy(&u, &f, 8); return GetTypeHash(u); }
inline uint32 GetTypeHash(const void* A) { return PointerHash(A); }
template <typename EnumType> std::enable_if_t<std::is_enum_v<EnumType>, uint32> GetTypeHash(EnumType E) { return GetTypeHash((__underlying_type(EnumType))E); }
template <typename T, std::enable_if_t<std::is_same_v<T, bool>, int> = 0> inline uint32 GetTypeHash(T Value) { return static_cast<uint32>(Value); }
template <typename T> uint32 GetTypeHashHelper(const T& V) { return GetTypeHash(V); }
