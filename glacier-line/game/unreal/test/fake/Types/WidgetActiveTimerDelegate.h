// SlateCore: Types/WidgetActiveTimerDelegate.h
#pragma once
#include "CoreMinimal.h"
enum class EActiveTimerReturnType : uint8 { Stop, Continue }; DECLARE_DELEGATE_RetVal_TwoParams(EActiveTimerReturnType, FWidgetActiveTimerDelegate, double, float);
