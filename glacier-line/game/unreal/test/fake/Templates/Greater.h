// Core: Templates/Greater.h
#pragma once
#include "CoreTypes.h"
template <typename T = void> struct TGreater { bool operator()(const T& A, const T& B) const { return B < A; } };
template <> struct TGreater<void> { template <typename T, typename U> bool operator()(const T& A, const U& B) const { return B < A; } };
