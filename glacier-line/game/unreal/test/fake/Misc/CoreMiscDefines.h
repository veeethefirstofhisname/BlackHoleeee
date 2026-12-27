// Core: Misc/CoreMiscDefines.h
#pragma once
#include "HAL/Platform.h"
#include "HAL/PreprocessorHelpers.h"
enum { INDEX_NONE = -1 };
enum { UNICODE_BOM = 0xfeff };
enum EForceInit { ForceInit, ForceInitToZero };
enum ENoInit { NoInit };
enum EInPlace { InPlace };
enum EConstEval { ConstEval };
#define ANONYMOUS_VARIABLE(Name) UE_JOIN(Name, __LINE__)
#define UE_DEPRECATED(Version, Message) [[deprecated(Message " Please update your code to the new API before upgrading to the next release, otherwise your project will no longer compile.")]]
#define PRAGMA_DISABLE_DEPRECATION_WARNINGS _Pragma("GCC diagnostic push") _Pragma("GCC diagnostic ignored \"-Wdeprecated-declarations\"")
#define PRAGMA_ENABLE_DEPRECATION_WARNINGS _Pragma("GCC diagnostic pop")
#define THIRD_PARTY_INCLUDES_START _Pragma("GCC diagnostic push") _Pragma("GCC diagnostic ignored \"-Wmisleading-indentation\"")
#define THIRD_PARTY_INCLUDES_END _Pragma("GCC diagnostic pop")
#define UE_NODISCARD [[nodiscard]]
#define UE_NODISCARD_CTOR [[nodiscard]]
#define UE_NORETURN [[noreturn]]
#define UE_LIFETIMEBOUND
#define UE_INTERNAL
#define UE_EXPERIMENTAL(Version, Message)
#define UE_PUSH_MACRO(name) _Pragma(UE_STRINGIZE(push_macro(name)))
#define UE_POP_MACRO(name) _Pragma(UE_STRINGIZE(pop_macro(name)))
#define UE_NONCOPYABLE(TypeName) TypeName(TypeName&&) = delete; TypeName(const TypeName&) = delete; TypeName& operator=(const TypeName&) = delete; TypeName& operator=(TypeName&&) = delete;
#define UE_DISABLE_OPTIMIZATION
#define UE_ENABLE_OPTIMIZATION
// THIRD_PARTY_INCLUDES_START on the PC only turns warnings off as well: macros like check stay alive inside of it
#define PURE_VIRTUAL(func, ...) { LowLevelFatalError(TEXT("Pure virtual not implemented (%s)"), TEXT(#func)); __VA_ARGS__ }
