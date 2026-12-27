// Core: Containers/ContainersFwd.h
#pragma once
#include "CoreTypes.h"
template <int IndexSize> class TSizedDefaultAllocator;
using FDefaultAllocator = TSizedDefaultAllocator<32>;
using FDefaultAllocator64 = TSizedDefaultAllocator<64>;
class FDefaultSetAllocator;
class FString;
template <typename T, typename Allocator = FDefaultAllocator> class TArray;
template <typename T> using TArray64 = TArray<T, FDefaultAllocator64>;
template <typename InElementType, typename InSizeType = int32> class TArrayView;
template <typename T, typename SizeType = int32> using TConstArrayView = TArrayView<const T, SizeType>;
template <typename ElementType, bool bInAllowDuplicateKeys = false> struct DefaultKeyFuncs;
template <typename KeyType, typename ValueType, bool bInAllowDuplicateKeys> struct TDefaultMapHashableKeyFuncs;
template <typename InElementType, typename KeyFuncs = DefaultKeyFuncs<InElementType>, typename Allocator = FDefaultSetAllocator> class TSet;
template <typename InKeyType, typename InValueType, typename SetAllocator = FDefaultSetAllocator, typename KeyFuncs = TDefaultMapHashableKeyFuncs<InKeyType, InValueType, false>> class TMap;
template <typename KeyType, typename ValueType, typename SetAllocator = FDefaultSetAllocator, typename KeyFuncs = TDefaultMapHashableKeyFuncs<KeyType, ValueType, true>> class TMultiMap;
