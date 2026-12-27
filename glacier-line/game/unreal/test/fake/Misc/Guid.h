// Core: Misc/Guid.h
#pragma once
#include "Containers/UnrealString.h"
enum class EGuidFormats { Digits, DigitsLower, DigitsWithHyphens, DigitsWithHyphensLower, DigitsWithHyphensInBraces, DigitsWithHyphensInParentheses, HexValuesInBraces, UniqueObjectGuid, Short, Base36Encoded };
struct FGuid { uint32 A, B, C, D; FGuid() : A(0), B(0), C(0), D(0) {} FGuid(uint32 InA, uint32 InB, uint32 InC, uint32 InD) : A(InA), B(InB), C(InC), D(InD) {} bool operator==(const FGuid& O) const { return A == O.A && B == O.B && C == O.C && D == O.D; } bool IsValid() const { return (A | B | C | D) != 0; } void Invalidate() { A = B = C = D = 0; } FString ToString(EGuidFormats = EGuidFormats::Digits) const { return FString::Printf(TEXT("%08X%08X%08X%08X"), A, B, C, D); } CORE_API static FGuid NewGuid(); friend uint32 GetTypeHash(const FGuid& G) { return G.A ^ G.B ^ G.C ^ G.D; } };
