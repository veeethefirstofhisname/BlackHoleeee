// Core: Math/RotationMatrix.h
#pragma once
#include "Math/RotationTranslationMatrix.h"
namespace UE::Math {
template <typename T> struct TRotationMatrix : public TRotationTranslationMatrix<T> {
	using V3 = TVector<T>;
	TRotationMatrix(const TRotator<T>& Rot) : TRotationTranslationMatrix<T>(Rot, V3::ZeroVector) {}
	static TMatrix<T> Make(const TRotator<T>& Rot) { return TRotationMatrix(Rot); } CORE_API static TMatrix<T> Make(const TQuat<T>& Rot);
	// the first axis is kept exactly, the second one as near as possible
	static TMatrix<T> MakeFromX(const V3& A) { const V3 x = A.GetSafeNormal(), y = (FakeUp(x) ^ x).GetSafeNormal(), z = x ^ y; return TMatrix<T>(x, y, z, V3::ZeroVector); }
	static TMatrix<T> MakeFromY(const V3& A) { const V3 y = A.GetSafeNormal(), z = (FakeUp(y) ^ y).GetSafeNormal(), x = y ^ z; return TMatrix<T>(x, y, z, V3::ZeroVector); }
	static TMatrix<T> MakeFromZ(const V3& A) { const V3 z = A.GetSafeNormal(), x = (FakeUp(z) ^ z).GetSafeNormal(), y = z ^ x; return TMatrix<T>(x, y, z, V3::ZeroVector); }
	static TMatrix<T> MakeFromXY(const V3& X, const V3& Y) { const V3 x = X.GetSafeNormal(), z = (x ^ FakeOther(x, Y)).GetSafeNormal(), y = z ^ x; return TMatrix<T>(x, y, z, V3::ZeroVector); }
	static TMatrix<T> MakeFromXZ(const V3& X, const V3& Z) { const V3 x = X.GetSafeNormal(), y = (FakeOther(x, Z) ^ x).GetSafeNormal(), z = x ^ y; return TMatrix<T>(x, y, z, V3::ZeroVector); }
	static TMatrix<T> MakeFromYX(const V3& Y, const V3& X) { const V3 y = Y.GetSafeNormal(), z = (FakeOther(y, X) ^ y).GetSafeNormal(), x = y ^ z; return TMatrix<T>(x, y, z, V3::ZeroVector); }
	static TMatrix<T> MakeFromYZ(const V3& Y, const V3& Z) { const V3 y = Y.GetSafeNormal(), x = (y ^ FakeOther(y, Z)).GetSafeNormal(), z = x ^ y; return TMatrix<T>(x, y, z, V3::ZeroVector); }
	static TMatrix<T> MakeFromZX(const V3& Z, const V3& X) { const V3 z = Z.GetSafeNormal(), y = (z ^ FakeOther(z, X)).GetSafeNormal(), x = y ^ z; return TMatrix<T>(x, y, z, V3::ZeroVector); }
	static TMatrix<T> MakeFromZY(const V3& Z, const V3& Y) { const V3 z = Z.GetSafeNormal(), x = (FakeOther(z, Y) ^ z).GetSafeNormal(), y = z ^ x; return TMatrix<T>(x, y, z, V3::ZeroVector); }
private:
	static V3 FakeUp(const V3& n) { return FMath::Abs(n.Z) < ((T)1 - (T)UE_KINDA_SMALL_NUMBER) ? V3(0, 0, 1) : V3(1, 0, 0); }
	static V3 FakeOther(const V3& n, const V3& B) { const V3 b = B.GetSafeNormal(); return FMath::IsNearlyEqual(FMath::Abs(n | b), (T)1) ? FakeUp(n) : b; }
};
}
using FRotationMatrix = UE::Math::TRotationMatrix<double>;
