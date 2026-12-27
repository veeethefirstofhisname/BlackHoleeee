// Core: Math/Transform.h
#pragma once
#include "Math/Quat.h"
#include "Math/QuatRotationTranslationMatrix.h"
#include "Math/RotationMatrix.h"
#include "Math/ScaleMatrix.h"
namespace UE::Math {
/// scale, then turn, then move. (A * B) is first A, then B. It can not hold a sheared matrix: SetFromMatrix says so in the log
template <typename T> struct alignas(16) TTransform {
	using FReal = T; using V3 = TVector<T>;
	static const TTransform Identity;
	TTransform() : Rotation(0, 0, 0, 1), Translation(0, 0, 0), Scale3D(1, 1, 1) {}
	explicit TTransform(const V3& InTranslation) : Rotation(TQuat<T>::Identity), Translation(InTranslation), Scale3D(V3::OneVector) {}
	explicit TTransform(const TQuat<T>& InRotation) : Rotation(InRotation), Translation(V3::ZeroVector), Scale3D(V3::OneVector) {}
	explicit TTransform(const TRotator<T>& InRotation) : Rotation(InRotation), Translation(V3::ZeroVector), Scale3D(V3::OneVector) {}
	TTransform(const TQuat<T>& InRotation, const V3& InTranslation, const V3& InScale3D = V3::OneVector) : Rotation(InRotation), Translation(InTranslation), Scale3D(InScale3D) {}
	TTransform(const TRotator<T>& InRotation, const V3& InTranslation, const V3& InScale3D = V3::OneVector) : Rotation(InRotation), Translation(InTranslation), Scale3D(InScale3D) {}
	explicit TTransform(ENoInit) {}
	explicit TTransform(const TMatrix<T>& InMatrix) { SetFromMatrix(InMatrix); }
	TTransform(const V3& InX, const V3& InY, const V3& InZ, const V3& InTranslation) { SetFromMatrix(TMatrix<T>(InX, InY, InZ, InTranslation)); }
	template <typename FArg, std::enable_if_t<!std::is_same_v<T, FArg>, int> = 0> explicit TTransform(const TTransform<FArg>& From) : Rotation(TQuat<T>(From.GetRotation())), Translation(V3(From.GetTranslation())), Scale3D(V3(From.GetScale3D())) {}
	void SetFromMatrix(const TMatrix<T>& InMatrix) {
		TMatrix<T> M = InMatrix; Scale3D = M.ExtractScaling(); if (InMatrix.Determinant() < 0) { Scale3D.X *= -1; M.SetAxis(0, -M.GetScaledAxis(EAxis::X)); }
		const T Shear = FMath::Max3(FMath::Abs(M.GetScaledAxis(EAxis::X) | M.GetScaledAxis(EAxis::Y)), FMath::Abs(M.GetScaledAxis(EAxis::Y) | M.GetScaledAxis(EAxis::Z)), FMath::Abs(M.GetScaledAxis(EAxis::X) | M.GetScaledAxis(EAxis::Z))); if (Shear > (T)2e-3) FakeSheared((double)Shear);
		Rotation = TQuat<T>(M); Translation = InMatrix.GetOrigin(); Rotation.Normalize();
	}
	TMatrix<T> ToMatrixWithScale() const { TMatrix<T> r = TQuatRotationTranslationMatrix<T>(Rotation, Translation); for (int32 k = 0; k < 3; ++k) { r.M[0][k] *= Scale3D.X; r.M[1][k] *= Scale3D.Y; r.M[2][k] *= Scale3D.Z; } return r; }
	TMatrix<T> ToInverseMatrixWithScale() const { return ToMatrixWithScale().Inverse(); } TMatrix<T> ToMatrixNoScale() const { return TQuatRotationTranslationMatrix<T>(Rotation, Translation); }
	TTransform Inverse() const { const TQuat<T> r = Rotation.Inverse(); const V3 s = GetSafeScaleReciprocal(Scale3D); return TTransform(r, r * (s * -Translation), s); }          // as in the engine: exact only with an even scale
	TTransform operator*(const TTransform& B) const {
		if (FakeNegative(Scale3D, B.Scale3D)) { TMatrix<T> M = ToMatrixWithScale() * B.ToMatrixWithScale(); return FakeFrom(M, Scale3D * B.Scale3D); }
		TTransform r(NoInit); r.Rotation = B.Rotation * Rotation; r.Scale3D = Scale3D * B.Scale3D; r.Translation = B.Rotation * (B.Scale3D * Translation) + B.Translation; return r;
	}
	void operator*=(const TTransform& B) { *this = *this * B; }
	TTransform GetRelativeTransform(const TTransform& Other) const {
		if (!Other.IsRotationNormalized()) return Identity; const V3 s = GetSafeScaleReciprocal(Other.Scale3D); if (FakeNegative(Scale3D, Other.Scale3D)) { TMatrix<T> M = ToMatrixWithScale() * Other.ToMatrixWithScale().Inverse(); return FakeFrom(M, Scale3D * s); }
		const TQuat<T> i = Other.Rotation.Inverse(); return TTransform(i * Rotation, (i * (Translation - Other.Translation)) * s, Scale3D * s);
	}
	V3 TransformPosition(const V3& V) const { return Rotation.RotateVector(Scale3D * V) + Translation; } V3 TransformPositionNoScale(const V3& V) const { return Rotation.RotateVector(V) + Translation; } V3 TransformVector(const V3& V) const { return Rotation.RotateVector(Scale3D * V); } V3 TransformVectorNoScale(const V3& V) const { return Rotation.RotateVector(V); }
	V3 InverseTransformPosition(const V3& V) const { return Rotation.UnrotateVector(V - Translation) * GetSafeScaleReciprocal(Scale3D); } V3 InverseTransformPositionNoScale(const V3& V) const { return Rotation.UnrotateVector(V - Translation); } V3 InverseTransformVector(const V3& V) const { return Rotation.UnrotateVector(V) * GetSafeScaleReciprocal(Scale3D); } V3 InverseTransformVectorNoScale(const V3& V) const { return Rotation.UnrotateVector(V); }
	TQuat<T> TransformRotation(const TQuat<T>& Q) const { return Rotation * Q; } TQuat<T> InverseTransformRotation(const TQuat<T>& Q) const { return Rotation.Inverse() * Q; }
	V3 GetScaledAxis(EAxis::Type A) const { return A == EAxis::X ? TransformVector(V3(1, 0, 0)) : (A == EAxis::Y ? TransformVector(V3(0, 1, 0)) : TransformVector(V3(0, 0, 1))); } V3 GetUnitAxis(EAxis::Type A) const { return A == EAxis::X ? TransformVectorNoScale(V3(1, 0, 0)) : (A == EAxis::Y ? TransformVectorNoScale(V3(0, 1, 0)) : TransformVectorNoScale(V3(0, 0, 1))); }
	static V3 GetSafeScaleReciprocal(const V3& S, T Tolerance = UE_SMALL_NUMBER) { return V3(FMath::Abs(S.X) <= Tolerance ? 0 : 1 / S.X, FMath::Abs(S.Y) <= Tolerance ? 0 : 1 / S.Y, FMath::Abs(S.Z) <= Tolerance ? 0 : 1 / S.Z); }
	void SetIdentity() { *this = TTransform(); } TQuat<T> GetRotation() const { return Rotation; } V3 GetTranslation() const { return Translation; } V3 GetLocation() const { return Translation; } V3 GetScale3D() const { return Scale3D; } TRotator<T> Rotator() const { return Rotation.Rotator(); }
	void SetRotation(const TQuat<T>& R) { Rotation = R; } void SetTranslation(const V3& V) { Translation = V; } void SetLocation(const V3& V) { Translation = V; } void SetScale3D(const V3& S) { Scale3D = S; } void SetTranslationAndScale3D(const V3& V, const V3& S) { Translation = V; Scale3D = S; } void SetComponents(const TQuat<T>& R, const V3& V, const V3& S) { Rotation = R; Translation = V; Scale3D = S; }
	void AddToTranslation(const V3& D) { Translation += D; } void MultiplyScale3D(const V3& M) { Scale3D *= M; } void ConcatenateRotation(const TQuat<T>& D) { Rotation = Rotation * D; } void RemoveScaling(T = UE_SMALL_NUMBER) { Scale3D = V3(1, 1, 1); Rotation.Normalize(); } void NormalizeRotation() { Rotation.Normalize(); } bool IsRotationNormalized() const { return Rotation.IsNormalized(); }
	T GetDeterminant() const { return Scale3D.X * Scale3D.Y * Scale3D.Z; } T GetMaximumAxisScale() const { return Scale3D.GetAbsMax(); } T GetMinimumAxisScale() const { return Scale3D.GetAbsMin(); } bool ContainsNaN() const { return Translation.ContainsNaN() || Rotation.ContainsNaN() || Scale3D.ContainsNaN(); } bool IsValid() const { return !ContainsNaN() && Rotation.IsNormalized(); }
	void Blend(const TTransform& A, const TTransform& B, T Alpha) { if (Alpha <= UE_THRESH_VECTOR_NORMALIZED) *this = A; else if (Alpha >= (T)1 - (T)UE_THRESH_VECTOR_NORMALIZED) *this = B; else { Translation = FMath::Lerp(A.Translation, B.Translation, Alpha); Scale3D = FMath::Lerp(A.Scale3D, B.Scale3D, Alpha); Rotation = TQuat<T>::FastLerp(A.Rotation, B.Rotation, Alpha); Rotation.Normalize(); } }
	bool Equals(const TTransform& O, T Tol = UE_KINDA_SMALL_NUMBER) const { return Rotation.Equals(O.Rotation, Tol) && Translation.Equals(O.Translation, Tol) && Scale3D.Equals(O.Scale3D, Tol); } bool EqualsNoScale(const TTransform& O, T Tol = UE_KINDA_SMALL_NUMBER) const { return Rotation.Equals(O.Rotation, Tol) && Translation.Equals(O.Translation, Tol); } bool RotationEquals(const TTransform& O, T Tol = UE_KINDA_SMALL_NUMBER) const { return Rotation.Equals(O.Rotation, Tol); } bool TranslationEquals(const TTransform& O, T Tol = UE_KINDA_SMALL_NUMBER) const { return Translation.Equals(O.Translation, Tol); } bool Scale3DEquals(const TTransform& O, T Tol = UE_KINDA_SMALL_NUMBER) const { return Scale3D.Equals(O.Scale3D, Tol); }
	FString ToString() const { const TRotator<T> R(Rotation); return FString::Printf(TEXT("%f,%f,%f|%f,%f,%f|%f,%f,%f"), Translation.X, Translation.Y, Translation.Z, R.Pitch, R.Yaw, R.Roll, Scale3D.X, Scale3D.Y, Scale3D.Z); }
	FString ToHumanReadableString() const { const TRotator<T> R(Rotation); return FString::Printf(TEXT("Rotation: Pitch %f Yaw %f Roll %f\nTranslation: %f %f %f\nScale3D: %f %f %f\n"), R.Pitch, R.Yaw, R.Roll, Translation.X, Translation.Y, Translation.Z, Scale3D.X, Scale3D.Y, Scale3D.Z); }
private:
	TQuat<T> Rotation; V3 Translation, Scale3D;
	static bool FakeNegative(const V3& A, const V3& B) { return A.X < 0 || A.Y < 0 || A.Z < 0 || B.X < 0 || B.Y < 0 || B.Z < 0; }
	static TTransform FakeFrom(TMatrix<T>& M, const V3& Scale) { const V3 o = M.GetOrigin(), s = Scale.GetSignVector(); M.RemoveScaling(); M.SetAxis(0, M.GetScaledAxis(EAxis::X) * s.X); M.SetAxis(1, M.GetScaledAxis(EAxis::Y) * s.Y); M.SetAxis(2, M.GetScaledAxis(EAxis::Z) * s.Z); TQuat<T> q(M); q.Normalize(); return TTransform(q, o, Scale); }
	CORE_API static void FakeSheared(double Amount);
};
template <typename T> const TTransform<T> TTransform<T>::Identity(TQuat<T>(0, 0, 0, 1), TVector<T>(0, 0, 0), TVector<T>(1, 1, 1));
}
