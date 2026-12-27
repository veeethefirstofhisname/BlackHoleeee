// Core: Containers/EnumAsByte.h
#pragma once
#include "CoreTypes.h"
#include "Templates/TypeHash.h"
/// an enum of the old kind (not enum class) in one byte
template <class TEnum> class TEnumAsByte { static_assert(!(std::is_enum_v<TEnum> && !std::is_convertible_v<TEnum, int>), "TEnumAsByte is not intended for use with enum classes - please derive your enum class from uint8 instead."); public: typedef TEnum EnumType; TEnumAsByte() = default; FORCEINLINE constexpr TEnumAsByte(TEnum InValue) : Value((uint8)InValue) {} explicit FORCEINLINE constexpr TEnumAsByte(int32 InValue) : Value((uint8)InValue) {} explicit FORCEINLINE constexpr TEnumAsByte(uint8 InValue) : Value(InValue) {} constexpr bool operator==(TEnum o) const { return (TEnum)Value == o; } constexpr bool operator==(TEnumAsByte o) const { return Value == o.Value; } constexpr operator TEnum() const { return (TEnum)Value; } constexpr TEnum GetValue() const { return (TEnum)Value; } constexpr uint8 GetIntValue() const { return Value; } friend uint32 GetTypeHash(TEnumAsByte e) { return GetTypeHash(e.Value); } private: uint8 Value; };
