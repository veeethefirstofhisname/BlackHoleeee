// SlateCore: Types/SlateStructs.h
#pragma once
#include "CoreMinimal.h"
#include "Misc/Attribute.h"
#include "Types/SlateVector2.h"
/// a size that may be missing
struct FOptionalSize { FOptionalSize() : Size(Unspecified) {} FOptionalSize(const float SpecifiedSize) : Size(SpecifiedSize) {} bool IsSet() const { return Size != Unspecified; } float Get() const { return Size; } bool operator==(const FOptionalSize& o) const { return Size == o.Size; } private: static constexpr float Unspecified = -1.f; float Size; };
struct FSizeParam { enum ESizeRule : int { SizeRule_Auto, SizeRule_Stretch, SizeRule_StretchContent }; ESizeRule SizeRule; TAttribute<float> Value; protected: FSizeParam(ESizeRule InTypeOfSize, const TAttribute<float>& InValue) : SizeRule(InTypeOfSize), Value(InValue) {} };
struct FStretch : public FSizeParam { FStretch(const TAttribute<float>& StretchAmount) : FSizeParam(SizeRule_Stretch, StretchAmount) {} FStretch() : FSizeParam(SizeRule_Stretch, 1.0f) {} }; struct FAuto : public FSizeParam { FAuto() : FSizeParam(SizeRule_Auto, 0.0f) {} };
