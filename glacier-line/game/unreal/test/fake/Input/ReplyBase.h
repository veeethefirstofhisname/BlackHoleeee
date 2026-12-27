// SlateCore: Input/ReplyBase.h
#pragma once
#include "CoreMinimal.h"
class SWidget;
class FReplyBase { public: bool IsEventHandled() const { return bIsHandled; } const TSharedPtr<SWidget> GetHandler() const { return EventHandler; } protected: FReplyBase(bool InIsHandled) : bIsHandled(InIsHandled) {} bool bIsHandled; TSharedPtr<SWidget> EventHandler; };
