// Core: Misc/AssertionMacros.h
#pragma once
#include "CoreTypes.h"
#include "Misc/VarArgs.h"
#include "Templates/UnrealTemplate.h"
// check is a macro for every file that comes after this one, also for the rules in core/: no function there may be called check, verify or ensure
struct CORE_API FDebug {
	static bool FakeFailed(const char* What, const char* Expr, const char* File, int32 Line, bool bFatal);          // always false. Fatal: prints and stops the program
	static bool FakeFailedArgs(const char* What, const char* Expr, const char* File, int32 Line, bool bFatal, const TCHAR* Format, const fake::FArg* Args, int32 Num);
	template <typename... Types> static bool FakeFailedf(const char* What, const char* Expr, const char* File, int32 Line, bool bFatal, UE::Core::TCheckedFormatString<TCHAR, Types...> Format, Types... Args) { const fake::FArg A[] = {fake::FArg(Args)..., fake::FArg()}; return FakeFailedArgs(What, Expr, File, Line, bFatal, Format.Format, A, static_cast<int32>(sizeof...(Types))); }
	static void DumpStackTraceToLog();
};
namespace UEAsserts_Private { template <typename T> bool GetMemberNameCheckedJunk(const T& V0); template <typename T> bool GetMemberNameCheckedJunk(const volatile T& V0); template <typename R, typename... Args> bool GetMemberNameCheckedJunk(R (*)(Args...)); }
#if DO_CHECK
#define checkCode(Code) do { Code; } while (false);
#define verify(expr) { if (UNLIKELY(!(expr))) { FDebug::FakeFailed("Assertion failed", #expr, __FILE__, __LINE__, true); } }
#define check(expr) { if (UNLIKELY(!(expr))) { FDebug::FakeFailed("Assertion failed", #expr, __FILE__, __LINE__, true); } }
#define verifyf(expr, format, ...) { if (UNLIKELY(!(expr))) { FDebug::FakeFailedf("Assertion failed", #expr, __FILE__, __LINE__, true, format, ##__VA_ARGS__); } }
#define checkf(expr, format, ...) { if (UNLIKELY(!(expr))) { FDebug::FakeFailedf("Assertion failed", #expr, __FILE__, __LINE__, true, format, ##__VA_ARGS__); } }
#define checkNoEntry() check(!"Enclosing block should never be called")
#define checkNoReentry() ((void)0)
#define checkNoRecursion() ((void)0)
#define unimplemented() check(!"Unimplemented function called")
#else
#define checkCode(...)
#define check(expr) { ((void)0); }
#define checkf(expr, format, ...) { ((void)0); }
#define checkNoEntry()
#define checkNoReentry()
#define checkNoRecursion()
#define verify(expr) { if (UNLIKELY(!(expr))) {} }
#define verifyf(expr, format, ...) { if (UNLIKELY(!(expr))) {} }
#define unimplemented() { ((void)0); }
#endif
#if DO_GUARD_SLOW
#define checkSlow(expr) check(expr)
#define checkfSlow(expr, format, ...) checkf(expr, format, ##__VA_ARGS__)
#define verifySlow(expr) check(expr)
#else
#define checkSlow(expr) { ((void)0); }
#define checkfSlow(expr, format, ...) { ((void)0); }
#define verifySlow(expr) { if (expr) {} }
#endif
#if DO_ENSURE
#define UE_ENSURE_IMPL(Always, InExpression) (LIKELY(!!(InExpression)) || [&]() -> bool { static bool bExecuted = false; if (!bExecuted || Always) { bExecuted = true; FDebug::FakeFailed("Ensure condition failed", #InExpression, __FILE__, __LINE__, false); } return false; }())
#define UE_ENSURE_IMPLF(Always, InExpression, InFormat, ...) (LIKELY(!!(InExpression)) || [&]() -> bool { static bool bExecuted = false; if (!bExecuted || Always) { bExecuted = true; FDebug::FakeFailedf("Ensure condition failed", #InExpression, __FILE__, __LINE__, false, InFormat, ##__VA_ARGS__); } return false; }())
#define ensure(InExpression) UE_ENSURE_IMPL(false, InExpression)
#define ensureMsgf(InExpression, InFormat, ...) UE_ENSURE_IMPLF(false, InExpression, InFormat, ##__VA_ARGS__)
#define ensureAlways(InExpression) UE_ENSURE_IMPL(true, InExpression)
#define ensureAlwaysMsgf(InExpression, InFormat, ...) UE_ENSURE_IMPLF(true, InExpression, InFormat, ##__VA_ARGS__)
#else
#define ensure(InExpression) (LIKELY(!!(InExpression)))
#define ensureMsgf(InExpression, InFormat, ...) (LIKELY(!!(InExpression)))
#define ensureAlways(InExpression) (LIKELY(!!(InExpression)))
#define ensureAlwaysMsgf(InExpression, InFormat, ...) (LIKELY(!!(InExpression)))
#endif
#define GET_MEMBER_NAME_STRING_CHECKED(ClassName, MemberName) ((void)sizeof(UEAsserts_Private::GetMemberNameCheckedJunk(((ClassName*)0)->MemberName)), TEXT(#MemberName))
#define GET_MEMBER_NAME_CHECKED(ClassName, MemberName) ((void)sizeof(UEAsserts_Private::GetMemberNameCheckedJunk(((ClassName*)0)->MemberName)), FName(TEXT(#MemberName)))
#define GET_FUNCTION_NAME_CHECKED(ClassName, FunctionName) ((void)sizeof(&ClassName::FunctionName), FName(TEXT(#FunctionName)))
#define LowLevelFatalError(Format, ...) { FDebug::FakeFailedf("Fatal error", "", __FILE__, __LINE__, true, Format, ##__VA_ARGS__); }
