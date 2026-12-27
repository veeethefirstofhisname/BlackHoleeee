// Core: Math/IntVector.h
#pragma once
#include "Math/IntPoint.h"
namespace UE::Math {
template <typename InIntType> struct TIntVector3 {
	using IntType = InIntType; IntType X, Y, Z;
	static const TIntVector3 ZeroValue, NoneValue;
	TIntVector3() = default;
	TIntVector3(IntType InX, IntType InY, IntType InZ) : X(InX), Y(InY), Z(InZ) {}
	explicit TIntVector3(IntType V) : X(V), Y(V), Z(V) {}
	explicit TIntVector3(FVector InVector);
	explicit TIntVector3(EForceInit) : X(0), Y(0), Z(0) {}
	IntType& operator[](int32 i) { return (&X)[i]; } const IntType& operator[](int32 i) const { return (&X)[i]; }
	bool operator==(const TIntVector3& B) const { return X == B.X && Y == B.Y && Z == B.Z; }
	TIntVector3 operator+(const TIntVector3& B) const { return TIntVector3(X + B.X, Y + B.Y, Z + B.Z); } TIntVector3 operator-(const TIntVector3& B) const { return TIntVector3(X - B.X, Y - B.Y, Z - B.Z); } TIntVector3 operator*(IntType S) const { return TIntVector3(X * S, Y * S, Z * S); } TIntVector3 operator/(IntType S) const { return TIntVector3(X / S, Y / S, Z / S); }
	TIntVector3& operator+=(const TIntVector3& B) { X += B.X; Y += B.Y; Z += B.Z; return *this; }
	bool IsZero() const { return X == 0 && Y == 0 && Z == 0; } IntType GetMax() const { return FMath::Max(FMath::Max(X, Y), Z); } IntType GetMin() const { return FMath::Min(FMath::Min(X, Y), Z); }
	FString ToString() const { return FString::Printf(TEXT("X=%d Y=%d Z=%d"), X, Y, Z); }
};
template <typename T> const TIntVector3<T> TIntVector3<T>::ZeroValue(0, 0, 0);
template <typename T> const TIntVector3<T> TIntVector3<T>::NoneValue(INDEX_NONE, INDEX_NONE, INDEX_NONE);
template <typename T> uint32 GetTypeHash(const TIntVector3<T>& V) { return HashCombine(HashCombine(::GetTypeHash(V.X), ::GetTypeHash(V.Y)), ::GetTypeHash(V.Z)); }
}
