// SlateCore: Layout/WidgetPath.h
#pragma once
#include "CoreMinimal.h"
#include "Layout/ArrangedChildren.h"
class SLATECORE_API FWidgetPath { public: FWidgetPath() : Widgets(EVisibility::Visible) {} FArrangedChildren Widgets; bool IsValid() const { return Widgets.Num() > 0; } bool ContainsWidget(const SWidget* w) const { for (int32 i = 0; i < Widgets.Num(); ++i) if (&Widgets[i].Widget.Get() == w) return true; return false; } TSharedRef<SWidget> GetLastWidget() const { return Widgets[Widgets.Num() - 1].Widget; } }; class SLATECORE_API FWeakWidgetPath { public: TArray<TWeakPtr<SWidget>> Widgets; bool IsValid() const { return Widgets.Num() > 0; } bool ContainsWidget(const SWidget* w) const { for (const auto& p : Widgets) if (p.HasSameObject(w)) return true; return false; } };
