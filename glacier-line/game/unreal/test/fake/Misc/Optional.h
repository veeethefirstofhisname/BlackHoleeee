// Core: Misc/Optional.h
#pragma once
#include "Templates/UnrealTemplate.h"
#include "Misc/AssertionMacros.h"
#include <optional>
struct FNullOpt { explicit constexpr FNullOpt(int) {} };
inline constexpr FNullOpt NullOpt{0};
template <typename OptionalType> struct TOptional {
	using ElementType = OptionalType;
	TOptional() {}
	TOptional(FNullOpt) {}
	TOptional(const OptionalType& InValue) : V(InValue) {}
	TOptional(OptionalType&& InValue) : V(MoveTempIfPossible(InValue)) {}
	template <typename... ArgTypes> explicit TOptional(EInPlace, ArgTypes&&... Args) : V(std::in_place, static_cast<ArgTypes&&>(Args)...) {}
	TOptional& operator=(const OptionalType& InValue) { V = InValue; return *this; }
	TOptional& operator=(OptionalType&& InValue) { V = MoveTempIfPossible(InValue); return *this; }
	TOptional& operator=(FNullOpt) { V.reset(); return *this; }
	void Reset() { V.reset(); }
	template <typename... ArgsType> OptionalType& Emplace(ArgsType&&... Args) { return V.emplace(static_cast<ArgsType&&>(Args)...); }
	bool operator==(const TOptional& B) const { return V == B.V; }
	bool IsSet() const { return V.has_value(); }
	explicit operator bool() const { return V.has_value(); }
	OptionalType& GetValue() { checkf(IsSet(), TEXT("It is an error to call GetValue() on an unset TOptional. Please either check IsSet() or use Get(DefaultValue) instead.")); return *V; }
	const OptionalType& GetValue() const { checkf(IsSet(), TEXT("It is an error to call GetValue() on an unset TOptional. Please either check IsSet() or use Get(DefaultValue) instead.")); return *V; }
	OptionalType* operator->() { return &GetValue(); }
	const OptionalType* operator->() const { return &GetValue(); }
	OptionalType& operator*() { return GetValue(); }
	const OptionalType& operator*() const { return GetValue(); }
	const OptionalType& Get(const OptionalType& DefaultValue) const { return IsSet() ? *V : DefaultValue; }
	OptionalType* GetPtrOrNull() { return IsSet() ? &*V : nullptr; }
	const OptionalType* GetPtrOrNull() const { return IsSet() ? &*V : nullptr; }
private: std::optional<OptionalType> V;
};
