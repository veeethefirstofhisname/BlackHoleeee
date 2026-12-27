// Slate: Framework/Application/NavigationConfig.h
#pragma once
#include "CoreMinimal.h"
#include "InputCoreTypes.h"
#include "Input/Events.h"
class SLATE_API FNavigationConfig : public TSharedFromThis<FNavigationConfig> { public: FNavigationConfig(); virtual ~FNavigationConfig() {} virtual EUINavigation GetNavigationDirectionFromKey(const FKeyEvent& InKeyEvent) const; virtual EUINavigationAction GetNavigationActionFromKey(const FKeyEvent& InKeyEvent) const; bool bTabNavigation = true, bKeyNavigation = true, bAnalogNavigation = true; float AnalogNavigationHorizontalThreshold = .5f, AnalogNavigationVerticalThreshold = .5f; TMap<FKey, EUINavigation> KeyEventRules; }; class SLATE_API FNullNavigationConfig : public FNavigationConfig { public: virtual EUINavigation GetNavigationDirectionFromKey(const FKeyEvent&) const override { return EUINavigation::Invalid; } };
