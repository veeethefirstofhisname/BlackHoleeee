// Core: Containers/Ticker.h
#pragma once
#include "Delegates/Delegate.h"
#include "Templates/Function.h"
DECLARE_DELEGATE_RetVal_OneParam(bool, FTickerDelegate, float)
/// calls a function in every frame, also between two levels. return false = that was the last time
class CORE_API FTSTicker { public: struct FElement; using FDelegateHandle = TWeakPtr<FElement>; static FTSTicker& GetCoreTicker(); FDelegateHandle AddTicker(const FTickerDelegate& InDelegate, float InDelay = 0.0f); FDelegateHandle AddTicker(const TCHAR* InName, float InDelay, TFunction<bool(float)> Function); static bool RemoveTicker(FDelegateHandle Handle); void Tick(float DeltaTime); private: TArray<TSharedPtr<FElement>> List; };
