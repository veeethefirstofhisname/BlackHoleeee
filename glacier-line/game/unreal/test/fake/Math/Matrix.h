// Core: Math/Matrix.h
#pragma once
#include "Math/UnrealMathUtility.h"
#include "Math/Axis.h"
#include "Math/Vector.h"
#include "Math/Vector4.h"
#include "Math/Plane.h"
#include "Math/Rotator.h"
namespace UE::Math {
/// vectors stand on the left: v * A * B is first A, then B. The rows 0 to 2 are the axes, row 3 is the place
template <typename T> struct alignas(16) TMatrix {
	static_assert(std::is_floating_point_v<T>, "TMatrix only supports float and double types."); using FReal = T;
	alignas(16) T M[4][4];
	static const TMatrix Identity;
	TMatrix() {}
	explicit TMatrix(EForceInit) { SetIdentity(); for (int32 i = 0; i < 4; ++i) M[i][i] = 0; }
	TMatrix(const TPlane<T>& InX, const TPlane<T>& InY, const TPlane<T>& InZ, const TPlane<T>& InW) { const TPlane<T>* p[4] = {&InX, &InY, &InZ, &InW}; for (int32 i = 0; i < 4; ++i) { M[i][0] = p[i]->X; M[i][1] = p[i]->Y; M[i][2] = p[i]->Z; M[i][3] = p[i]->W; } }
	TMatrix(const TVector<T>& InX, const TVector<T>& InY, const TVector<T>& InZ, const TVector<T>& InW) { SetAxis(0, InX); SetAxis(1, InY); SetAxis(2, InZ); SetAxis(3, InW); M[0][3] = M[1][3] = M[2][3] = 0; M[3][3] = 1; }
	template <typename FArg, std::enable_if_t<!std::is_same_v<T, FArg>, int> = 0> explicit TMatrix(const TMatrix<FArg>& From) { for (int32 i = 0; i < 4; ++i) for (int32 k = 0; k < 4; ++k) M[i][k] = (T)From.M[i][k]; }
	void SetIdentity() { for (int32 i = 0; i < 4; ++i) for (int32 k = 0; k < 4; ++k) M[i][k] = i == k ? (T)1 : (T)0; }
	TMatrix operator*(const TMatrix& O) const { TMatrix r; for (int32 i = 0; i < 4; ++i) for (int32 k = 0; k < 4; ++k) r.M[i][k] = M[i][0] * O.M[0][k] + M[i][1] * O.M[1][k] + M[i][2] * O.M[2][k] + M[i][3] * O.M[3][k]; return r; }
	void operator*=(const TMatrix& O) { *this = *this * O; }
	TMatrix operator+(const TMatrix& O) const { TMatrix r; for (int32 i = 0; i < 4; ++i) for (int32 k = 0; k < 4; ++k) r.M[i][k] = M[i][k] + O.M[i][k]; return r; }
	TMatrix operator*(T S) const { TMatrix r; for (int32 i = 0; i < 4; ++i) for (int32 k = 0; k < 4; ++k) r.M[i][k] = M[i][k] * S; return r; }
	bool operator==(const TMatrix& O) const { for (int32 i = 0; i < 4; ++i) for (int32 k = 0; k < 4; ++k) if (M[i][k] != O.M[i][k]) return false; return true; }
	bool Equals(const TMatrix& O, T Tolerance = UE_KINDA_SMALL_NUMBER) const { for (int32 i = 0; i < 4; ++i) for (int32 k = 0; k < 4; ++k) if (FMath::Abs(M[i][k] - O.M[i][k]) > Tolerance) return false; return true; }
	TVector4<T> TransformFVector4(const TVector4<T>& V) const { T r[4]; for (int32 k = 0; k < 4; ++k) r[k] = V.X * M[0][k] + V.Y * M[1][k] + V.Z * M[2][k] + V.W * M[3][k]; return TVector4<T>(r[0], r[1], r[2], r[3]); }
	TVector4<T> TransformPosition(const TVector<T>& V) const { return TransformFVector4(TVector4<T>(V, (T)1)); }
	TVector4<T> TransformVector(const TVector<T>& V) const { return TransformFVector4(TVector4<T>(V, (T)0)); }
	TVector<T> InverseTransformPosition(const TVector<T>& V) const { return TVector<T>(InverseFast().TransformPosition(V)); }
	TVector<T> InverseTransformVector(const TVector<T>& V) const { return TVector<T>(InverseFast().TransformVector(V)); }
	TMatrix GetTransposed() const { TMatrix r; for (int32 i = 0; i < 4; ++i) for (int32 k = 0; k < 4; ++k) r.M[i][k] = M[k][i]; return r; }
	T Determinant() const { return M[0][0] * FakeSub(1, 2, 3, 1, 2, 3) - M[1][0] * FakeSub(0, 2, 3, 1, 2, 3) + M[2][0] * FakeSub(0, 1, 3, 1, 2, 3) - M[3][0] * FakeSub(0, 1, 2, 1, 2, 3); }
	T RotDeterminant() const { return M[0][0] * (M[1][1] * M[2][2] - M[1][2] * M[2][1]) - M[1][0] * (M[0][1] * M[2][2] - M[0][2] * M[2][1]) + M[2][0] * (M[0][1] * M[1][2] - M[0][2] * M[1][1]); }
	TMatrix InverseFast() const { TMatrix r; const T d = Determinant(); static constexpr int32 o[4][3] = {{1, 2, 3}, {0, 2, 3}, {0, 1, 3}, {0, 1, 2}}; for (int32 i = 0; i < 4; ++i) for (int32 k = 0; k < 4; ++k) r.M[k][i] = ((i + k) & 1 ? (T)-1 : (T)1) * FakeSub(o[i][0], o[i][1], o[i][2], o[k][0], o[k][1], o[k][2]) / d; return r; }
	TMatrix Inverse() const { if (GetScaledAxis(EAxis::X).IsNearlyZero(UE_SMALL_NUMBER) && GetScaledAxis(EAxis::Y).IsNearlyZero(UE_SMALL_NUMBER) && GetScaledAxis(EAxis::Z).IsNearlyZero(UE_SMALL_NUMBER)) return Identity; const T d = Determinant(); return d == 0 || !FMath::IsFinite(d) ? Identity : InverseFast(); }
	void RemoveScaling(T Tolerance = UE_SMALL_NUMBER) { for (int32 i = 0; i < 3; ++i) { const T s = M[i][0] * M[i][0] + M[i][1] * M[i][1] + M[i][2] * M[i][2], f = s - Tolerance >= 0 ? FMath::InvSqrt(s) : (T)1; for (int32 k = 0; k < 3; ++k) M[i][k] *= f; } }
	TMatrix GetMatrixWithoutScale(T Tolerance = UE_SMALL_NUMBER) const { TMatrix r = *this; r.RemoveScaling(Tolerance); return r; }
	TVector<T> ExtractScaling(T Tolerance = UE_SMALL_NUMBER) { TVector<T> s(0, 0, 0); for (int32 i = 0; i < 3; ++i) { const T q = M[i][0] * M[i][0] + M[i][1] * M[i][1] + M[i][2] * M[i][2]; if (q > Tolerance) { const T l = FMath::Sqrt(q); s[i] = l; for (int32 k = 0; k < 3; ++k) M[i][k] /= l; } } return s; }
	TVector<T> GetScaleVector(T Tolerance = UE_SMALL_NUMBER) const { TMatrix r = *this; return r.ExtractScaling(Tolerance); }
	TMatrix RemoveTranslation() const { TMatrix r = *this; r.M[3][0] = r.M[3][1] = r.M[3][2] = 0; return r; }
	TMatrix ConcatTranslation(const TVector<T>& V) const { TMatrix r = *this; for (int32 i = 0; i < 4; ++i) { r.M[i][0] += M[i][3] * V.X; r.M[i][1] += M[i][3] * V.Y; r.M[i][2] += M[i][3] * V.Z; } return r; }
	bool ContainsNaN() const { for (int32 i = 0; i < 4; ++i) for (int32 k = 0; k < 4; ++k) if (!FMath::IsFinite(M[i][k])) return true; return false; }
	void ScaleTranslation(const TVector<T>& S) { M[3][0] *= S.X; M[3][1] *= S.Y; M[3][2] *= S.Z; }
	T GetMaximumAxisScale() const { return FMath::Sqrt(FMath::Max(GetScaledAxis(EAxis::X).SizeSquared(), FMath::Max(GetScaledAxis(EAxis::Y).SizeSquared(), GetScaledAxis(EAxis::Z).SizeSquared()))); }
	TMatrix ApplyScale(T Scale) const { TMatrix s; s.SetIdentity(); s.M[0][0] = s.M[1][1] = s.M[2][2] = Scale; return s * *this; }
	TVector<T> GetOrigin() const { return TVector<T>(M[3][0], M[3][1], M[3][2]); }
	TVector<T> GetScaledAxis(EAxis::Type Axis) const { const int32 i = Axis == EAxis::X ? 0 : (Axis == EAxis::Y ? 1 : 2); check(Axis != EAxis::None); return TVector<T>(M[i][0], M[i][1], M[i][2]); }
	void GetScaledAxes(TVector<T>& X, TVector<T>& Y, TVector<T>& Z) const { X = GetScaledAxis(EAxis::X); Y = GetScaledAxis(EAxis::Y); Z = GetScaledAxis(EAxis::Z); }
	TVector<T> GetUnitAxis(EAxis::Type Axis) const { return GetScaledAxis(Axis).GetSafeNormal(); }
	void GetUnitAxes(TVector<T>& X, TVector<T>& Y, TVector<T>& Z) const { GetScaledAxes(X, Y, Z); X.Normalize(); Y.Normalize(); Z.Normalize(); }
	void SetAxis(int32 i, const TVector<T>& Axis) { checkSlow(i >= 0 && i <= 2); M[i][0] = Axis.X; M[i][1] = Axis.Y; M[i][2] = Axis.Z; }
	void SetOrigin(const TVector<T>& O) { M[3][0] = O.X; M[3][1] = O.Y; M[3][2] = O.Z; }
	void SetAxes(const TVector<T>* A0 = nullptr, const TVector<T>* A1 = nullptr, const TVector<T>* A2 = nullptr, const TVector<T>* Origin = nullptr) { if (A0) SetAxis(0, *A0); if (A1) SetAxis(1, *A1); if (A2) SetAxis(2, *A2); if (Origin) SetOrigin(*Origin); }
	TVector<T> GetColumn(int32 i) const { return TVector<T>(M[0][i], M[1][i], M[2][i]); }
	CORE_API TRotator<T> Rotator() const; CORE_API TQuat<T> ToQuat() const;
	FString ToString() const { FString r; for (int32 i = 0; i < 4; ++i) r += FString::Printf(TEXT("[%g %g %g %g] "), M[i][0], M[i][1], M[i][2], M[i][3]); return r; }
private: T FakeSub(int32 a, int32 b, int32 c, int32 x, int32 y, int32 z) const { return M[a][x] * (M[b][y] * M[c][z] - M[b][z] * M[c][y]) - M[a][y] * (M[b][x] * M[c][z] - M[b][z] * M[c][x]) + M[a][z] * (M[b][x] * M[c][y] - M[b][y] * M[c][x]); }
};
template <typename T> const TMatrix<T> TMatrix<T>::Identity(TPlane<T>(1, 0, 0, 0), TPlane<T>(0, 1, 0, 0), TPlane<T>(0, 0, 1, 0), TPlane<T>(0, 0, 0, 1));
}
