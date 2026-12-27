// Core: Math/Vector4.h
#pragma once
#include "Math/Vector.h"
namespace UE::Math {
template <typename T> struct alignas(16) TVector4 {
	using FReal = T; T X, Y, Z, W;
	TVector4(const TVector<T>& InVector) : X(InVector.X), Y(InVector.Y), Z(InVector.Z), W((T)1) {}
	template <typename FArg, std::enable_if_t<std::is_arithmetic_v<FArg>, int> = 0> TVector4(const TVector<T>& InVector, FArg InW) : X(InVector.X), Y(InVector.Y), Z(InVector.Z), W((T)InW) {}
	explicit TVector4(T InX = (T)0, T InY = (T)0, T InZ = (T)0, T InW = (T)1) : X(InX), Y(InY), Z(InZ), W(InW) {}
	explicit TVector4(TVector2<T> InXY, TVector2<T> InZW) : X(InXY.X), Y(InXY.Y), Z(InZW.X), W(InZW.Y) {}
	TVector4(const FLinearColor& InColor);
	explicit TVector4(EForceInit) : X(0), Y(0), Z(0), W(0) {}
	template <typename FArg, std::enable_if_t<!std::is_same_v<T, FArg>, int> = 0> explicit TVector4(const TVector4<FArg>& From) : X((T)From.X), Y((T)From.Y), Z((T)From.Z), W((T)From.W) {}
	T& operator[](int32 i) { check(i >= 0 && i < 4); return (&X)[i]; } T operator[](int32 i) const { check(i >= 0 && i < 4); return (&X)[i]; }
	TVector4 operator-() const { return TVector4(-X, -Y, -Z, -W); } TVector4 operator+(const TVector4& V) const { return TVector4(X + V.X, Y + V.Y, Z + V.Z, W + V.W); } TVector4 operator-(const TVector4& V) const { return TVector4(X - V.X, Y - V.Y, Z - V.Z, W - V.W); } TVector4 operator*(const TVector4& V) const { return TVector4(X * V.X, Y * V.Y, Z * V.Z, W * V.W); }
	template <typename FArg, std::enable_if_t<std::is_arithmetic_v<FArg>, int> = 0> TVector4 operator*(FArg S) const { return TVector4(X * (T)S, Y * (T)S, Z * (T)S, W * (T)S); }
	template <typename FArg, std::enable_if_t<std::is_arithmetic_v<FArg>, int> = 0> TVector4 operator/(FArg S) const { return TVector4(X / (T)S, Y / (T)S, Z / (T)S, W / (T)S); }
	bool operator==(const TVector4& V) const { return X == V.X && Y == V.Y && Z == V.Z && W == V.W; }
	void Set(T InX, T InY, T InZ, T InW) { X = InX; Y = InY; Z = InZ; W = InW; } bool Equals(const TVector4& V, T Tol = UE_KINDA_SMALL_NUMBER) const { return FMath::Abs(X - V.X) <= Tol && FMath::Abs(Y - V.Y) <= Tol && FMath::Abs(Z - V.Z) <= Tol && FMath::Abs(W - V.W) <= Tol; }
	T Size3() const { return FMath::Sqrt(X * X + Y * Y + Z * Z); } T Size() const { return FMath::Sqrt(X * X + Y * Y + Z * Z + W * W); } FString ToString() const { return FString::Printf(TEXT("X=%3.3f Y=%3.3f Z=%3.3f W=%3.3f"), X, Y, Z, W); }
	static TVector4 Zero() { return TVector4(0, 0, 0, 0); } static TVector4 One() { return TVector4(1, 1, 1, 1); }
};
template <typename T> T Dot3(const TVector4<T>& A, const TVector4<T>& B) { return A.X * B.X + A.Y * B.Y + A.Z * B.Z; }
template <typename T> TVector<T>::TVector(const TVector4<T>& V) : X(V.X), Y(V.Y), Z(V.Z) {}
template <typename T> TVector2<T>::TVector2(const TVector4<T>& V) : X(V.X), Y(V.Y) {}
}
