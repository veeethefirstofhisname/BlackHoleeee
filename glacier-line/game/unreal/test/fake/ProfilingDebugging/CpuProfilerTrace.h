// Core: ProfilingDebugging/CpuProfilerTrace.h
#pragma once
#include "CoreTypes.h"
#define TRACE_CPUPROFILER_EVENT_SCOPE(Name) ((void)0)
#define TRACE_CPUPROFILER_EVENT_SCOPE_STR(NameStr) ((void)sizeof(NameStr))
#define TRACE_CPUPROFILER_EVENT_SCOPE_TEXT(Name) ((void)sizeof(Name))
