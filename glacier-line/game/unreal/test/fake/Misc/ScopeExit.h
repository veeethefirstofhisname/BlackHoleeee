// Core: Misc/ScopeExit.h
#pragma once
#include "HAL/PreprocessorHelpers.h"
#include "Templates/UnrealTemplate.h"
namespace ScopeExitSupport { template <typename F> class TScopeGuard { public: explicit TScopeGuard(F&& f) : Fn(static_cast<F&&>(f)) {} ~TScopeGuard() { Fn(); } private: F Fn; }; struct FScopeGuardSyntaxSupport { template <typename F> TScopeGuard<F> operator+(F&& f) { return TScopeGuard<F>(static_cast<F&&>(f)); } }; }
#define ON_SCOPE_EXIT const auto PREPROCESSOR_JOIN(ScopeGuard_, __LINE__) = ::ScopeExitSupport::FScopeGuardSyntaxSupport() + [&]()
