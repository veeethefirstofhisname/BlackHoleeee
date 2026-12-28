// Core: HAL/Platform.h
#pragma once
#include <cstddef>
#include <cstdint>
#include <initializer_list>
#include <type_traits>
#include <utility>

#ifndef PLATFORM_WINDOWS          // build.sh reads the code for Windows too: KIND=windows
#define PLATFORM_WINDOWS 0
#endif
#define PLATFORM_LINUX (!PLATFORM_WINDOWS)
#define PLATFORM_UNIX (!PLATFORM_WINDOWS)
#define PLATFORM_MAC 0
#define PLATFORM_APPLE 0
#define PLATFORM_IOS 0
#define PLATFORM_ANDROID 0
#define PLATFORM_DESKTOP 1
#define PLATFORM_64BITS 1
#define PLATFORM_LITTLE_ENDIAN 1
#define PLATFORM_TCHAR_IS_UTF8CHAR 0
#define PLATFORM_CPU_X86_FAMILY 1

typedef unsigned char uint8;
typedef unsigned short int uint16;
typedef unsigned int uint32;
typedef unsigned long long uint64;
typedef signed char int8;
typedef signed short int int16;
typedef signed int int32;
typedef signed long long int64;
typedef char ANSICHAR;
typedef char16_t WIDECHAR;          // wchar_t on Windows, but there it is 16 bit wide as well
typedef char8_t UTF8CHAR;
typedef char16_t UCS2CHAR;
typedef char16_t UTF16CHAR;
typedef char32_t UTF32CHAR;
typedef WIDECHAR TCHAR;
typedef std::uintptr_t UPTRINT;
typedef std::intptr_t PTRINT;
typedef std::size_t SIZE_T;
typedef std::ptrdiff_t SSIZE_T;
typedef decltype(nullptr) TYPE_OF_NULLPTR;

#define FORCEINLINE inline
#define FORCENOINLINE __attribute__((noinline))
#define UE_FORCEINLINE_HINT inline
#define FORCEINLINE_DEBUGGABLE inline
#define RESTRICT __restrict
#define VARARGS
#define CDECL
#define STDCALL
#define LIKELY(x) __builtin_expect(!!(x), 1)
#define UNLIKELY(x) __builtin_expect(!!(x), 0)
#define UE_ASSUME(x) do { if (!(x)) __builtin_unreachable(); } while (false)
#define DLLEXPORT __attribute__((visibility("default")))
#define DLLIMPORT __attribute__((visibility("default")))
#define ALIGNOF(T) alignof(T)
#define PLATFORM_BREAK() __builtin_trap()
#define UE_DEBUG_BREAK() ((void)0)
#define PLATFORM_CODE_SECTION(Name)
#define LINE_TERMINATOR TEXT("\n")
#define LINE_TERMINATOR_ANSI "\n"
#define PLATFORM_CACHE_LINE_SIZE 64
#define TYPENAME_OUTSIDE_TEMPLATE typename

#define TEXT_PASTE(x) u ## x
#define TEXT(x) TEXT_PASTE(x)
#define UTF8TEXT_PASTE(x) u8 ## x
#define UTF8TEXT(x) UTF8TEXT_PASTE(x)
#define UTF16TEXT_PASTE(x) u ## x
#define UTF16TEXT(x) UTF16TEXT_PASTE(x)

// every module of the engine is one library here, so all its classes and functions can be seen from outside
#define CORE_API DLLIMPORT
#define COREUOBJECT_API DLLIMPORT
#define ENGINE_API DLLIMPORT
#define INPUTCORE_API DLLIMPORT
#define APPLICATIONCORE_API DLLIMPORT
#define SLATECORE_API DLLIMPORT
#define SLATE_API DLLIMPORT
#define RHI_API DLLIMPORT
#define RENDERCORE_API DLLIMPORT
#define PHYSICSCORE_API DLLIMPORT
#define MESHDESCRIPTION_API DLLIMPORT
#define STATICMESHDESCRIPTION_API DLLIMPORT
#define ASSETREGISTRY_API DLLIMPORT
#define ASSETTOOLS_API DLLIMPORT
#define UNREALED_API DLLIMPORT
#define NETCORE_API DLLIMPORT
#define PROJECTS_API DLLIMPORT
#define SOCKETS_API DLLIMPORT
#define MESHUTILITIES_API DLLIMPORT
#define DEVELOPERSETTINGS_API DLLIMPORT
