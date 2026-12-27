// Core: Async/Future.h
#pragma once
#include "Templates/Function.h"
#include "Templates/SharedPointer.h"
#include "Misc/Timespan.h"
#include "Misc/Optional.h"
#include <condition_variable>
#include <mutex>
namespace fake { template <typename T> struct TState { std::mutex M; std::condition_variable C; std::optional<std::conditional_t<std::is_void_v<T>, char, T>> V; std::function<void()> Next; void Set(auto&& v) { std::function<void()> n; { std::lock_guard<std::mutex> l(M); V.emplace(static_cast<decltype(v)&&>(v)); n = std::move(Next); } C.notify_all(); if (n) n(); } bool Ready() { std::lock_guard<std::mutex> l(M); return V.has_value(); } void Wait() { std::unique_lock<std::mutex> l(M); C.wait(l, [&] { return V.has_value(); }); } bool WaitFor(double s) { std::unique_lock<std::mutex> l(M); return C.wait_for(l, std::chrono::duration<double>(s), [&] { return V.has_value(); }); } }; }
template <typename ResultType> class TFuture {
public:
	TFuture() = default; explicit TFuture(std::shared_ptr<fake::TState<ResultType>> InState) : S(std::move(InState)) {} TFuture(TFuture&&) = default; TFuture& operator=(TFuture&&) = default; TFuture(const TFuture&) = delete; TFuture& operator=(const TFuture&) = delete;
	bool IsReady() const { return S && S->Ready(); } bool IsValid() const { return S != nullptr; } void Reset() { S.reset(); } void Wait() const { check(S); S->Wait(); } bool WaitFor(const FTimespan& D) const { return S && S->WaitFor(D.GetTotalSeconds()); }
	decltype(auto) Get() const { check(S); S->Wait(); if constexpr (!std::is_void_v<ResultType>) return static_cast<const ResultType&>(*S->V); } ResultType Consume() { check(S); S->Wait(); if constexpr (!std::is_void_v<ResultType>) return MoveTemp(*S->V); }
	template <typename Func> auto Then(Func Continuation) { using R = std::invoke_result_t<Func, TFuture<ResultType>>; auto n = std::make_shared<fake::TState<R>>(); auto s = MoveTemp(S); auto f = std::make_shared<Func>(MoveTemp(Continuation)); auto Call = [s, n, f] { if constexpr (std::is_void_v<R>) { (*f)(TFuture<ResultType>(s)); n->Set('v'); } else n->Set((*f)(TFuture<ResultType>(s))); }; bool bNow = false; { std::lock_guard<std::mutex> l(s->M); if (s->V.has_value()) bNow = true; else s->Next = Call; } if (bNow) Call(); return TFuture<R>(n); }
	template <typename Func> auto Next(Func Continuation) { return Then([Continuation = MoveTemp(Continuation)](TFuture<ResultType> Self) mutable { if constexpr (std::is_void_v<ResultType>) { Self.Consume(); return Continuation(); } else return Continuation(Self.Consume()); }); }
private: std::shared_ptr<fake::TState<ResultType>> S;
};
template <typename ResultType> class TPromise { public: TPromise() : S(std::make_shared<fake::TState<ResultType>>()) {} TPromise(TPromise&&) = default; TPromise& operator=(TPromise&&) = default; TPromise(const TPromise&) = delete; TFuture<ResultType> GetFuture() { return TFuture<ResultType>(S); } void SetValue(const ResultType& R) { S->Set(R); } void SetValue(ResultType&& R) { S->Set(MoveTempIfPossible(R)); } template <typename... A> void EmplaceValue(A&&... a) { S->Set(ResultType(static_cast<A&&>(a)...)); } private: std::shared_ptr<fake::TState<ResultType>> S; };
template <> class TPromise<void> { public: TPromise() : S(std::make_shared<fake::TState<void>>()) {} TPromise(TPromise&&) = default; TPromise& operator=(TPromise&&) = default; TPromise(const TPromise&) = delete; TFuture<void> GetFuture() { return TFuture<void>(S); } void SetValue() { S->Set('v'); } void EmplaceValue() { S->Set('v'); } private: std::shared_ptr<fake::TState<void>> S; };
