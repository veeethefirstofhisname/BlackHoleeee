// Core: Async/ParallelFor.h
#pragma once
#include "Templates/Function.h"
#include "Misc/EnumClassFlags.h"
enum class EParallelForFlags { None, ForceSingleThread = 1, Unbalanced = 2, PumpRenderingThread = 4, BackgroundPriority = 8 }; ENUM_CLASS_FLAGS(EParallelForFlags)
namespace fake { CORE_API void Parallel(int32 Num, int32 Batch, bool bSingle, TFunctionRef<void(int32)> Body); }
inline void ParallelFor(int32 Num, TFunctionRef<void(int32)> Body, bool bForceSingleThread, bool = false) { fake::Parallel(Num, 1, bForceSingleThread, Body); }
inline void ParallelFor(int32 Num, TFunctionRef<void(int32)> Body, EParallelForFlags Flags = EParallelForFlags::None) { fake::Parallel(Num, 1, EnumHasAnyFlags(Flags, EParallelForFlags::ForceSingleThread), Body); }
template <typename FunctionType> void ParallelForTemplate(int32 Num, const FunctionType& Body, EParallelForFlags Flags = EParallelForFlags::None) { fake::Parallel(Num, 1, EnumHasAnyFlags(Flags, EParallelForFlags::ForceSingleThread), Body); }
template <typename FunctionType> void ParallelFor(const TCHAR*, int32 Num, int32 MinBatchSize, const FunctionType& Body, EParallelForFlags Flags = EParallelForFlags::None) { fake::Parallel(Num, MinBatchSize, EnumHasAnyFlags(Flags, EParallelForFlags::ForceSingleThread), Body); }
