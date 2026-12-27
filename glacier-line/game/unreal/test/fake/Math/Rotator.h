// Core: Math/Rotator.h
#pragma once
#include "Math/UnrealMathUtility.h"
#include "Math/Vector.h"
#include "Containers/UnrealString.h"
namespace UE::Math {
/// degrees. The order of the constructor is pitch (nose up), yaw (turn), roll (tilt to the right)
template <typename T> struct TRotator {
	static_assert(std::is_floating_point_v<T>, "TRotator only supports float and double types."); using FReal = T;
	T Pitch, Yaw, Roll;
	static const TRotator ZeroRotator;
	TRotator() {}
	explicit TRotator(T InF) : Pitch(InF), Yaw(InF), Roll(InF) {}
	TRotator(T InPitch, T InYaw, T InRoll) : Pitch(InPitch), Yaw(InYaw), Roll(InRoll) {}
	explicit TRotator(EForceInit) : Pitch(0), Yaw(0), Roll(0) {}
	CORE_API explicit TRotator(const TQuat<T>& Quat);
	template <typename FArg, std::enable_if_t<!std::is_same_v<T, FArg>, int> = 0> explicit TRotator(const TRotator<FArg>& From) : Pitch((T)From.Pitch), Yaw((T)From.Yaw), Roll((T)From.Roll) {}
	TRotator operator+(const TRotator& R) const { return TRotator(Pitch + R.Pitch, Yaw + R.Yaw, Roll + R.Roll); }
	TRotator operator-(const TRotator& R) const { return TRotator(Pitch - R.Pitch, Yaw - R.Yaw, Roll - R.Roll); }
	template <typename FArg, std::enable_if_t<std::is_arithmetic_v<FArg>, int> = 0> TRotator operator*(FArg S) const { return TRotator(Pitch * (T)S, Yaw * (T)S, Roll * (T)S); }
	template <typename FArg, std::enable_if_t<std::is_arithmetic_v<FArg>, int> = 0> TRotator operator*=(FArg S) { return *this = *this * S; }
	bool operator==(const TRotator& R) const { return Pitch == R.Pitch && Yaw == R.Yaw && Roll == R.Roll; }
	TRotator operator+=(const TRotator& R) { return *this = *this + R; } TRotator operator-=(const TRotator& R) { return *this = *this - R; }
	bool IsNearlyZero(T Tolerance = UE_KINDA_SMALL_NUMBER) const { return FMath::Abs(NormalizeAxis(Pitch)) <= Tolerance && FMath::Abs(NormalizeAxis(Yaw)) <= Tolerance && FMath::Abs(NormalizeAxis(Roll)) <= Tolerance; }
	bool IsZero() const { return ClampAxis(Pitch) == 0 && ClampAxis(Yaw) == 0 && ClampAxis(Roll) == 0; }
	bool Equals(const TRotator& R, T Tolerance = UE_KINDA_SMALL_NUMBER) const { return FMath::Abs(NormalizeAxis(Pitch - R.Pitch)) <= Tolerance && FMath::Abs(NormalizeAxis(Yaw - R.Yaw)) <= Tolerance && FMath::Abs(NormalizeAxis(Roll - R.Roll)) <= Tolerance; }
	TRotator Add(T DeltaPitch, T DeltaYaw, T DeltaRoll) { Yaw += DeltaYaw; Pitch += DeltaPitch; Roll += DeltaRoll; return *this; }
	CORE_API TRotator GetInverse() const; TRotator Clamp() const { return TRotator(ClampAxis(Pitch), ClampAxis(Yaw), ClampAxis(Roll)); }
	TVector<T> Vector() const { T SP, SY, CP, CY; FMath::SinCos(&SP, &CP, FMath::DegreesToRadians(Pitch)); FMath::SinCos(&SY, &CY, FMath::DegreesToRadians(Yaw)); return TVector<T>(CP * CY, CP * SY, SP); }
	CORE_API TQuat<T> Quaternion() const; TVector<T> Euler() const { return TVector<T>(Roll, Pitch, Yaw); } CORE_API TVector<T> RotateVector(const TVector<T>& V) const; CORE_API TVector<T> UnrotateVector(const TVector<T>& V) const;
	TRotator GetNormalized() const { TRotator r = *this; r.Normalize(); return r; } TRotator GetDenormalized() const { return Clamp(); } void Normalize() { Pitch = NormalizeAxis(Pitch); Yaw = NormalizeAxis(Yaw); Roll = NormalizeAxis(Roll); }
	bool ContainsNaN() const { return !FMath::IsFinite(Pitch) || !FMath::IsFinite(Yaw) || !FMath::IsFinite(Roll); }
	FString ToString() const { return FString::Printf(TEXT("P=%f Y=%f R=%f"), Pitch, Yaw, Roll); } FString ToCompactString() const { return FString::Printf(TEXT("R(P=%.2f, Y=%.2f, R=%.2f)"), Pitch, Yaw, Roll); }
	static T ClampAxis(T Angle) { Angle = FMath::Fmod(Angle, (T)360); return Angle < 0 ? Angle + (T)360 : Angle; }
	static T NormalizeAxis(T Angle) { Angle = ClampAxis(Angle); return Angle > (T)180 ? Angle - (T)360 : Angle; }
	static TRotator MakeFromEuler(const TVector<T>& Euler) { return TRotator(Euler.Y, Euler.Z, Euler.X); }
};
template <typename T> const TRotator<T> TRotator<T>::ZeroRotator(0, 0, 0);
template <typename T, typename T2, std::enable_if_t<std::is_arithmetic_v<T2>, int> = 0> TRotator<T> operator*(T2 Scale, const TRotator<T>& R) { return R.operator*(Scale); }
}
inline FRotator FMath::RInterpTo(const FRotator& Current, const FRotator& Target, float DeltaTime, float InterpSpeed) { if (DeltaTime == 0.f || Current == Target) return Current; if (InterpSpeed <= 0.f) return Target; const float S = InterpSpeed * DeltaTime; const FRotator D = (Target - Current).GetNormalized(); if (D.IsNearlyZero()) return Target; return (Current + D * Clamp<float>(S, 0.f, 1.f)).GetNormalized(); }
inline FRotator FMath::RInterpConstantTo(const FRotator& Current, const FRotator& Target, float DeltaTime, float InterpSpeed) { if (DeltaTime == 0.f || Current == Target) return Current; if (InterpSpeed <= 0.f) return Target; const double S = InterpSpeed * DeltaTime; const FRotator D = (Target - Current).GetNormalized(); return (Current + FRotator(Clamp(D.Pitch, -S, S), Clamp(D.Yaw, -S, S), Clamp(D.Roll, -S, S))).GetNormalized(); }
