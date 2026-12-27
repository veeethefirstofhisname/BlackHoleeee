// Core: Tasks/Task.h
#pragma once
#include "Async/Async.h"
#include "Misc/EnumClassFlags.h"
namespace LowLevelTasks { enum class ETaskPriority : int8 { High, Normal, Default = Normal, ForegroundCount, BackgroundHigh = ForegroundCount, BackgroundNormal, BackgroundLow, Count, Inherit }; }
namespace UE::Tasks {
using ETaskPriority = LowLevelTasks::ETaskPriority; enum class EExtendedTaskPriority : int8 { None, Inline, TaskEvent, GameThreadNormalPri, GameThreadHiPri, GameThreadNormalPriLocalQueue, GameThreadHiPriLocalQueue, RHIThreadNormalPri, Count }; enum class ETaskFlags { None, DoNotRunInsideBusyWait }; ENUM_CLASS_FLAGS(ETaskFlags)
template <typename ResultType> class TTask {
public:
	TTask() = default; explicit TTask(std::shared_ptr<fake::TState<ResultType>> InState) : S(std::move(InState)) {} bool IsValid() const { return S != nullptr; } bool IsCompleted() const { return !S || S->Ready(); } bool Wait() const { if (S) S->Wait(); return true; } bool Wait(FTimespan Timeout) const { return !S || S->WaitFor(Timeout.GetTotalSeconds()); }
	decltype(auto) GetResult() { check(S); S->Wait(); if constexpr (!std::is_void_v<ResultType>) return static_cast<ResultType&>(*S->V); }
private: std::shared_ptr<fake::TState<ResultType>> S;
};
using FTask = TTask<void>;
template <typename TaskBodyType> auto Launch([[maybe_unused]] const TCHAR* DebugName, TaskBodyType&& TaskBody, ETaskPriority = ETaskPriority::Normal, EExtendedTaskPriority Ext = EExtendedTaskPriority::None, ETaskFlags = ETaskFlags::None) -> TTask<std::invoke_result_t<std::decay_t<TaskBodyType>&>> { check(DebugName); using R = std::invoke_result_t<std::decay_t<TaskBodyType>&>; auto s = std::make_shared<fake::TState<R>>(); auto f = std::make_shared<std::decay_t<TaskBodyType>>(static_cast<TaskBodyType&&>(TaskBody)); auto Run = [s, f] { if constexpr (std::is_void_v<R>) { (*f)(); s->Set('v'); } else s->Set((*f)()); }; if (Ext == EExtendedTaskPriority::GameThreadNormalPri || Ext == EExtendedTaskPriority::GameThreadHiPri) fake::RunOnGameThread(Run); else fake::RunOnWorker(Run); return TTask<R>(s); }
template <typename TaskCollectionType> bool Wait(const TaskCollectionType& Tasks) { for (auto& t : Tasks) t.Wait(); return true; }
}
