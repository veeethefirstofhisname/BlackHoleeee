// Core: Logging/LogCategory.h
#pragma once
#include "CoreTypes.h"
#include "Logging/LogVerbosity.h"
#include "UObject/NameTypes.h"
struct FLogCategoryBase {
	CORE_API FLogCategoryBase(const FName& InCategoryName, ELogVerbosity::Type InDefaultVerbosity, ELogVerbosity::Type InCompileTimeVerbosity);
	bool IsSuppressed(ELogVerbosity::Type VerbosityLevel) const { return VerbosityLevel > Verbosity; } FName GetCategoryName() const { return CategoryName; } ELogVerbosity::Type GetVerbosity() const { return Verbosity; } void SetVerbosity(ELogVerbosity::Type V) { Verbosity = V; } ELogVerbosity::Type GetCompileTimeVerbosity() const { return CompileTime; }
private: ELogVerbosity::Type Verbosity, CompileTime; FName CategoryName;
};
template <ELogVerbosity::Type InDefaultVerbosity, ELogVerbosity::Type InCompileTimeVerbosity> struct FLogCategory : public FLogCategoryBase { static constexpr ELogVerbosity::Type CompileTimeVerbosity = InCompileTimeVerbosity; explicit FLogCategory(const FName& InCategoryName) : FLogCategoryBase(InCategoryName, InDefaultVerbosity, CompileTimeVerbosity) {} };
