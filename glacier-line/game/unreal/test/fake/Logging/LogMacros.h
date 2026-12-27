// Core: Logging/LogMacros.h
#pragma once
#include "Misc/VarArgs.h"
#include "Misc/AssertionMacros.h"
#include "Logging/LogVerbosity.h"
#include "Logging/LogCategory.h"
namespace fake { CORE_API void LogArgs(const FLogCategoryBase& C, ELogVerbosity::Type V, const char* File, int32 Line, const TCHAR* Format, const FArg* Args, int32 Num); template <typename... Types> void Log(const FLogCategoryBase& C, ELogVerbosity::Type V, const char* File, int32 Line, UE::Core::TCheckedFormatString<TCHAR, Types...> Format, Types... Args) { const FArg A[] = {FArg(Args)..., FArg()}; LogArgs(C, V, File, Line, Format.Format, A, static_cast<int32>(sizeof...(Types))); } }
#if NO_LOGGING
struct FNoLoggingCategory { static constexpr ELogVerbosity::Type CompileTimeVerbosity = ELogVerbosity::NoLogging; };
#define UE_LOG_ACTIVE(...) (0)
// nothing is written in a Shipping build, only Fatal stops the game: values that are only used here are unused then
#define UE_LOG(CategoryName, Verbosity, Format, ...) { if constexpr (ELogVerbosity::Verbosity == ELogVerbosity::Fatal) { LowLevelFatalError(Format, ##__VA_ARGS__); } }
#define UE_CLOG(Conditional, CategoryName, Verbosity, Format, ...) { if constexpr (ELogVerbosity::Verbosity == ELogVerbosity::Fatal) { if (Conditional) { LowLevelFatalError(Format, ##__VA_ARGS__); } } }
#define DECLARE_LOG_CATEGORY_EXTERN(CategoryName, DefaultVerbosity, CompileTimeVerbosity) extern FNoLoggingCategory CategoryName
#define DEFINE_LOG_CATEGORY(CategoryName, ...) FNoLoggingCategory CategoryName
#define DEFINE_LOG_CATEGORY_STATIC(...)
#define DECLARE_LOG_CATEGORY_CLASS(...)
#define DEFINE_LOG_CATEGORY_CLASS(...)
#else
// a block and not a statement, exactly as in the engine: "if (a) UE_LOG(...); else" does not compile there either
#define UE_LOG_ACTIVE(CategoryName, Verbosity) ((ELogVerbosity::Verbosity & ELogVerbosity::VerbosityMask) <= std::remove_reference_t<decltype(CategoryName)>::CompileTimeVerbosity && !CategoryName.IsSuppressed(ELogVerbosity::Verbosity))
#define UE_LOG(CategoryName, Verbosity, Format, ...) { static_assert(ELogVerbosity::Verbosity < ELogVerbosity::NumVerbosity && ELogVerbosity::Verbosity > 0, "Verbosity must be constant and in range."); if constexpr (ELogVerbosity::Verbosity <= std::remove_reference_t<decltype(CategoryName)>::CompileTimeVerbosity) { if (!CategoryName.IsSuppressed(ELogVerbosity::Verbosity)) fake::Log(CategoryName, ELogVerbosity::Verbosity, __FILE__, __LINE__, Format, ##__VA_ARGS__); } }
#define UE_CLOG(Conditional, CategoryName, Verbosity, Format, ...) { if (Conditional) { UE_LOG(CategoryName, Verbosity, Format, ##__VA_ARGS__); } }
#define DECLARE_LOG_CATEGORY_EXTERN(CategoryName, DefaultVerbosity, CompileTimeVerbosity) extern struct FLogCategory##CategoryName : public FLogCategory<ELogVerbosity::DefaultVerbosity, ELogVerbosity::CompileTimeVerbosity> { FORCEINLINE FLogCategory##CategoryName() : FLogCategory(TEXT(#CategoryName)) {} } CategoryName
#define DEFINE_LOG_CATEGORY(CategoryName) FLogCategory##CategoryName CategoryName
#define DEFINE_LOG_CATEGORY_STATIC(CategoryName, DefaultVerbosity, CompileTimeVerbosity) static struct FLogCategory##CategoryName : public FLogCategory<ELogVerbosity::DefaultVerbosity, ELogVerbosity::CompileTimeVerbosity> { FORCEINLINE FLogCategory##CategoryName() : FLogCategory(TEXT(#CategoryName)) {} } CategoryName
#define DECLARE_LOG_CATEGORY_CLASS(CategoryName, DefaultVerbosity, CompileTimeVerbosity) DEFINE_LOG_CATEGORY_STATIC(CategoryName, DefaultVerbosity, CompileTimeVerbosity)
#define DEFINE_LOG_CATEGORY_CLASS(Class, CategoryName) Class::FLogCategory##CategoryName Class::CategoryName
#endif
