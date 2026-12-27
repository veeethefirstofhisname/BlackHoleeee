// SlateCore: Application/ActiveTimerHandle.h
#pragma once
#include "CoreMinimal.h"
#include "Types/WidgetActiveTimerDelegate.h"
class FActiveTimerHandle { public: FActiveTimerHandle(float InExecutionPeriod, FWidgetActiveTimerDelegate InTimerFunction, double InNextExecutionTime) : Period(InExecutionPeriod), Function(InTimerFunction), Next(InNextExecutionTime) {} float Period; FWidgetActiveTimerDelegate Function; double Next; };
