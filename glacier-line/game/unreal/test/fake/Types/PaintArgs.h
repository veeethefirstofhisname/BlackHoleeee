// SlateCore: Types/PaintArgs.h
#pragma once
#include "CoreMinimal.h"
class SWidget;
class FPaintArgs { public: FPaintArgs(const SWidget* PaintParent, double InCurrentTime, float InDeltaTime) : Parent(PaintParent), Now(InCurrentTime), Delta(InDeltaTime) {} FPaintArgs WithNewParent(const SWidget* PaintParent) const { return FPaintArgs(PaintParent, Now, Delta); } double GetCurrentTime() const { return Now; } float GetDeltaTime() const { return Delta; } const SWidget* GetPaintParent() const { return Parent; } private: const SWidget* Parent; double Now; float Delta; };
