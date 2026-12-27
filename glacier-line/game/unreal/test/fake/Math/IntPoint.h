// Core: Math/IntPoint.h
#pragma once
#include "Math/UnrealMathUtility.h"
#include "Containers/UnrealString.h"
#include "Templates/TypeHash.h"
namespace UE::Math {
template <typename InIntType> struct TIntPoint {
	using IntType = InIntType; IntType X, Y;
	static const TIntPoint ZeroValue, NoneValue;
	TIntPoint() = default;
	TIntPoint(IntType InX, IntType InY) : X(InX), Y(InY) {}
	TIntPoint(IntType InXY) : X(InXY), Y(InXY) {}
	explicit TIntPoint(EForceInit) : X(0), Y(0) {}
	IntType& operator()(int32 i) { return (&X)[i]; }
	bool operator==(const TIntPoint& B) const { return X == B.X && Y == B.Y; }
	TIntPoint& operator*=(IntType S) { X *= S; Y *= S; return *this; } TIntPoint& operator/=(IntType S) { X /= S; Y /= S; return *this; } TIntPoint& operator+=(const TIntPoint& B) { X += B.X; Y += B.Y; return *this; } TIntPoint& operator-=(const TIntPoint& B) { X -= B.X; Y -= B.Y; return *this; }
	TIntPoint operator*(IntType S) const { return TIntPoint(X * S, Y * S); } TIntPoint operator/(IntType S) const { return TIntPoint(X / S, Y / S); } TIntPoint operator+(const TIntPoint& B) const { return TIntPoint(X + B.X, Y + B.Y); } TIntPoint operator-(const TIntPoint& B) const { return TIntPoint(X - B.X, Y - B.Y); }
	IntType& operator[](IntType i) { check(i >= 0 && i < 2); return i == 0 ? X : Y; } IntType operator[](IntType i) const { check(i >= 0 && i < 2); return i == 0 ? X : Y; }
	TIntPoint ComponentMin(const TIntPoint& B) const { return TIntPoint(FMath::Min(X, B.X), FMath::Min(Y, B.Y)); } TIntPoint ComponentMax(const TIntPoint& B) const { return TIntPoint(FMath::Max(X, B.X), FMath::Max(Y, B.Y)); }
	IntType GetMax() const { return FMath::Max(X, Y); } IntType GetMin() const { return FMath::Min(X, Y); }
	IntType Size() const { return IntType(FMath::Sqrt(double(int64(X) * X + int64(Y) * Y))); } IntType SizeSquared() const { return X * X + Y * Y; }
	FString ToString() const { return FString::Printf(TEXT("X=%d Y=%d"), X, Y); }
};
template <typename T> const TIntPoint<T> TIntPoint<T>::ZeroValue(0, 0);
template <typename T> const TIntPoint<T> TIntPoint<T>::NoneValue(INDEX_NONE, INDEX_NONE);
template <typename T> uint32 GetTypeHash(const TIntPoint<T>& P) { return HashCombine(::GetTypeHash(P.X), ::GetTypeHash(P.Y)); }
}
