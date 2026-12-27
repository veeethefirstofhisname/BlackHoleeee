// Core: Math/Vector2D.h
#pragma once
#include "Math/UnrealMathUtility.h"
#include "Math/IntPoint.h"
#include "Containers/UnrealString.h"
namespace UE::Math {
template <typename T> struct TVector2 {
	static_assert(std::is_floating_point_v<T>, "TVector2 only supports float and double types."); using FReal = T;
	T X, Y;
	static const TVector2 ZeroVector, UnitVector, Unit45Deg;
	static TVector2 Zero() { return TVector2(0, 0); } static TVector2 One() { return TVector2(1, 1); }
	TVector2() {}
	TVector2(T InX, T InY) : X(InX), Y(InY) {}
	explicit TVector2(T InF) : X(InF), Y(InF) {}
	template <typename IntType> explicit TVector2(TIntPoint<IntType> InPos) : X((T)InPos.X), Y((T)InPos.Y) {}
	explicit TVector2(EForceInit) : X(0), Y(0) {}
	explicit TVector2(ENoInit) {}
	explicit TVector2(const TVector<T>& V); explicit TVector2(const TVector4<T>& V);
	template <typename FArg, std::enable_if_t<!std::is_same_v<T, FArg>, int> = 0> explicit TVector2(const TVector2<FArg>& From) : X((T)From.X), Y((T)From.Y) {}
	TVector2 operator+(const TVector2& V) const { return TVector2(X + V.X, Y + V.Y); } TVector2 operator-(const TVector2& V) const { return TVector2(X - V.X, Y - V.Y); } TVector2 operator*(const TVector2& V) const { return TVector2(X * V.X, Y * V.Y); } TVector2 operator/(const TVector2& V) const { return TVector2(X / V.X, Y / V.Y); }
	template <typename FArg, std::enable_if_t<std::is_arithmetic_v<FArg>, int> = 0> TVector2 operator*(FArg Scale) const { return TVector2(X * (T)Scale, Y * (T)Scale); }
	template <typename FArg, std::enable_if_t<std::is_arithmetic_v<FArg>, int> = 0> TVector2 operator/(FArg Scale) const { return TVector2(X / (T)Scale, Y / (T)Scale); }
	TVector2 operator+(T A) const { return TVector2(X + A, Y + A); } TVector2 operator-(T A) const { return TVector2(X - A, Y - A); }
	T operator|(const TVector2& V) const { return X * V.X + Y * V.Y; } T operator^(const TVector2& V) const { return X * V.Y - Y * V.X; }
	bool operator==(const TVector2& V) const { return X == V.X && Y == V.Y; } bool operator<(const TVector2& B) const { return X < B.X && Y < B.Y; } bool operator>(const TVector2& B) const { return X > B.X && Y > B.Y; }
	TVector2 operator-() const { return TVector2(-X, -Y); } TVector2& operator+=(const TVector2& V) { X += V.X; Y += V.Y; return *this; } TVector2& operator-=(const TVector2& V) { X -= V.X; Y -= V.Y; return *this; } TVector2& operator*=(const TVector2& V) { X *= V.X; Y *= V.Y; return *this; }
	template <typename FArg, std::enable_if_t<std::is_arithmetic_v<FArg>, int> = 0> TVector2& operator*=(FArg S) { X *= (T)S; Y *= (T)S; return *this; }
	template <typename FArg, std::enable_if_t<std::is_arithmetic_v<FArg>, int> = 0> TVector2& operator/=(FArg S) { X /= (T)S; Y /= (T)S; return *this; }
	T& operator[](int32 i) { check(i >= 0 && i < 2); return i ? Y : X; } T operator[](int32 i) const { check(i >= 0 && i < 2); return i ? Y : X; }
	static T DotProduct(const TVector2& A, const TVector2& B) { return A | B; } static T CrossProduct(const TVector2& A, const TVector2& B) { return A ^ B; } static T Distance(const TVector2& A, const TVector2& B) { return FMath::Sqrt(DistSquared(A, B)); } static T DistSquared(const TVector2& A, const TVector2& B) { return FMath::Square(B.X - A.X) + FMath::Square(B.Y - A.Y); }
	static TVector2 Max(const TVector2& A, const TVector2& B) { return TVector2(FMath::Max(A.X, B.X), FMath::Max(A.Y, B.Y)); } static TVector2 Min(const TVector2& A, const TVector2& B) { return TVector2(FMath::Min(A.X, B.X), FMath::Min(A.Y, B.Y)); } static TVector2 Clamp(const TVector2& V, const TVector2& A, const TVector2& B) { return TVector2(FMath::Clamp(V.X, A.X, B.X), FMath::Clamp(V.Y, A.Y, B.Y)); }
	bool Equals(const TVector2& V, T Tolerance = UE_KINDA_SMALL_NUMBER) const { return FMath::Abs(X - V.X) <= Tolerance && FMath::Abs(Y - V.Y) <= Tolerance; }
	void Set(T InX, T InY) { X = InX; Y = InY; } T GetMax() const { return FMath::Max(X, Y); } T GetAbsMax() const { return FMath::Max(FMath::Abs(X), FMath::Abs(Y)); } T GetMin() const { return FMath::Min(X, Y); } T Size() const { return FMath::Sqrt(X * X + Y * Y); } T Length() const { return Size(); } T SizeSquared() const { return X * X + Y * Y; } T SquaredLength() const { return SizeSquared(); }
	TVector2 GetRotated(T AngleDeg) const { const T a = FMath::DegreesToRadians(AngleDeg), S = FMath::Sin(a), C = FMath::Cos(a); return TVector2(C * X - S * Y, S * X + C * Y); }
	TVector2 GetSafeNormal(T Tolerance = UE_SMALL_NUMBER) const { const T s = X * X + Y * Y; return s > Tolerance ? *this * FMath::InvSqrt(s) : TVector2(0, 0); } bool Normalize(T Tolerance = UE_SMALL_NUMBER) { const T s = X * X + Y * Y; if (s > Tolerance) { *this *= FMath::InvSqrt(s); return true; } X = Y = 0; return false; }
	bool IsNearlyZero(T Tolerance = UE_KINDA_SMALL_NUMBER) const { return FMath::Abs(X) <= Tolerance && FMath::Abs(Y) <= Tolerance; } bool IsZero() const { return X == 0 && Y == 0; } bool ContainsNaN() const { return !FMath::IsFinite(X) || !FMath::IsFinite(Y); }
	TIntPoint<int32> IntPoint() const { return TIntPoint<int32>(FMath::RoundToInt32(X), FMath::RoundToInt32(Y)); } TVector2 RoundToVector() const { return TVector2(FMath::RoundToFloat(X), FMath::RoundToFloat(Y)); } TVector2 ClampAxes(T A, T B) const { return TVector2(FMath::Clamp(X, A, B), FMath::Clamp(Y, A, B)); } TVector2 GetAbs() const { return TVector2(FMath::Abs(X), FMath::Abs(Y)); } TVector2 GetSignVector() const { return TVector2(X >= 0 ? 1 : -1, Y >= 0 ? 1 : -1); }
	FString ToString() const { return FString::Printf(TEXT("X=%3.3f Y=%3.3f"), X, Y); }
};
template <typename T> const TVector2<T> TVector2<T>::ZeroVector(0, 0);
template <typename T> const TVector2<T> TVector2<T>::UnitVector(1, 1);
template <typename T> const TVector2<T> TVector2<T>::Unit45Deg(UE_INV_SQRT_2, UE_INV_SQRT_2);
template <typename T, typename T2, std::enable_if_t<std::is_arithmetic_v<T2>, int> = 0> TVector2<T> operator*(T2 Scale, const TVector2<T>& V) { return V.operator*(Scale); }
template <typename T> uint32 GetTypeHash(const TVector2<T>& V) { return HashCombineFast(::GetTypeHash(V.X), ::GetTypeHash(V.Y)); }
}
template <typename T, typename T2> auto FMath::GetMappedRangeValueClamped(const UE::Math::TVector2<T>& InputRange, const UE::Math::TVector2<T>& OutputRange, const T2 Value) { const T p = Clamp<T>(static_cast<T>(GetRangePct(InputRange.X, InputRange.Y, static_cast<T>(Value))), 0, 1); return Lerp(OutputRange.X, OutputRange.Y, p); }
template <typename T, typename T2> auto FMath::GetMappedRangeValueUnclamped(const UE::Math::TVector2<T>& InputRange, const UE::Math::TVector2<T>& OutputRange, const T2 Value) { return Lerp(OutputRange.X, OutputRange.Y, static_cast<T>(GetRangePct(InputRange.X, InputRange.Y, static_cast<T>(Value)))); }
