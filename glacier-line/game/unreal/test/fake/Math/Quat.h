// Core: Math/Quat.h
#pragma once
#include "Math/UnrealMathUtility.h"
#include "Math/Vector.h"
#include "Math/Rotator.h"
#include "Math/Matrix.h"
namespace UE::Math {
/// (A * B) turns first by B, then by A: the other way round than matrices and FTransform
template <typename T> struct alignas(16) TQuat {
	static_assert(std::is_floating_point_v<T>, "TQuat only supports float and double types."); using FReal = T;
	T X, Y, Z, W;
	static const TQuat Identity;
	TQuat() {}
	explicit TQuat(EForceInit) : X(0), Y(0), Z(0), W(0) {}
	TQuat(T InX, T InY, T InZ, T InW) : X(InX), Y(InY), Z(InZ), W(InW) {}
	explicit TQuat(const TRotator<T>& R) { *this = R.Quaternion(); }
	explicit TQuat(const TMatrix<T>& Mat) {
		const auto& M = Mat.M; if (Mat.GetScaledAxis(EAxis::X).IsNearlyZero() || Mat.GetScaledAxis(EAxis::Y).IsNearlyZero() || Mat.GetScaledAxis(EAxis::Z).IsNearlyZero()) { *this = Identity; return; }
#if !UE_BUILD_SHIPPING
		if (!ensureMsgf(FMath::Abs((T)1 - Mat.GetScaledAxis(EAxis::X).SizeSquared()) <= UE_KINDA_SMALL_NUMBER && FMath::Abs((T)1 - Mat.GetScaledAxis(EAxis::Y).SizeSquared()) <= UE_KINDA_SMALL_NUMBER && FMath::Abs((T)1 - Mat.GetScaledAxis(EAxis::Z).SizeSquared()) <= UE_KINDA_SMALL_NUMBER, TEXT("FQuat(FMatrix): the matrix has a scale, take it out first"))) { *this = Identity; return; }
#endif
		const T tr = M[0][0] + M[1][1] + M[2][2];
		if (tr > 0) { const T i = FMath::InvSqrt(tr + (T)1); W = (T).5 * ((T)1 / i); const T s = (T).5 * i; X = (M[1][2] - M[2][1]) * s; Y = (M[2][0] - M[0][2]) * s; Z = (M[0][1] - M[1][0]) * s; }
		else { int32 i = 0; if (M[1][1] > M[0][0]) i = 1; if (M[2][2] > M[i][i]) i = 2; const int32 j = (i + 1) % 3, k = (j + 1) % 3; const T a = FMath::InvSqrt(M[i][i] - M[j][j] - M[k][k] + (T)1); T q[4]; q[i] = (T).5 * ((T)1 / a); const T s = (T).5 * a; q[3] = (M[j][k] - M[k][j]) * s; q[j] = (M[i][j] + M[j][i]) * s; q[k] = (M[i][k] + M[k][i]) * s; X = q[0]; Y = q[1]; Z = q[2]; W = q[3]; }
	}
	TQuat(TVector<T> Axis, T AngleRad) { T s, c; FMath::SinCos(&s, &c, (T).5 * AngleRad); X = s * Axis.X; Y = s * Axis.Y; Z = s * Axis.Z; W = c; }
	template <typename FArg, std::enable_if_t<!std::is_same_v<T, FArg>, int> = 0> explicit TQuat(const TQuat<FArg>& From) : X((T)From.X), Y((T)From.Y), Z((T)From.Z), W((T)From.W) {}
	TQuat operator+(const TQuat& Q) const { return TQuat(X + Q.X, Y + Q.Y, Z + Q.Z, W + Q.W); } TQuat operator-(const TQuat& Q) const { return TQuat(X - Q.X, Y - Q.Y, Z - Q.Z, W - Q.W); } TQuat operator-() const { return TQuat(-X, -Y, -Z, -W); }
	TQuat operator*(const TQuat& B) const { return TQuat(W * B.X + X * B.W + Y * B.Z - Z * B.Y, W * B.Y - X * B.Z + Y * B.W + Z * B.X, W * B.Z + X * B.Y - Y * B.X + Z * B.W, W * B.W - X * B.X - Y * B.Y - Z * B.Z); }
	TQuat operator*=(const TQuat& Q) { return *this = *this * Q; }
	TVector<T> operator*(const TVector<T>& V) const { return RotateVector(V); }
	TMatrix<T> operator*(const TMatrix<T>& M) const { TMatrix<T> r; TQuat Inv = Inverse(); for (int32 i = 0; i < 4; ++i) { const TQuat q(M.M[i][0], M.M[i][1], M.M[i][2], M.M[i][3]), v = (*this * q) * Inv; r.M[i][0] = v.X; r.M[i][1] = v.Y; r.M[i][2] = v.Z; r.M[i][3] = v.W; } return r; }
	template <typename FArg, std::enable_if_t<std::is_arithmetic_v<FArg>, int> = 0> TQuat operator*(const FArg S) const { return TQuat(X * (T)S, Y * (T)S, Z * (T)S, W * (T)S); }
	template <typename FArg, std::enable_if_t<std::is_arithmetic_v<FArg>, int> = 0> TQuat operator/(const FArg S) const { return *this * ((T)1 / (T)S); }
	T operator|(const TQuat& Q) const { return X * Q.X + Y * Q.Y + Z * Q.Z + W * Q.W; }
	bool operator==(const TQuat& Q) const { return X == Q.X && Y == Q.Y && Z == Q.Z && W == Q.W; }
	bool Equals(const TQuat& Q, T Tol = UE_KINDA_SMALL_NUMBER) const { return (FMath::Abs(X - Q.X) <= Tol && FMath::Abs(Y - Q.Y) <= Tol && FMath::Abs(Z - Q.Z) <= Tol && FMath::Abs(W - Q.W) <= Tol) || (FMath::Abs(X + Q.X) <= Tol && FMath::Abs(Y + Q.Y) <= Tol && FMath::Abs(Z + Q.Z) <= Tol && FMath::Abs(W + Q.W) <= Tol); }
	bool IsIdentity(T Tolerance = UE_SMALL_NUMBER) const { return Equals(Identity, Tolerance); }
	void Normalize(T Tolerance = UE_SMALL_NUMBER) { const T s = SizeSquared(); if (s >= Tolerance) *this = *this * FMath::InvSqrt(s); else *this = Identity; }
	TQuat GetNormalized(T Tolerance = UE_SMALL_NUMBER) const { TQuat r = *this; r.Normalize(Tolerance); return r; }
	bool IsNormalized() const { return FMath::Abs((T)1 - SizeSquared()) < UE_THRESH_QUAT_NORMALIZED; } T Size() const { return FMath::Sqrt(SizeSquared()); } T SizeSquared() const { return X * X + Y * Y + Z * Z + W * W; }
	T GetAngle() const { return (T)2 * FMath::Acos(W); } void ToAxisAndAngle(TVector<T>& Axis, float& Angle) const { Angle = (float)GetAngle(); Axis = GetRotationAxis(); } void ToAxisAndAngle(TVector<T>& Axis, double& Angle) const { Angle = (double)GetAngle(); Axis = GetRotationAxis(); }
	TVector<T> GetRotationAxis() const { const T s = FMath::Sqrt(FMath::Max((T)1 - W * W, (T)0)); return s >= UE_KINDA_SMALL_NUMBER ? TVector<T>(X / s, Y / s, Z / s) : TVector<T>(1, 0, 0); }
	TVector<T> RotateVector(TVector<T> V) const { const TVector<T> Q(X, Y, Z), TT = (Q ^ V) * (T)2; return V + TT * W + (Q ^ TT); }
	TVector<T> UnrotateVector(TVector<T> V) const { const TVector<T> Q(-X, -Y, -Z), TT = (Q ^ V) * (T)2; return V + TT * W + (Q ^ TT); }
	TQuat Inverse() const { return TQuat(-X, -Y, -Z, W); }
	void EnforceShortestArcWith(const TQuat& Q) { if ((*this | Q) < 0) *this = -*this; }
	TVector<T> GetAxisX() const { return RotateVector(TVector<T>(1, 0, 0)); } TVector<T> GetAxisY() const { return RotateVector(TVector<T>(0, 1, 0)); } TVector<T> GetAxisZ() const { return RotateVector(TVector<T>(0, 0, 1)); } TVector<T> GetForwardVector() const { return GetAxisX(); } TVector<T> GetRightVector() const { return GetAxisY(); } TVector<T> GetUpVector() const { return GetAxisZ(); } TVector<T> Vector() const { return GetAxisX(); }
	TRotator<T> Rotator() const {
		const T S = Z * X - W * Y, YawY = (T)2 * (W * Z + X * Y), YawX = (T)1 - (T)2 * (Y * Y + Z * Z), Lim = (T)0.4999995, D = (T)(180.0 / UE_DOUBLE_PI); T p, y = FMath::Atan2(YawY, YawX) * D, r;
		if (S < -Lim) { p = -90; r = TRotator<T>::NormalizeAxis(-y - (T)2 * FMath::Atan2(X, W) * D); } else if (S > Lim) { p = 90; r = TRotator<T>::NormalizeAxis(y - (T)2 * FMath::Atan2(X, W) * D); } else { p = FMath::FastAsin((T)2 * S) * D; r = FMath::Atan2((T)-2 * (W * X + Y * Z), (T)1 - (T)2 * (X * X + Y * Y)) * D; } return TRotator<T>(p, y, r);
	}
	TVector<T> Euler() const { return Rotator().Euler(); } static TQuat MakeFromEuler(const TVector<T>& E) { return TRotator<T>::MakeFromEuler(E).Quaternion(); } static TQuat MakeFromRotator(const TRotator<T>& R) { return R.Quaternion(); }
	CORE_API TMatrix<T> ToMatrix() const; T AngularDistance(const TQuat& Q) const { const T d = X * Q.X + Y * Q.Y + Z * Q.Z + W * Q.W; return FMath::Acos((T)2 * d * d - (T)1); } bool ContainsNaN() const { return !FMath::IsFinite(X) || !FMath::IsFinite(Y) || !FMath::IsFinite(Z) || !FMath::IsFinite(W); }
	FString ToString() const { return FString::Printf(TEXT("X=%.9f Y=%.9f Z=%.9f W=%.9f"), X, Y, Z, W); }
	static TQuat FindBetween(const TVector<T>& A, const TVector<T>& B) { return FindBetweenVectors(A, B); } static TQuat FindBetweenNormals(const TVector<T>& A, const TVector<T>& B) { return FakeBetween(A, B, 1); } static TQuat FindBetweenVectors(const TVector<T>& A, const TVector<T>& B) { return FakeBetween(A, B, FMath::Sqrt(A.SizeSquared() * B.SizeSquared())); }
	static TQuat FastLerp(const TQuat& A, const TQuat& B, const T Alpha) { const T d = A | B, b = d >= 0 ? (T)1 : (T)-1; return B * Alpha + A * (b * ((T)1 - Alpha)); }
	static TQuat Slerp_NotNormalized(const TQuat& A, const TQuat& B, T S) { const T c0 = A | B, c = c0 >= 0 ? c0 : -c0; T a, b; if (c < (T)0.9999) { const T o = FMath::Acos(c), i = (T)1 / FMath::Sin(o); a = FMath::Sin(((T)1 - S) * o) * i; b = FMath::Sin(S * o) * i; } else { a = (T)1 - S; b = S; } if (c0 < 0) b = -b; return A * a + B * b; }
	static TQuat Slerp(const TQuat& A, const TQuat& B, T S) { return Slerp_NotNormalized(A, B, S).GetNormalized(); }
private: static TQuat FakeBetween(const TVector<T>& A, const TVector<T>& B, T NormAB) { T w = NormAB + (A | B); TQuat r; if (w >= (T)1e-6 * NormAB) { const TVector<T> c = A ^ B; r = TQuat(c.X, c.Y, c.Z, w); } else { w = 0; const T x = FMath::Abs(A.X), y = FMath::Abs(A.Y), z = FMath::Abs(A.Z); const TVector<T> b = x > y && x > z ? TVector<T>(0, 1, 0) : TVector<T>(1, 0, 0), c = A ^ b; r = TQuat(c.X, c.Y, c.Z, w); } r.Normalize(); return r; }
};
template <typename T> const TQuat<T> TQuat<T>::Identity(0, 0, 0, 1);
template <typename T, typename T2, std::enable_if_t<std::is_arithmetic_v<T2>, int> = 0> TQuat<T> operator*(T2 S, const TQuat<T>& Q) { return Q.operator*(S); }
}
inline FQuat FMath::QInterpTo(const FQuat& Current, const FQuat& Target, float DeltaTime, float InterpSpeed) { if (InterpSpeed <= 0.f || Current.Equals(Target)) return Target; return FQuat::Slerp(Current, Target, Clamp<float>(InterpSpeed * DeltaTime, 0.f, 1.f)); }
