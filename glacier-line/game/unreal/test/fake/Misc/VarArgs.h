// Core: Misc/VarArgs.h. What may stand in Printf, UE_LOG and checkf is tested while compiling, as the engine does it since 5.6
#pragma once
#include "CoreTypes.h"
namespace fake {
enum class EArg : uint8 { Int, Int64, Real, Wide, Narrow, Utf8, Pointer, Bad };
template <typename T> consteval EArg ArgKind() {
	using D = std::decay_t<T>;
	if constexpr (std::is_floating_point_v<D>) return EArg::Real;
	else if constexpr (std::is_integral_v<D> || std::is_enum_v<D>) return sizeof(D) == 8 ? EArg::Int64 : EArg::Int;
	else if constexpr (std::is_null_pointer_v<D>) return EArg::Pointer;
	else if constexpr (std::is_pointer_v<D>) { using P = std::remove_cv_t<std::remove_pointer_t<D>>; return std::is_same_v<P, TCHAR> ? EArg::Wide : std::is_same_v<P, ANSICHAR> ? EArg::Narrow : std::is_same_v<P, UTF8CHAR> ? EArg::Utf8 : EArg::Pointer; }
	else return EArg::Bad;
}
/// one argument on its way to the formatter
struct FArg {
	EArg Kind = EArg::Bad; bool bSigned = true; union { int64 I; double D; const void* P; };
	FArg() : I(0) {}
	template <typename T> FArg(T V) : Kind(ArgKind<T>()), I(0) { if constexpr (ArgKind<T>() == EArg::Real) D = (double)V; else if constexpr (std::is_pointer_v<T> || std::is_null_pointer_v<T>) P = (const void*)V; else { I = (int64)V; if constexpr (std::is_enum_v<T>) bSigned = std::is_signed_v<__underlying_type(T)>; else bSigned = std::is_signed_v<T>; } }
};
// these are only called while compiling, and that stops the compiler: the name is the message
void format_s_needs_a_TCHAR_pointer_put_a_star_before_the_FString(); void format_hs_needs_a_char_pointer(); void format_d_needs_a_whole_number_of_32_bit_use_lld_for_int64(); void format_lld_needs_a_whole_number_of_64_bit(); void format_f_needs_a_float_or_double();
void format_p_needs_a_pointer(); void format_has_more_marks_than_values(); void format_has_fewer_marks_than_values(); void format_mark_is_not_known(); void format_star_needs_an_int32(); void format_S_is_not_allowed_use_hs_or_ls(); void format_n_is_not_allowed();
template <typename CharType> consteval void CheckFormat(const CharType* F, const EArg* K, int32 Num) {
	int32 a = 0; const auto next = [&]() -> EArg { if (a >= Num) format_has_more_marks_than_values(); return K[a++]; };
	for (; *F; ++F) {
		if (*F != '%') continue; ++F; if (*F == '%') continue;
		while (*F == '-' || *F == '+' || *F == ' ' || *F == '#' || *F == '0') ++F;
		if (*F == '*') { if (next() != EArg::Int) format_star_needs_an_int32(); ++F; } else while (*F >= '0' && *F <= '9') ++F;
		if (*F == '.') { ++F; if (*F == '*') { if (next() != EArg::Int) format_star_needs_an_int32(); ++F; } else while (*F >= '0' && *F <= '9') ++F; }
		int32 l = 0, h = 0; bool z = false; while (*F == 'l') { ++l; ++F; } while (*F == 'h') { ++h; ++F; } if (*F == 'z') { z = true; ++F; }
		switch (*F) {
			case 'd': case 'i': case 'u': case 'x': case 'X': case 'o': { const EArg k = next(); if (l >= 2 || z) { if (k != EArg::Int64) format_lld_needs_a_whole_number_of_64_bit(); } else if (k != EArg::Int) format_d_needs_a_whole_number_of_32_bit_use_lld_for_int64(); break; }
			case 'c': if (next() != EArg::Int) format_d_needs_a_whole_number_of_32_bit_use_lld_for_int64(); break;
			case 'f': case 'F': case 'e': case 'E': case 'g': case 'G': case 'a': case 'A': if (next() != EArg::Real) format_f_needs_a_float_or_double(); break;
			case 's': { const EArg k = next(); if (h) { if (k != EArg::Narrow && k != EArg::Utf8) format_hs_needs_a_char_pointer(); } else if (k != EArg::Wide) format_s_needs_a_TCHAR_pointer_put_a_star_before_the_FString(); break; }
			case 'p': { const EArg k = next(); if (k == EArg::Int || k == EArg::Int64 || k == EArg::Real || k == EArg::Bad) format_p_needs_a_pointer(); break; }
			case 'S': format_S_is_not_allowed_use_hs_or_ls(); break;
			case 'n': format_n_is_not_allowed(); break;
			default: format_mark_is_not_known();
		}
	}
	if (a != Num) format_has_fewer_marks_than_values();
}
}
namespace UE::Core {
/// a format that has been compared with the types of its values. Only a text in the source can be one: TEXT("..."), never *FString
template <typename CharType, typename... Types> struct TCheckedFormatStringPrivate {
	const CharType* Format;
	template <SIZE_T N> consteval TCheckedFormatStringPrivate(const CharType (&InFormat)[N]) : Format(InFormat) {
		static_assert(((fake::ArgKind<Types>() != fake::EArg::Bad) && ...), "Invalid argument(s) passed to a format function: only numbers, enums and pointers. An FString needs a star: *Name, an FName needs *Name.ToString()");
		constexpr fake::EArg K[] = {fake::ArgKind<Types>()..., fake::EArg::Bad}; fake::CheckFormat(InFormat, K, static_cast<int32>(sizeof...(Types)));
	}
};
template <typename CharType, typename... Types> using TCheckedFormatString = TCheckedFormatStringPrivate<CharType, std::type_identity_t<Types>...>;
}
