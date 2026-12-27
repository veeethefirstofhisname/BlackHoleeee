// Core: Delegates/Delegate.h
#pragma once
#include "Misc/AssertionMacros.h"
#include "Containers/Array.h"
#include "UObject/NameTypes.h"
#include "Templates/SharedPointer.h"
#include "Delegates/IDelegateInstance.h"
#include <functional>
#include <memory>
class UObject; class UObjectBase; class FFakeDelegateUser {};
namespace fake { CORE_API uint64 WeakOf(const UObject* O); CORE_API bool WeakAlive(uint64 Id); CORE_API void* WeakGet(uint64 Id); CORE_API bool HasFunction(const UObject* O, const FName& Function); template <typename T> constexpr bool IsUObject = std::is_convertible_v<std::remove_cv_t<T>*, const UObject*>; }
template <typename DelegateSignature> class TDelegate; template <typename DelegateSignature> class TMulticastDelegate;
namespace fake {
template <typename Sig> struct TBound; template <typename Ret, typename... P> struct TBound<Ret(P...)> { std::function<Ret(P...)> Fn; std::function<bool()> Alive; const void* Object = nullptr; FName Function; FDelegateHandle Handle{FDelegateHandle::GenerateNewHandle}; bool IsAlive() const { return !Alive || Alive(); } };
template <bool bConst, class C, typename Sig> struct TMem; template <class C, typename Ret, typename... P> struct TMem<false, C, Ret(P...)> { typedef Ret (C::*Type)(P...); }; template <class C, typename Ret, typename... P> struct TMem<true, C, Ret(P...)> { typedef Ret (C::*Type)(P...) const; };
}
/// one listener. BindUObject and BindSP forget objects that are gone, BindRaw and BindLambda do not
template <typename InRetValType, typename... ParamTypes> class TDelegate<InRetValType(ParamTypes...)> {
	using B = fake::TBound<InRetValType(ParamTypes...)>; template <typename S> friend class TMulticastDelegate; std::shared_ptr<const B> Bound;
	template <typename F, typename... V> static std::function<InRetValType(ParamTypes...)> FakeWrap(F&& Fn, V&&... Vars) { return [Fn = std::decay_t<F>(static_cast<F&&>(Fn)), T = std::tuple<std::decay_t<V>...>(static_cast<V&&>(Vars)...)](ParamTypes... p) mutable -> InRetValType { return std::apply([&](auto&... v) -> InRetValType { return Fn(static_cast<ParamTypes&&>(p)..., v...); }, T); }; }
	static TDelegate FakeMake(std::function<InRetValType(ParamTypes...)> Fn, const void* Object = nullptr, std::function<bool()> Alive = nullptr) { auto b = std::make_shared<B>(); b->Fn = std::move(Fn); b->Object = Object; b->Alive = std::move(Alive); TDelegate d; d.Bound = std::move(b); return d; }
public:
	template <typename UserClass, typename... VarTypes> using TMethodPtr = typename fake::TMem<false, UserClass, InRetValType(ParamTypes..., VarTypes...)>::Type; template <typename UserClass, typename... VarTypes> using TConstMethodPtr = typename fake::TMem<true, UserClass, InRetValType(ParamTypes..., VarTypes...)>::Type;
	using RegularType = TDelegate; using FFunc = InRetValType(ParamTypes...); template <typename... V> using TFuncWith = InRetValType(ParamTypes..., std::decay_t<V>...); typedef InRetValType RetValType;
	TDelegate() = default; TDelegate(TYPE_OF_NULLPTR) {}
	[[nodiscard]] static TDelegate CreateStatic(typename std::type_identity_t<InRetValType (*)(ParamTypes...)> InFunc) { return FakeMake(InFunc); }
	template <typename... V, std::enable_if_t<(sizeof...(V) > 0), int> = 0> [[nodiscard]] static TDelegate CreateStatic(std::type_identity_t<InRetValType (*)(ParamTypes..., std::decay_t<V>...)> InFunc, V&&... Vars) { return FakeMake(FakeWrap(InFunc, static_cast<V&&>(Vars)...)); }
	template <typename F, typename... V> [[nodiscard]] static TDelegate CreateLambda(F&& InFunctor, V&&... Vars) { static_assert(std::is_invocable_r_v<InRetValType, std::decay_t<F>&, ParamTypes..., std::decay_t<V>&...>, "the lambda does not fit to the delegate"); return FakeMake(FakeWrap(static_cast<F&&>(InFunctor), static_cast<V&&>(Vars)...)); }
	template <typename C, typename F, typename... V> [[nodiscard]] static TDelegate CreateWeakLambda(C* InUserObject, F&& InFunctor, V&&... Vars) { static_assert(fake::IsUObject<C>, "CreateWeakLambda needs a UObject"); const uint64 w = fake::WeakOf(InUserObject); return FakeMake(FakeWrap(static_cast<F&&>(InFunctor), static_cast<V&&>(Vars)...), InUserObject, [w] { return fake::WeakAlive(w); }); }
	template <typename C, typename... V> [[nodiscard]] static TDelegate CreateRaw(C* O, typename fake::TMem<false, C, InRetValType(ParamTypes..., std::decay_t<V>...)>::Type M, V&&... Vars) { static_assert(!fake::IsUObject<C>, "You cannot use raw method delegates with UObjects."); return FakeMake(FakeWrap([O, M](auto&&... p) -> InRetValType { return (O->*M)(static_cast<decltype(p)&&>(p)...); }, static_cast<V&&>(Vars)...), O); }
	template <typename C, typename... V> [[nodiscard]] static TDelegate CreateRaw(const C* O, typename fake::TMem<true, C, InRetValType(ParamTypes..., std::decay_t<V>...)>::Type M, V&&... Vars) { static_assert(!fake::IsUObject<C>, "You cannot use raw method delegates with UObjects."); return FakeMake(FakeWrap([O, M](auto&&... p) -> InRetValType { return (O->*M)(static_cast<decltype(p)&&>(p)...); }, static_cast<V&&>(Vars)...), O); }
	template <typename C, ESPMode Mode, typename... V> [[nodiscard]] static TDelegate CreateSP(const TSharedRef<C, Mode>& R, typename fake::TMem<false, C, InRetValType(ParamTypes..., std::decay_t<V>...)>::Type M, V&&... Vars) { return FakeSP(TWeakPtr<C, Mode>(R), &R.Get(), M, static_cast<V&&>(Vars)...); }
	template <typename C, ESPMode Mode, typename... V> [[nodiscard]] static TDelegate CreateSP(const TSharedRef<C, Mode>& R, typename fake::TMem<true, C, InRetValType(ParamTypes..., std::decay_t<V>...)>::Type M, V&&... Vars) { return FakeSP(TWeakPtr<C, Mode>(R), &R.Get(), M, static_cast<V&&>(Vars)...); }
	template <typename C, typename... V> [[nodiscard]] static TDelegate CreateSP(C* O, typename fake::TMem<false, C, InRetValType(ParamTypes..., std::decay_t<V>...)>::Type M, V&&... Vars) { return FakeSP(TWeakPtr<C>(StaticCastSharedRef<C>(O->AsShared())), O, M, static_cast<V&&>(Vars)...); }
	template <typename C, typename... V> [[nodiscard]] static TDelegate CreateSP(C* O, typename fake::TMem<true, C, InRetValType(ParamTypes..., std::decay_t<V>...)>::Type M, V&&... Vars) { return FakeSP(TWeakPtr<C>(StaticCastSharedRef<C>(O->AsShared())), O, M, static_cast<V&&>(Vars)...); }
	template <typename C, typename F, typename... V> [[nodiscard]] static TDelegate CreateSPLambda(C* O, F&& InFunctor, V&&... Vars) { auto w = O->AsWeak(); return FakeMake(FakeWrap(static_cast<F&&>(InFunctor), static_cast<V&&>(Vars)...), O, [w] { return w.IsValid(); }); }
	template <typename C, typename... V> [[nodiscard]] static TDelegate CreateUObject(C* O, typename fake::TMem<false, C, InRetValType(ParamTypes..., std::decay_t<V>...)>::Type M, V&&... Vars) { static_assert(fake::IsUObject<C>, "CreateUObject needs a UObject"); const uint64 w = fake::WeakOf(O); return FakeMake(FakeWrap([O, M](auto&&... p) -> InRetValType { return (O->*M)(static_cast<decltype(p)&&>(p)...); }, static_cast<V&&>(Vars)...), O, [w] { return fake::WeakAlive(w); }); }
	template <typename C, typename... V> [[nodiscard]] static TDelegate CreateUObject(const C* O, typename fake::TMem<true, C, InRetValType(ParamTypes..., std::decay_t<V>...)>::Type M, V&&... Vars) { static_assert(fake::IsUObject<C>, "CreateUObject needs a UObject"); const uint64 w = fake::WeakOf(O); return FakeMake(FakeWrap([O, M](auto&&... p) -> InRetValType { return (O->*M)(static_cast<decltype(p)&&>(p)...); }, static_cast<V&&>(Vars)...), O, [w] { return fake::WeakAlive(w); }); }
	template <typename... A> void BindStatic(std::type_identity_t<InRetValType (*)(ParamTypes..., std::decay_t<A>...)> F, A&&... a) { if constexpr (sizeof...(A) == 0) *this = CreateStatic(F); else *this = CreateStatic<A...>(F, static_cast<A&&>(a)...); }
	template <typename F, typename... V> void BindLambda(F&& InFunctor, V&&... Vars) { *this = CreateLambda(static_cast<F&&>(InFunctor), static_cast<V&&>(Vars)...); }
	template <typename C, typename F, typename... V> void BindWeakLambda(C* O, F&& InFunctor, V&&... Vars) { *this = CreateWeakLambda(O, static_cast<F&&>(InFunctor), static_cast<V&&>(Vars)...); }
	template <typename C, typename... V> void BindRaw(C* O, typename fake::TMem<false, C, InRetValType(ParamTypes..., std::decay_t<V>...)>::Type M, V&&... Vars) { *this = CreateRaw(O, M, static_cast<V&&>(Vars)...); }
	template <typename C, typename... V> void BindRaw(const C* O, typename fake::TMem<true, C, InRetValType(ParamTypes..., std::decay_t<V>...)>::Type M, V&&... Vars) { *this = CreateRaw(O, M, static_cast<V&&>(Vars)...); }
	template <typename C, ESPMode Mode, typename... V> void BindSP(const TSharedRef<C, Mode>& R, typename fake::TMem<false, C, InRetValType(ParamTypes..., std::decay_t<V>...)>::Type M, V&&... Vars) { *this = CreateSP(R, M, static_cast<V&&>(Vars)...); }
	template <typename C, typename... V> void BindSP(C* O, typename fake::TMem<false, C, InRetValType(ParamTypes..., std::decay_t<V>...)>::Type M, V&&... Vars) { *this = CreateSP(O, M, static_cast<V&&>(Vars)...); }
	template <typename C, typename... V> void BindSP(C* O, typename fake::TMem<true, C, InRetValType(ParamTypes..., std::decay_t<V>...)>::Type M, V&&... Vars) { *this = CreateSP(O, M, static_cast<V&&>(Vars)...); }
	template <typename C, typename F, typename... V> void BindSPLambda(C* O, F&& InFunctor, V&&... Vars) { *this = CreateSPLambda(O, static_cast<F&&>(InFunctor), static_cast<V&&>(Vars)...); }
	template <typename C, typename... V> void BindUObject(C* O, typename fake::TMem<false, C, InRetValType(ParamTypes..., std::decay_t<V>...)>::Type M, V&&... Vars) { *this = CreateUObject(O, M, static_cast<V&&>(Vars)...); }
	template <typename C, typename... V> void BindUObject(const C* O, typename fake::TMem<true, C, InRetValType(ParamTypes..., std::decay_t<V>...)>::Type M, V&&... Vars) { *this = CreateUObject(O, M, static_cast<V&&>(Vars)...); }
	void Unbind() { Bound.reset(); }
	bool IsBound() const { return Bound && Bound->IsAlive(); }
	bool IsBoundToObject(void const* InUserObject) const { return Bound && Bound->Object == InUserObject && Bound->IsAlive(); }
	FDelegateHandle GetHandle() const { return Bound ? Bound->Handle : FDelegateHandle(); }
	InRetValType Execute(ParamTypes... Params) const { checkf(IsBound(), TEXT("Execute of a delegate that nobody listens to")); const std::shared_ptr<const B> b = Bound; return b->Fn(static_cast<ParamTypes&&>(Params)...); }
	template <typename R = InRetValType, std::enable_if_t<std::is_void_v<R>, int> = 0> bool ExecuteIfBound(ParamTypes... Params) const { if (!IsBound()) return false; const std::shared_ptr<const B> b = Bound; b->Fn(static_cast<ParamTypes&&>(Params)...); return true; }
private:
	template <typename W, typename C, typename M, typename... V> static TDelegate FakeSP(W Weak, C* O, M Method, V&&... Vars) { return FakeMake(FakeWrap([O, Method](auto&&... p) -> InRetValType { return (O->*Method)(static_cast<decltype(p)&&>(p)...); }, static_cast<V&&>(Vars)...), O, [Weak] { return Weak.IsValid(); }); }
};
/// many listeners. The order in which they are called is not promised
template <typename... ParamTypes> class TMulticastDelegate<void(ParamTypes...)> {
public:
	using FDelegate = TDelegate<void(ParamTypes...)>;
	FDelegateHandle Add(FDelegate&& D) { if (!D.IsBound()) return FDelegateHandle(); const FDelegateHandle h = D.GetHandle(); List.Add(MoveTemp(D)); return h; } FDelegateHandle Add(const FDelegate& D) { return Add(FDelegate(D)); }
	template <typename F, typename... V> FDelegateHandle AddLambda(F&& InFunctor, V&&... Vars) { return Add(FDelegate::CreateLambda(static_cast<F&&>(InFunctor), static_cast<V&&>(Vars)...)); }
	template <typename C, typename F, typename... V> FDelegateHandle AddWeakLambda(C* O, F&& InFunctor, V&&... Vars) { return Add(FDelegate::CreateWeakLambda(O, static_cast<F&&>(InFunctor), static_cast<V&&>(Vars)...)); }
	template <typename... V> FDelegateHandle AddStatic(std::type_identity_t<void (*)(ParamTypes..., std::decay_t<V>...)> F, V&&... Vars) { FDelegate d; d.template BindStatic<V...>(F, static_cast<V&&>(Vars)...); return Add(MoveTemp(d)); }
	template <typename C, typename... V> FDelegateHandle AddRaw(C* O, typename fake::TMem<false, C, void(ParamTypes..., std::decay_t<V>...)>::Type M, V&&... Vars) { return Add(FDelegate::CreateRaw(O, M, static_cast<V&&>(Vars)...)); }
	template <typename C, typename... V> FDelegateHandle AddRaw(C* O, typename fake::TMem<true, C, void(ParamTypes..., std::decay_t<V>...)>::Type M, V&&... Vars) { return Add(FDelegate::CreateRaw(O, M, static_cast<V&&>(Vars)...)); }
	template <typename C, ESPMode Mode, typename... V> FDelegateHandle AddSP(const TSharedRef<C, Mode>& R, typename fake::TMem<false, C, void(ParamTypes..., std::decay_t<V>...)>::Type M, V&&... Vars) { return Add(FDelegate::CreateSP(R, M, static_cast<V&&>(Vars)...)); }
	template <typename C, typename... V> FDelegateHandle AddSP(C* O, typename fake::TMem<false, C, void(ParamTypes..., std::decay_t<V>...)>::Type M, V&&... Vars) { return Add(FDelegate::CreateSP(O, M, static_cast<V&&>(Vars)...)); }
	template <typename C, typename... V> FDelegateHandle AddUObject(C* O, typename fake::TMem<false, C, void(ParamTypes..., std::decay_t<V>...)>::Type M, V&&... Vars) { return Add(FDelegate::CreateUObject(O, M, static_cast<V&&>(Vars)...)); }
	template <typename C, typename... V> FDelegateHandle AddUObject(C* O, typename fake::TMem<true, C, void(ParamTypes..., std::decay_t<V>...)>::Type M, V&&... Vars) { return Add(FDelegate::CreateUObject(O, M, static_cast<V&&>(Vars)...)); }
	bool Remove(FDelegateHandle Handle) { return List.RemoveAll([&](const FDelegate& d) { return d.GetHandle() == Handle; }) > 0; }
	int32 RemoveAll(const void* InUserObject) { return List.RemoveAll([&](const FDelegate& d) { return d.Bound && d.Bound->Object == InUserObject; }); }
	void Clear() { List.Empty(); } bool IsBound() const { for (const auto& d : List) if (d.IsBound()) return true; return false; } bool IsBoundToObject(void const* O) const { for (const auto& d : List) if (d.IsBoundToObject(O)) return true; return false; }
	void Broadcast(ParamTypes... Params) const { const TArray<FDelegate> Now = List; for (const FDelegate& d : Now) if (d.IsBound()) d.ExecuteIfBound(Params...); }
private: TArray<FDelegate> List;
};
typedef TDelegate<void()> FSimpleDelegate; typedef TMulticastDelegate<void()> FSimpleMulticastDelegate; using FTSSimpleMulticastDelegate = FSimpleMulticastDelegate;
#define DECLARE_DELEGATE(DelegateName) typedef TDelegate<void()> DelegateName;
#define DECLARE_DELEGATE_RetVal(ReturnValueType, DelegateName) typedef TDelegate<ReturnValueType()> DelegateName;
#define DECLARE_MULTICAST_DELEGATE(DelegateName) typedef TMulticastDelegate<void()> DelegateName;
#define DECLARE_EVENT(OwningType, EventName) class EventName : public TMulticastDelegate<void()> { friend class OwningType; };
#define DECLARE_DELEGATE_OneParam(DelegateName, Param1Type) typedef TDelegate<void(Param1Type)> DelegateName;
#define DECLARE_DELEGATE_TwoParams(DelegateName, Param1Type, Param2Type) typedef TDelegate<void(Param1Type, Param2Type)> DelegateName;
#define DECLARE_DELEGATE_ThreeParams(DelegateName, Param1Type, Param2Type, Param3Type) typedef TDelegate<void(Param1Type, Param2Type, Param3Type)> DelegateName;
#define DECLARE_DELEGATE_FourParams(DelegateName, Param1Type, Param2Type, Param3Type, Param4Type) typedef TDelegate<void(Param1Type, Param2Type, Param3Type, Param4Type)> DelegateName;
#define DECLARE_DELEGATE_RetVal_OneParam(ReturnValueType, DelegateName, Param1Type) typedef TDelegate<ReturnValueType(Param1Type)> DelegateName;
#define DECLARE_DELEGATE_RetVal_TwoParams(ReturnValueType, DelegateName, Param1Type, Param2Type) typedef TDelegate<ReturnValueType(Param1Type, Param2Type)> DelegateName;
#define DECLARE_DELEGATE_RetVal_ThreeParams(ReturnValueType, DelegateName, Param1Type, Param2Type, Param3Type) typedef TDelegate<ReturnValueType(Param1Type, Param2Type, Param3Type)> DelegateName;
#define DECLARE_MULTICAST_DELEGATE_OneParam(DelegateName, Param1Type) typedef TMulticastDelegate<void(Param1Type)> DelegateName;
#define DECLARE_MULTICAST_DELEGATE_TwoParams(DelegateName, Param1Type, Param2Type) typedef TMulticastDelegate<void(Param1Type, Param2Type)> DelegateName;
#define DECLARE_MULTICAST_DELEGATE_ThreeParams(DelegateName, Param1Type, Param2Type, Param3Type) typedef TMulticastDelegate<void(Param1Type, Param2Type, Param3Type)> DelegateName;
#define DECLARE_MULTICAST_DELEGATE_FourParams(DelegateName, Param1Type, Param2Type, Param3Type, Param4Type) typedef TMulticastDelegate<void(Param1Type, Param2Type, Param3Type, Param4Type)> DelegateName;
#define DECLARE_EVENT_OneParam(OwningType, EventName, Param1Type) class EventName : public TMulticastDelegate<void(Param1Type)> { friend class OwningType; };
#define DECLARE_EVENT_TwoParams(OwningType, EventName, Param1Type, Param2Type) class EventName : public TMulticastDelegate<void(Param1Type, Param2Type)> { friend class OwningType; };
#define DECLARE_EVENT_ThreeParams(OwningType, EventName, Param1Type, Param2Type, Param3Type) class EventName : public TMulticastDelegate<void(Param1Type, Param2Type, Param3Type)> { friend class OwningType; };
#define DECLARE_EVENT_FourParams(OwningType, EventName, Param1Type, Param2Type, Param3Type, Param4Type) class EventName : public TMulticastDelegate<void(Param1Type, Param2Type, Param3Type, Param4Type)> { friend class OwningType; };
// dynamic delegates know the function by its name: it has to be a UFUNCTION()
namespace fake { CORE_API FName FunctionOf(const TCHAR* Text); }
template <typename... ParamTypes> class TFakeDynamicMulticast {
public:
	template <class C> void __Internal_AddDynamic(C* O, typename fake::TMem<false, C, void(ParamTypes...)>::Type M, FName Function) { static_assert(fake::IsUObject<C>, "AddDynamic needs a UObject"); checkf(fake::HasFunction(O, Function), TEXT("AddDynamic: %s is not a UFUNCTION"), *Function.ToString()); checkf(!FakeHas(O, Function), TEXT("AddDynamic: %s is bound already"), *Function.ToString()); List.Add({TDelegate<void(ParamTypes...)>::CreateUObject(O, M), O, Function}); }
	template <class C> void __Internal_AddUniqueDynamic(C* O, typename fake::TMem<false, C, void(ParamTypes...)>::Type M, FName Function) { if (!FakeHas(O, Function)) __Internal_AddDynamic(O, M, Function); }
	template <class C> void __Internal_RemoveDynamic(C* O, typename fake::TMem<false, C, void(ParamTypes...)>::Type, FName Function) { List.RemoveAll([&](const FEntry& e) { return e.Object == O && e.Function == Function; }); }
	template <class C> bool __Internal_IsAlreadyBound(C* O, typename fake::TMem<false, C, void(ParamTypes...)>::Type, FName Function) const { return FakeHas(O, Function); }
	void RemoveAll(const UObject* O) { List.RemoveAll([&](const FEntry& e) { return e.Object == static_cast<const void*>(O); }); } void Clear() { List.Empty(); } bool IsBound() const { for (const auto& e : List) if (e.Fn.IsBound()) return true; return false; }
	void Broadcast(ParamTypes... Params) const { const TArray<FEntry> Now = List; for (const FEntry& e : Now) if (e.Fn.IsBound()) e.Fn.ExecuteIfBound(Params...); }
private: struct FEntry { TDelegate<void(ParamTypes...)> Fn; const void* Object; FName Function; }; bool FakeHas(const void* O, FName F) const { for (const auto& e : List) if (e.Object == O && e.Function == F) return true; return false; } TArray<FEntry> List;
};
#define AddDynamic(UserObject, FuncName) __Internal_AddDynamic(UserObject, FuncName, fake::FunctionOf(TEXT(#FuncName)))
#define AddUniqueDynamic(UserObject, FuncName) __Internal_AddUniqueDynamic(UserObject, FuncName, fake::FunctionOf(TEXT(#FuncName)))
#define RemoveDynamic(UserObject, FuncName) __Internal_RemoveDynamic(UserObject, FuncName, fake::FunctionOf(TEXT(#FuncName)))
#define IsAlreadyBound(UserObject, FuncName) __Internal_IsAlreadyBound(UserObject, FuncName, fake::FunctionOf(TEXT(#FuncName)))
#define DECLARE_DYNAMIC_MULTICAST_DELEGATE(DelegateName) class DelegateName : public TFakeDynamicMulticast<> {};
#define DECLARE_DYNAMIC_MULTICAST_DELEGATE_OneParam(DelegateName, Param1Type, Param1Name) class DelegateName : public TFakeDynamicMulticast<Param1Type> {};
#define DECLARE_DYNAMIC_MULTICAST_DELEGATE_TwoParams(DelegateName, Param1Type, Param1Name, Param2Type, Param2Name) class DelegateName : public TFakeDynamicMulticast<Param1Type, Param2Type> {};
#define DECLARE_DYNAMIC_MULTICAST_DELEGATE_ThreeParams(DelegateName, Param1Type, Param1Name, Param2Type, Param2Name, Param3Type, Param3Name) class DelegateName : public TFakeDynamicMulticast<Param1Type, Param2Type, Param3Type> {};
