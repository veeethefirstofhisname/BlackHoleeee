// Core: Math/Sphere.h
#pragma once
#include "Math/Box.h"
namespace UE::Math {
template <typename T> struct TSphere {
	using FReal = T; TVector<T> Center; T W;
	TSphere() {}
	TSphere(EForceInit) : Center(0, 0, 0), W(0) {}
	TSphere(TVector<T> InV, T InW) : Center(InV), W(InW) {}
	bool IsInside(const TVector<T>& In, T Tolerance = UE_KINDA_SMALL_NUMBER) const { return (Center - In).SizeSquared() <= FMath::Square(W + Tolerance); } bool Intersects(const TSphere& O, T Tolerance = UE_KINDA_SMALL_NUMBER) const { return (Center - O.Center).SizeSquared() <= FMath::Square(FMath::Max((T)0, O.W + W + Tolerance)); }
	TSphere TransformBy(const TTransform<T>& M) const { return TSphere(M.TransformPosition(Center), M.GetMaximumAxisScale() * W); }
};
}
