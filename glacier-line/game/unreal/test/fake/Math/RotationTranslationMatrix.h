// Core: Math/RotationTranslationMatrix.h
#pragma once
#include "Math/Matrix.h"
namespace UE::Math {
template <typename T> struct TRotationTranslationMatrix : public TMatrix<T> {
	TRotationTranslationMatrix(const TRotator<T>& Rot, const TVector<T>& Origin) {
		T SP, SY, SR, CP, CY, CR; FMath::SinCos(&SP, &CP, FMath::DegreesToRadians(Rot.Pitch)); FMath::SinCos(&SY, &CY, FMath::DegreesToRadians(Rot.Yaw)); FMath::SinCos(&SR, &CR, FMath::DegreesToRadians(Rot.Roll)); auto& m = this->M;
		m[0][0] = CP * CY; m[0][1] = CP * SY; m[0][2] = SP; m[0][3] = 0; m[1][0] = SR * SP * CY - CR * SY; m[1][1] = SR * SP * SY + CR * CY; m[1][2] = -SR * CP; m[1][3] = 0;
		m[2][0] = -(CR * SP * CY + SR * SY); m[2][1] = CY * SR - CR * SP * SY; m[2][2] = CR * CP; m[2][3] = 0; m[3][0] = Origin.X; m[3][1] = Origin.Y; m[3][2] = Origin.Z; m[3][3] = 1;
	}
	static TMatrix<T> Make(const TRotator<T>& Rot, const TVector<T>& Origin) { return TRotationTranslationMatrix(Rot, Origin); }
};
}
using FRotationTranslationMatrix = UE::Math::TRotationTranslationMatrix<double>;
