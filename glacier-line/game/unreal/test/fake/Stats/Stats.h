// Core: Stats/Stats.h
#pragma once
#include "CoreTypes.h"
#define DECLARE_STATS_GROUP(GroupDesc, GroupId, GroupCat) struct FStatGroup_##GroupId {};
#define DECLARE_CYCLE_STAT(CounterName, StatId, GroupId) struct FStat_##StatId { using FGroup = FStatGroup_##GroupId; };
#define DECLARE_DWORD_COUNTER_STAT(CounterName, StatId, GroupId) struct FStat_##StatId { using FGroup = FStatGroup_##GroupId; };
#define DECLARE_MEMORY_STAT(CounterName, StatId, GroupId) struct FStat_##StatId { using FGroup = FStatGroup_##GroupId; };
#define SCOPE_CYCLE_COUNTER(Stat) [[maybe_unused]] const FStat_##Stat FakeCounter_##Stat
#define QUICK_SCOPE_CYCLE_COUNTER(Stat) ((void)0)
#define INC_DWORD_STAT_BY(Stat, Amount) ((void)sizeof(FStat_##Stat), (void)(Amount))
#define SET_DWORD_STAT(Stat, Value) ((void)sizeof(FStat_##Stat), (void)(Value))
#define SET_MEMORY_STAT(Stat, Value) ((void)sizeof(FStat_##Stat), (void)(Value))
struct TStatId { bool IsValidStat() const { return true; } };
struct FStatGroup_STATGROUP_Tickables {}; struct FStatGroup_STATGROUP_Game {}; struct FStatGroup_STATGROUP_Engine {}; struct FStatGroup_STATGROUP_ThreadPoolAsyncTasks {}; struct FStatGroup_STATGROUP_Quick {};
#define RETURN_QUICK_DECLARE_CYCLE_STAT(StatId, GroupId) { [[maybe_unused]] const FStatGroup_##GroupId FakeGroup; return TStatId(); }
#define STAT(x) x
