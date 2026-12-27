// Core: Misc/CoreDelegates.h
#pragma once
#include "Delegates/Delegate.h"
#include "CoreGlobals.h"
#include "Containers/UnrealString.h"
class CORE_API FCoreDelegates { public: static FSimpleMulticastDelegate OnPreExit, OnExit, OnEnginePreExit, OnBeginFrame, OnEndFrame, OnFEngineLoopInitComplete, OnAllModuleLoadingPhasesComplete; static FSimpleMulticastDelegate& GetOnPostEngineInit(); };
