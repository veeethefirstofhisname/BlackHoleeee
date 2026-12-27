// Core: Math/QuatRotationTranslationMatrix.h
#pragma once
#include "Math/Quat.h"
namespace UE::Math {
template <typename T> struct TQuatRotationTranslationMatrix : public TMatrix<T> {
	TQuatRotationTranslationMatrix(const TQuat<T>& Q, const TVector<T>& Origin) {
		checkfSlow(Q.IsNormalized(), TEXT("Q must be normalized"));
		const T x2 = Q.X + Q.X, y2 = Q.Y + Q.Y, z2 = Q.Z + Q.Z, xx = Q.X * x2, xy = Q.X * y2, xz = Q.X * z2, yy = Q.Y * y2, yz = Q.Y * z2, zz = Q.Z * z2, wx = Q.W * x2, wy = Q.W * y2, wz = Q.W * z2; auto& m = this->M;
		m[0][0] = (T)1 - (yy + zz); m[1][0] = xy - wz; m[2][0] = xz + wy; m[3][0] = Origin.X; m[0][1] = xy + wz; m[1][1] = (T)1 - (xx + zz); m[2][1] = yz - wx; m[3][1] = Origin.Y; m[0][2] = xz - wy; m[1][2] = yz + wx; m[2][2] = (T)1 - (xx + yy); m[3][2] = Origin.Z; m[0][3] = m[1][3] = m[2][3] = 0; m[3][3] = 1;
	}
	static TMatrix<T> Make(const TQuat<T>& Q, const TVector<T>& Origin) { return TQuatRotationTranslationMatrix(Q, Origin); }
};
template <typename T> struct TQuatRotationMatrix : public TQuatRotationTranslationMatrix<T> { TQuatRotationMatrix(const TQuat<T>& Q) : TQuatRotationTranslationMatrix<T>(Q, TVector<T>::ZeroVector) {} static TMatrix<T> Make(const TQuat<T>& Q) { return TQuatRotationMatrix(Q); } };
}
using FQuatRotationTranslationMatrix = UE::Math::TQuatRotationTranslationMatrix<double>; using FQuatRotationMatrix = UE::Math::TQuatRotationMatrix<double>;
