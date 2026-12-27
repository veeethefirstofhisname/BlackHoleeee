// SlateCore: Layout/PaintGeometry.h
#pragma once
#include "CoreMinimal.h"
#include "Rendering/SlateLayoutTransform.h"
#include "Rendering/SlateRenderTransform.h"
struct SLATECORE_API FPaintGeometry { float DrawScale = 1.f; FPaintGeometry() : Size(ForceInit) {} FPaintGeometry(const FSlateLayoutTransform& t, const FSlateRenderTransform& r, const UE::Slate::FDeprecateVector2DParameter& s, bool bHas) : DrawScale(t.GetScale()), Size(s), Layout(t), Render(r), bTurned(bHas) {} UE::Slate::FDeprecateVector2DResult GetLocalSize() const { return Size; } const FSlateRenderTransform& GetAccumulatedRenderTransform() const { return Render; } const FSlateLayoutTransform& FakeLayout() const { return Layout; } bool HasRenderTransform() const { return bTurned; } private: FVector2f Size; FSlateLayoutTransform Layout; FSlateRenderTransform Render; bool bTurned = false; };
