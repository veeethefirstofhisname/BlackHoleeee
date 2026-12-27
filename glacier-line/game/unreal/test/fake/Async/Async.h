// Core: Async/Async.h
#pragma once
#include "Async/Future.h"
#include "Async/TaskGraphInterfaces.h"
#include "HAL/PlatformAffinity.h"
enum class EAsyncExecution { TaskGraph, TaskGraphMainThread, Thread, ThreadIfForkSafe, ThreadPool,
#if WITH_EDITOR
	LargeThreadPool
#endif
};
namespace fake { template <typename CallableType> auto Start(CallableType&& Callable, TUniqueFunction<void()> Done, void (*Run)(std::function<void()>)) { using R = std::invoke_result_t<std::decay_t<CallableType>&>; auto s = std::make_shared<TState<R>>(); auto f = std::make_shared<std::decay_t<CallableType>>(static_cast<CallableType&&>(Callable)); auto d = std::make_shared<TUniqueFunction<void()>>(MoveTemp(Done)); Run([s, f, d] { if constexpr (std::is_void_v<R>) { (*f)(); s->Set('v'); } else s->Set((*f)()); if (*d) (*d)(); }); return TFuture<R>(s); } }
template <typename CallableType> auto Async(EAsyncExecution Execution, CallableType&& Callable, TUniqueFunction<void()> CompletionCallback = nullptr) -> TFuture<decltype(Forward<CallableType>(Callable)())> { return fake::Start(Forward<CallableType>(Callable), MoveTemp(CompletionCallback), Execution == EAsyncExecution::TaskGraphMainThread ? &fake::RunOnGameThread : (Execution == EAsyncExecution::Thread || Execution == EAsyncExecution::ThreadIfForkSafe ? &fake::RunOnOwnThread : &fake::RunOnWorker)); }
template <typename CallableType> auto AsyncThread(CallableType&& Callable, uint32 = 0, EThreadPriority = TPri_Normal, TUniqueFunction<void()> CompletionCallback = nullptr) -> TFuture<decltype(Forward<CallableType>(Callable)())> { return fake::Start(Forward<CallableType>(Callable), MoveTemp(CompletionCallback), &fake::RunOnOwnThread); }
/// runs on the named thread later, never at once: also when it is called on the game thread
CORE_API void AsyncTask(ENamedThreads::Type Thread, TUniqueFunction<void()> Function);
