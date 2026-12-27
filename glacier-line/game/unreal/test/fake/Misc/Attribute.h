// Core: Misc/Attribute.h
#pragma once
#include "Delegates/Delegate.h"
#include "Templates/Function.h"
/// a value, or a function that is asked every time (Slate asks for many of them in every frame)
template <typename ObjectType> class TAttribute {
public:
	using FGetter = TDelegate<ObjectType()>; typedef ObjectType ObjectTypeAlias;
	TAttribute() = default;
	template <typename OtherType, std::enable_if_t<std::is_constructible_v<ObjectType, const OtherType&> && !std::is_same_v<std::decay_t<OtherType>, TAttribute> && !std::is_same_v<std::decay_t<OtherType>, FGetter>, int> = 0> TAttribute(const OtherType& InInitialValue) : Value(static_cast<ObjectType>(InInitialValue)), bIsSet(true) {}
	TAttribute(ObjectType&& InInitialValue) : Value(MoveTempIfPossible(InInitialValue)), bIsSet(true) {}
	template <class SourceType> TAttribute(TSharedRef<SourceType> InUserObject, typename fake::TMem<true, SourceType, ObjectType()>::Type InMethodPtr) : bIsSet(true), Getter(FGetter::CreateSP(InUserObject, InMethodPtr)) {}
	template <class SourceType> TAttribute(SourceType* InUserObject, typename fake::TMem<true, SourceType, ObjectType()>::Type InMethodPtr) : bIsSet(true), Getter(FGetter::CreateSP(InUserObject, InMethodPtr)) {}
	static TAttribute Create(const FGetter& InGetter) { TAttribute a; a.Bind(InGetter); return a; } static TAttribute Create(FGetter&& InGetter) { TAttribute a; a.Bind(InGetter); return a; }
	template <typename F> static TAttribute CreateLambda(F&& InFunctor) { TAttribute a; a.Bind(FGetter::CreateLambda(static_cast<F&&>(InFunctor))); return a; } template <typename... V> static TAttribute CreateStatic(ObjectType (*F)(std::decay_t<V>...), V&&... Vars) { TAttribute a; FGetter g; g.template BindStatic<V...>(F, static_cast<V&&>(Vars)...); a.Bind(g); return a; }
	template <typename C, typename M, typename... V> static TAttribute CreateSP(C* O, M Method, V&&... Vars) { TAttribute a; a.Bind(FGetter::CreateSP(O, Method, static_cast<V&&>(Vars)...)); return a; } template <typename C, typename M, typename... V> static TAttribute CreateRaw(C* O, M Method, V&&... Vars) { TAttribute a; a.Bind(FGetter::CreateRaw(O, Method, static_cast<V&&>(Vars)...)); return a; } template <typename C, typename M, typename... V> static TAttribute CreateUObject(C* O, M Method, V&&... Vars) { TAttribute a; a.Bind(FGetter::CreateUObject(O, Method, static_cast<V&&>(Vars)...)); return a; }
	template <typename OtherType> void Set(const OtherType& InNewValue) { Getter.Unbind(); Value = static_cast<ObjectType>(InNewValue); bIsSet = true; }
	bool IsSet() const { return bIsSet; } bool IsBound() const { return Getter.IsBound(); }
	const ObjectType& Get() const { if (Getter.IsBound()) Value = Getter.Execute(); return Value; } ObjectType Get(const ObjectType& DefaultValue) const { return bIsSet ? Get() : DefaultValue; }
	void Bind(const FGetter& InGetter) { bIsSet = true; Getter = InGetter; } template <class C> void Bind(C* O, typename fake::TMem<true, C, ObjectType()>::Type M) { bIsSet = true; Getter = FGetter::CreateSP(O, M); } template <typename C, typename M> void BindRaw(C* O, M Method) { bIsSet = true; Getter = FGetter::CreateRaw(O, Method); } template <typename C, typename M> void BindUObject(C* O, M Method) { bIsSet = true; Getter = FGetter::CreateUObject(O, Method); }
	const FGetter& GetBinding() const { return Getter; } void Reset() { *this = TAttribute(); }
private: mutable ObjectType Value{}; bool bIsSet = false; FGetter Getter;
};
template <typename C, typename Base, typename T, typename... P, typename... V> TAttribute<T> MakeAttributeSP(C* O, T (Base::*M)(P...) const, V&&... Vars) { static_assert(std::is_base_of_v<Base, C>); return TAttribute<T>::CreateSP(static_cast<const C*>(O), static_cast<T (std::remove_const_t<C>::*)(P...) const>(M), static_cast<V&&>(Vars)...); }
template <typename C, typename Base, typename T, typename... P, typename... V> TAttribute<T> MakeAttributeUObject(C* O, T (Base::*M)(P...) const, V&&... Vars) { static_assert(std::is_base_of_v<Base, C>); return TAttribute<T>::CreateUObject(static_cast<const C*>(O), static_cast<T (std::remove_const_t<C>::*)(P...) const>(M), static_cast<V&&>(Vars)...); }
template <typename LambdaType> decltype(auto) MakeAttributeLambda(LambdaType&& InLambda) { typedef decltype(InLambda()) T; return TAttribute<T>(TAttribute<T>::CreateLambda(static_cast<LambdaType&&>(InLambda))); }
