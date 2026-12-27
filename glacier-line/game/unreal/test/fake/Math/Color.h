// Core: Math/Color.h
#pragma once
#include "Math/UnrealMathUtility.h"
#include "Containers/UnrealString.h"
#include "Templates/TypeHash.h"
enum class EGammaSpace : uint8 { Linear, Pow22, sRGB, Invalid };
/// light as numbers, R, G, B are linear. The constructor from FColor reads the bytes as sRGB
struct FLinearColor {
	union { struct { float R, G, B, A; }; float RGBA[4]; };
	CORE_API static const FLinearColor White, Gray, Black, Transparent, Red, Green, Blue, Yellow;
	FLinearColor() {}
	explicit FLinearColor(EForceInit) : R(0), G(0), B(0), A(0) {}
	constexpr FLinearColor(float InR, float InG, float InB, float InA = 1.0f) : R(InR), G(InG), B(InB), A(InA) {}
	CORE_API FLinearColor(const FColor& Color);
	explicit FLinearColor(const FVector3f& V); explicit FLinearColor(const FVector3d& V); explicit FLinearColor(const FVector4f& V); explicit FLinearColor(const FVector4d& V);
	float& Component(int32 i) { return RGBA[i]; } const float& Component(int32 i) const { return RGBA[i]; }
	FLinearColor operator+(const FLinearColor& C) const { return FLinearColor(R + C.R, G + C.G, B + C.B, A + C.A); } FLinearColor operator-(const FLinearColor& C) const { return FLinearColor(R - C.R, G - C.G, B - C.B, A - C.A); } FLinearColor operator*(const FLinearColor& C) const { return FLinearColor(R * C.R, G * C.G, B * C.B, A * C.A); } FLinearColor operator/(const FLinearColor& C) const { return FLinearColor(R / C.R, G / C.G, B / C.B, A / C.A); }
	FLinearColor operator*(float S) const { return FLinearColor(R * S, G * S, B * S, A * S); } FLinearColor operator/(float S) const { return *this * (1.f / S); } FLinearColor& operator+=(const FLinearColor& C) { return *this = *this + C; } FLinearColor& operator-=(const FLinearColor& C) { return *this = *this - C; } FLinearColor& operator*=(const FLinearColor& C) { return *this = *this * C; } FLinearColor& operator*=(float S) { return *this = *this * S; } FLinearColor& operator/=(float S) { return *this = *this / S; }
	bool operator==(const FLinearColor& C) const { return R == C.R && G == C.G && B == C.B && A == C.A; } bool Equals(const FLinearColor& C, float Tol = UE_KINDA_SMALL_NUMBER) const { return FMath::Abs(R - C.R) < Tol && FMath::Abs(G - C.G) < Tol && FMath::Abs(B - C.B) < Tol && FMath::Abs(A - C.A) < Tol; }
	FLinearColor GetClamped(float InMin = 0.0f, float InMax = 1.0f) const { return FLinearColor(FMath::Clamp(R, InMin, InMax), FMath::Clamp(G, InMin, InMax), FMath::Clamp(B, InMin, InMax), FMath::Clamp(A, InMin, InMax)); } FLinearColor CopyWithNewOpacity(float NewOpacity) const { return FLinearColor(R, G, B, NewOpacity); }
	CORE_API FColor ToFColorSRGB() const; CORE_API FColor ToFColor(const bool bSRGB) const; CORE_API FColor QuantizeRound() const; CORE_API static FLinearColor FromSRGBColor(const FColor& Color); CORE_API FLinearColor Desaturate(float Desaturation) const; CORE_API FLinearColor LinearRGBToHSV() const; CORE_API FLinearColor HSVToLinearRGB() const; CORE_API static FLinearColor MakeFromColorTemperature(float Temp); CORE_API static FLinearColor MakeFromHSV8(uint8 H, uint8 S, uint8 V);
	float GetLuminance() const { return R * .3f + G * .59f + B * .11f; } float GetMax() const { return FMath::Max(FMath::Max(FMath::Max(R, G), B), A); } float GetMin() const { return FMath::Min(FMath::Min(FMath::Min(R, G), B), A); } bool IsAlmostBlack() const { return FMath::Square(R) < UE_DELTA && FMath::Square(G) < UE_DELTA && FMath::Square(B) < UE_DELTA; }
	FString ToString() const { return FString::Printf(TEXT("(R=%f,G=%f,B=%f,A=%f)"), R, G, B, A); }
};
inline FLinearColor operator*(float S, const FLinearColor& C) { return C.operator*(S); }
struct FColor {
	union { struct { uint8 B, G, R, A; }; uint32 Bits; };
	CORE_API static const FColor White, Black, Transparent, Red, Green, Blue, Yellow, Cyan, Magenta, Orange, Purple, Turquoise, Silver, Emerald;
	FColor() {}
	explicit FColor(EForceInit) : Bits(0) {}
	constexpr FColor(uint8 InR, uint8 InG, uint8 InB, uint8 InA = 255) : B(InB), G(InG), R(InR), A(InA) {}
	explicit FColor(uint32 InColor) : Bits(InColor) {}
	uint32& DWColor() { return Bits; } const uint32& DWColor() const { return Bits; } bool operator==(const FColor& C) const { return Bits == C.Bits; } FColor WithAlpha(uint8 Alpha) const { return FColor(R, G, B, Alpha); }
	CORE_API static FColor FromHex(const FString& HexString); FString ToHex() const { return FString::Printf(TEXT("%02X%02X%02X%02X"), R, G, B, A); } FString ToString() const { return FString::Printf(TEXT("(R=%i,G=%i,B=%i,A=%i)"), R, G, B, A); } FLinearColor ReinterpretAsLinear() const { return FLinearColor(R / 255.f, G / 255.f, B / 255.f, A / 255.f); } uint32 ToPackedARGB() const { return ((uint32)A << 24) | ((uint32)R << 16) | ((uint32)G << 8) | (uint32)B; }
};
inline uint32 GetTypeHash(const FColor& C) { return C.Bits; }
inline uint32 GetTypeHash(const FLinearColor& C) { return HashCombine(HashCombine(GetTypeHash(C.R), GetTypeHash(C.G)), HashCombine(GetTypeHash(C.B), GetTypeHash(C.A))); }
inline FLinearColor FMath::CInterpTo(const FLinearColor& Current, const FLinearColor& Target, float DeltaTime, float InterpSpeed) { if (InterpSpeed <= 0.f) return Target; return Current + (Target - Current) * Clamp<float>(DeltaTime * InterpSpeed, 0.f, 1.f); }
#include "Math/Vector4.h"
inline FLinearColor::FLinearColor(const FVector3f& V) : R(V.X), G(V.Y), B(V.Z), A(1.f) {}
inline FLinearColor::FLinearColor(const FVector3d& V) : R((float)V.X), G((float)V.Y), B((float)V.Z), A(1.f) {}
inline FLinearColor::FLinearColor(const FVector4f& V) : R(V.X), G(V.Y), B(V.Z), A(V.W) {}
inline FLinearColor::FLinearColor(const FVector4d& V) : R((float)V.X), G((float)V.Y), B((float)V.Z), A((float)V.W) {}
namespace UE::Math { template <typename T> TVector<T>::TVector(const FLinearColor& C) : X((T)C.R), Y((T)C.G), Z((T)C.B) {} template <typename T> TVector4<T>::TVector4(const FLinearColor& C) : X((T)C.R), Y((T)C.G), Z((T)C.B), W((T)C.A) {} }
