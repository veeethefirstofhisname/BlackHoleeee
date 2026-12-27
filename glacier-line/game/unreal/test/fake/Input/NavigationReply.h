// SlateCore: Input/NavigationReply.h
#pragma once
#include "CoreMinimal.h"
#include "Types/SlateEnums.h"
class SWidget;
class SLATECORE_API FNavigationReply { public: static FNavigationReply Explicit(TSharedPtr<SWidget> InFocusRecipient) { FNavigationReply r(EUINavigationRule::Explicit); r.To = InFocusRecipient; return r; } static FNavigationReply Wrap() { return FNavigationReply(EUINavigationRule::Wrap); } static FNavigationReply Stop() { return FNavigationReply(EUINavigationRule::Stop); } static FNavigationReply Escape() { return FNavigationReply(EUINavigationRule::Escape); } EUINavigationRule GetBoundaryRule() const { return Rule; } const TSharedPtr<SWidget>& GetFocusRecipient() const { return To; } private: explicit FNavigationReply(EUINavigationRule r) : Rule(r) {} EUINavigationRule Rule; TSharedPtr<SWidget> To; };
