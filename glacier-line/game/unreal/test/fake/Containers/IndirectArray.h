// Core: Containers/IndirectArray.h
#pragma once
#include "CoreTypes.h"
#include "Containers/Array.h"
/// an array that owns the things it points to
template <typename T, typename Allocator = FDefaultAllocator> class TIndirectArray { public: typedef T ElementType; TIndirectArray() = default; ~TIndirectArray() { Empty(); } TIndirectArray(const TIndirectArray&) = delete; TIndirectArray& operator=(const TIndirectArray&) = delete; int32 Num() const { return (int32)Array.Num(); } T& operator[](int32 i) { return *Array[i]; } const T& operator[](int32 i) const { return *Array[i]; } int32 Add(T* p) { return Array.Add(p); } void RemoveAt(int32 i) { delete Array[i]; Array.RemoveAt(i); } void Empty() { for (T* p : Array) delete p; Array.Empty(); } bool IsValidIndex(int32 i) const { return Array.IsValidIndex(i); } struct FIt { T* const* P; T& operator*() const { return **P; } FIt& operator++() { ++P; return *this; } bool operator!=(const FIt& o) const { return P != o.P; } }; FIt begin() const { return FIt{Array.GetData()}; } FIt end() const { return FIt{Array.GetData() + Array.Num()}; } private: TArray<T*, Allocator> Array; };
