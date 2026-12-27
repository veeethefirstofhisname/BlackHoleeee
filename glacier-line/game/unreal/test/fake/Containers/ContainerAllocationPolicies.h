// Core: Containers/ContainerAllocationPolicies.h
#pragma once
#include "Containers/ContainersFwd.h"
template <int IndexSize> class TSizedDefaultAllocator { public: using SizeType = std::conditional_t<IndexSize == 32, int32, int64>; enum { FakeMost = 0 }; };
using FHeapAllocator = TSizedDefaultAllocator<32>;
template <uint32 NumInlineElements, typename SecondaryAllocator = FDefaultAllocator> class TInlineAllocator { public: using SizeType = int32; enum { FakeMost = 0 }; };
template <uint32 NumInlineElements> class TFixedAllocator { public: using SizeType = int32; enum { FakeMost = NumInlineElements }; };          // full is full: one more element stops the game
class FDefaultSetAllocator { public: using SizeType = int32; };
template <uint32 NumInlineElements> class TInlineSetAllocator { public: using SizeType = int32; };
