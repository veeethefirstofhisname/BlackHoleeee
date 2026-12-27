// Core: Templates/Sorting.h
#pragma once
#include "Templates/Less.h"
#include "Templates/UnrealTemplate.h"
#include <algorithm>
// a field of pointers is sorted by what they point to: the predicate gets references, as in the engine
template <typename T, typename PREDICATE_CLASS> struct TDereferenceWrapper { const PREDICATE_CLASS& Predicate; explicit TDereferenceWrapper(const PREDICATE_CLASS& InPredicate) : Predicate(InPredicate) {} bool operator()(T& A, T& B) const { return Predicate(A, B); } bool operator()(const T& A, const T& B) const { return Predicate(A, B); } };
template <typename T, typename PREDICATE_CLASS> struct TDereferenceWrapper<T*, PREDICATE_CLASS> { const PREDICATE_CLASS& Predicate; explicit TDereferenceWrapper(const PREDICATE_CLASS& InPredicate) : Predicate(InPredicate) {} bool operator()(T* A, T* B) const { return Predicate(*A, *B); } };
template <class T, class PREDICATE_CLASS> void Sort(T* First, const int32 Num, const PREDICATE_CLASS& Predicate) { std::sort(First, First + Num, TDereferenceWrapper<T, PREDICATE_CLASS>(Predicate)); }
template <class T> void Sort(T* First, const int32 Num) { Sort(First, Num, TLess<std::remove_pointer_t<T>>()); }
template <class T, class PREDICATE_CLASS> void StableSort(T* First, const int32 Num, const PREDICATE_CLASS& Predicate) { std::stable_sort(First, First + Num, TDereferenceWrapper<T, PREDICATE_CLASS>(Predicate)); }
