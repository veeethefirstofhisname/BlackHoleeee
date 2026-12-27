// Core: Templates/Function.h
#pragma once
#include "Templates/UnrealTemplate.h"
#include "Misc/AssertionMacros.h"
#include <functional>
#include <memory>
template <typename FuncType> class TFunctionRef;
template <typename FuncType> class TFunction;
template <typename FuncType> class TUniqueFunction;
/// only points to a function: for parameters, never to keep
template <typename Ret, typename... ParamTypes> class TFunctionRef<Ret(ParamTypes...)> {
public:
	template <typename FunctorType, std::enable_if_t<!std::is_same_v<std::decay_t<FunctorType>, TFunctionRef> && std::is_invocable_r_v<Ret, FunctorType&, ParamTypes...>, int> = 0>
	TFunctionRef(FunctorType&& InFunc) : Obj(const_cast<void*>(static_cast<const void*>(std::addressof(InFunc)))), Call([](void* o, ParamTypes&&... p) -> Ret { return (*static_cast<std::remove_reference_t<FunctorType>*>(o))(static_cast<ParamTypes&&>(p)...); }) {}
	Ret operator()(ParamTypes... Params) const { return Call(Obj, static_cast<ParamTypes&&>(Params)...); }
private: void* Obj; Ret (*Call)(void*, ParamTypes&&...);
};
template <typename Ret, typename... ParamTypes> class TFunction<Ret(ParamTypes...)> {
public:
	TFunction(TYPE_OF_NULLPTR = nullptr) {}
	TFunction(const TFunction&) = default; TFunction(TFunction&&) = default; TFunction& operator=(const TFunction&) = default; TFunction& operator=(TFunction&&) = default;
	template <typename FunctorType, std::enable_if_t<!std::is_same_v<std::decay_t<FunctorType>, TFunction> && std::is_invocable_r_v<Ret, std::decay_t<FunctorType>&, ParamTypes...>, int> = 0>
	TFunction(FunctorType&& InFunc) : F(static_cast<FunctorType&&>(InFunc)) { static_assert(std::is_copy_constructible_v<std::decay_t<FunctorType>>, "TFunction needs something that can be copied. For lambdas that own a TUniquePtr take TUniqueFunction"); }
	TFunction& operator=(TYPE_OF_NULLPTR) { F = nullptr; return *this; }
	void Reset() { F = nullptr; }
	explicit operator bool() const { return static_cast<bool>(F); }
	bool IsSet() const { return static_cast<bool>(F); }
	Ret operator()(ParamTypes... Params) const { checkf(F, TEXT("Attempting to call an unbound TFunction!")); return F(static_cast<ParamTypes&&>(Params)...); }
private: std::function<Ret(ParamTypes...)> F;
};
template <typename Ret, typename... ParamTypes> class TUniqueFunction<Ret(ParamTypes...)> {
	struct FBase { virtual ~FBase() = default; virtual Ret Call(ParamTypes&&... p) = 0; };
	template <typename T> struct FHold final : FBase { T F; template <typename U> explicit FHold(U&& f) : F(static_cast<U&&>(f)) {} Ret Call(ParamTypes&&... p) override { return F(static_cast<ParamTypes&&>(p)...); } };
public:
	TUniqueFunction(TYPE_OF_NULLPTR = nullptr) {}
	TUniqueFunction(TUniqueFunction&&) = default; TUniqueFunction& operator=(TUniqueFunction&&) = default; TUniqueFunction(const TUniqueFunction&) = delete; TUniqueFunction& operator=(const TUniqueFunction&) = delete;
	template <typename FunctorType, std::enable_if_t<!std::is_same_v<std::decay_t<FunctorType>, TUniqueFunction> && std::is_invocable_r_v<Ret, std::decay_t<FunctorType>&, ParamTypes...>, int> = 0>
	TUniqueFunction(FunctorType&& InFunc) : P(new FHold<std::decay_t<FunctorType>>(static_cast<FunctorType&&>(InFunc))) {}
	void Reset() { P.reset(); }
	explicit operator bool() const { return P != nullptr; }
	bool IsSet() const { return P != nullptr; }
	Ret operator()(ParamTypes... Params) const { checkf(P, TEXT("Attempting to call an unbound TUniqueFunction!")); return P->Call(static_cast<ParamTypes&&>(Params)...); }
private: std::unique_ptr<FBase> P;
};
