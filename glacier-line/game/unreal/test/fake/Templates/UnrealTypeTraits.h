// Core: Templates/UnrealTypeTraits.h
#pragma once
#include "CoreTypes.h"
template <bool Predicate, typename Result = void> class TEnableIf;
template <typename Result> class TEnableIf<true, Result> { public: using type = Result; using Type = Result; };
template <typename Result> class TEnableIf<false, Result> {};
template <typename T> struct TRemovePointer { typedef std::remove_pointer_t<T> Type; };
template <typename T> struct TRemoveReference { typedef std::remove_reference_t<T> Type; };
template <typename T> struct TRemoveConst { typedef std::remove_const_t<T> Type; };
template <typename T> struct TRemoveCV { typedef std::remove_cv_t<T> Type; };
template <typename T> struct TDecay { typedef std::decay_t<T> Type; };
template <typename T> struct TIsClass { enum { Value = std::is_class_v<T> }; };
template <typename T> struct TIsPointer { enum { Value = std::is_pointer_v<T> }; };
template <typename T> struct TIsArithmetic { enum { Value = std::is_arithmetic_v<T> }; };
template <typename T> struct TIsPODType { enum { Value = std::is_trivial_v<T> && std::is_standard_layout_v<T> }; };
template <typename DerivedType, typename BaseType> struct TIsDerivedFrom { static constexpr bool Value = std::is_base_of_v<BaseType, DerivedType>; static constexpr bool IsDerived = Value; };
template <typename T> struct TIdentity { typedef T Type; };
template <typename T> using TIdentity_T = typename TIdentity<T>::Type;
template <typename T> struct TCallTraits { typedef std::conditional_t<std::is_arithmetic_v<T> || std::is_pointer_v<T> || std::is_enum_v<T>, const T, const T&> ParamType; typedef const T& ConstReference; typedef T ValueType; };
#define TEMPLATE_REQUIRES(...) std::enable_if_t<(__VA_ARGS__), int> = 0
#define UE_REQUIRES(...) std::enable_if_t<(__VA_ARGS__), int> = 0
