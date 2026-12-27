// CoreUObject: UObject/CoreNet.h
#pragma once
#include "CoreTypes.h"
#include "UObject/CoreNetTypes.h"
class FLifetimeProperty { public: uint16 RepIndex = 0; ELifetimeCondition Condition = COND_None; ELifetimeRepNotifyCondition RepNotifyCondition = REPNOTIFY_OnChanged; FLifetimeProperty() {} FLifetimeProperty(int32 i) : RepIndex((uint16)i) {} FLifetimeProperty(int32 i, ELifetimeCondition c, ELifetimeRepNotifyCondition n = REPNOTIFY_OnChanged) : RepIndex((uint16)i), Condition(c), RepNotifyCondition(n) {} bool operator==(const FLifetimeProperty& o) const { return RepIndex == o.RepIndex; } };
