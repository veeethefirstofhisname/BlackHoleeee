// Core: Math/Plane.h
#pragma once
#include "Math/Vector4.h"
namespace UE::Math {
template <typename T> struct alignas(16) TPlane : public TVector<T> {
	using TVector<T>::X; using TVector<T>::Y; using TVector<T>::Z; T W;
	TPlane() {}
	TPlane(T InX, T InY, T InZ, T InW) : TVector<T>(InX, InY, InZ), W(InW) {}
	TPlane(TVector<T> InNormal, T InW) : TVector<T>(InNormal), W(InW) {}
	TPlane(TVector<T> InBase, const TVector<T>& InNormal) : TVector<T>(InNormal), W(InBase | InNormal) {}
	T PlaneDot(const TVector<T>& P) const { return X * P.X + Y * P.Y + Z * P.Z - W; }
	TVector<T> GetNormal() const { return TVector<T>(X, Y, Z); }
};
}
