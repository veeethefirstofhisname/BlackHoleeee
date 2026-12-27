// Core: Templates/Invoke.h
#pragma once
#include "Templates/UnrealTemplate.h"
#include <functional>
template <typename FuncType, typename... ArgTypes> auto Invoke(FuncType&& Func, ArgTypes&&... Args) -> decltype(std::invoke(static_cast<FuncType&&>(Func), static_cast<ArgTypes&&>(Args)...)) { return std::invoke(static_cast<FuncType&&>(Func), static_cast<ArgTypes&&>(Args)...); }
