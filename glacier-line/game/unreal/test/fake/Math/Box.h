// Core: Math/Box.h
#pragma once
#include "Math/Transform.h"
#include "Containers/Array.h"
namespace UE::Math {
template <typename T> struct TBox {
	using FReal = T; TVector<T> Min, Max; uint8 IsValid;
	TBox() {}                                                       // the numbers are rubbish: take TBox(ForceInit) or fill it
	explicit TBox(EForceInit) { Init(); }
	TBox(const TVector<T>& InMin, const TVector<T>& InMax) : Min(InMin), Max(InMax), IsValid(1) {}
	TBox(const TVector<T>* Points, int32 Count) { Init(); for (int32 i = 0; i < Count; ++i) *this += Points[i]; }
	explicit TBox(const TArray<TVector<T>>& Points) : TBox(Points.GetData(), Points.Num()) {}
	template <typename FArg, std::enable_if_t<!std::is_same_v<T, FArg>, int> = 0> explicit TBox(const TBox<FArg>& From) : Min(TVector<T>(From.Min)), Max(TVector<T>(From.Max)), IsValid(From.IsValid) {}
	bool operator==(const TBox& O) const { return (!IsValid && !O.IsValid) || (IsValid && O.IsValid && Min == O.Min && Max == O.Max); }
	TBox& operator+=(const TVector<T>& P) { if (IsValid) { Min = Min.ComponentMin(P); Max = Max.ComponentMax(P); } else { Min = Max = P; IsValid = 1; } return *this; } TBox operator+(const TVector<T>& P) const { return TBox(*this) += P; }
	TBox& operator+=(const TBox& O) { if (IsValid && O.IsValid) { Min = Min.ComponentMin(O.Min); Max = Max.ComponentMax(O.Max); } else if (O.IsValid) *this = O; return *this; } TBox operator+(const TBox& O) const { return TBox(*this) += O; }
	T ComputeSquaredDistanceToPoint(const TVector<T>& P) const { T d = 0; for (int32 i = 0; i < 3; ++i) { if (P[i] < Min[i]) d += FMath::Square(P[i] - Min[i]); else if (P[i] > Max[i]) d += FMath::Square(P[i] - Max[i]); } return d; }
	TBox ExpandBy(T W) const { return TBox(Min - TVector<T>(W, W, W), Max + TVector<T>(W, W, W)); } TBox ExpandBy(const TVector<T>& V) const { return TBox(Min - V, Max + V); } TBox ShiftBy(const TVector<T>& O) const { return TBox(Min + O, Max + O); } TBox MoveTo(const TVector<T>& D) const { return ShiftBy(D - GetCenter()); }
	TVector<T> GetCenter() const { return (Min + Max) * (T).5; } TVector<T> GetExtent() const { return (Max - Min) * (T).5; } TVector<T> GetSize() const { return Max - Min; } void GetCenterAndExtents(TVector<T>& C, TVector<T>& E) const { E = GetExtent(); C = Min + E; } TVector<T> GetClosestPointTo(const TVector<T>& P) const { return P.ComponentMax(Min).ComponentMin(Max); } T GetVolume() const { const TVector<T> s = Max - Min; return s.X * s.Y * s.Z; }
	void Init() { Min = Max = TVector<T>::ZeroVector; IsValid = 0; }
	bool Intersect(const TBox& O) const { return !(Min.X > O.Max.X || O.Min.X > Max.X || Min.Y > O.Max.Y || O.Min.Y > Max.Y || Min.Z > O.Max.Z || O.Min.Z > Max.Z); } bool IsInside(const TVector<T>& P) const { return P.X > Min.X && P.X < Max.X && P.Y > Min.Y && P.Y < Max.Y && P.Z > Min.Z && P.Z < Max.Z; } bool IsInsideOrOn(const TVector<T>& P) const { return P.X >= Min.X && P.X <= Max.X && P.Y >= Min.Y && P.Y <= Max.Y && P.Z >= Min.Z && P.Z <= Max.Z; } bool IsInside(const TBox& O) const { return IsInside(O.Min) && IsInside(O.Max); }
	TBox TransformBy(const TMatrix<T>& M) const { TBox r(ForceInit); if (!IsValid) return r; for (int32 i = 0; i < 8; ++i) r += TVector<T>(M.TransformPosition(TVector<T>(i & 1 ? Max.X : Min.X, i & 2 ? Max.Y : Min.Y, i & 4 ? Max.Z : Min.Z))); return r; } TBox TransformBy(const TTransform<T>& M) const { return TransformBy(M.ToMatrixWithScale()); }
	FString ToString() const { return FString::Printf(TEXT("IsValid=%s, Min=(%s), Max=(%s)"), IsValid ? TEXT("true") : TEXT("false"), *Min.ToString(), *Max.ToString()); }
	static TBox BuildAABB(const TVector<T>& Origin, const TVector<T>& Extent) { return TBox(Origin - Extent, Origin + Extent); }
};
}
