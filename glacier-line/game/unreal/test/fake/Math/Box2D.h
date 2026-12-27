// Core: Math/Box2D.h
#pragma once
#include "Math/Vector2D.h"
#include "Containers/Array.h"
namespace UE::Math {
template <typename T> struct TBox2 {
	using FReal = T; TVector2<T> Min, Max; bool bIsValid;
	TBox2() {}
	explicit TBox2(EForceInit) { Init(); }
	TBox2(const TVector2<T>& InMin, const TVector2<T>& InMax) : Min(InMin), Max(InMax), bIsValid(true) {}
	TBox2& operator+=(const TVector2<T>& P) { if (bIsValid) { Min = TVector2<T>::Min(Min, P); Max = TVector2<T>::Max(Max, P); } else { Min = Max = P; bIsValid = true; } return *this; } TBox2& operator+=(const TBox2& O) { if (O.bIsValid) { *this += O.Min; *this += O.Max; } return *this; }
	TVector2<T> GetCenter() const { return (Min + Max) * (T).5; } TVector2<T> GetExtent() const { return (Max - Min) * (T).5; } TVector2<T> GetSize() const { return Max - Min; } void Init() { Min = Max = TVector2<T>(0, 0); bIsValid = false; } bool IsInside(const TVector2<T>& P) const { return P.X > Min.X && P.X < Max.X && P.Y > Min.Y && P.Y < Max.Y; } bool Intersect(const TBox2& O) const { return !(Min.X > O.Max.X || O.Min.X > Max.X || Min.Y > O.Max.Y || O.Min.Y > Max.Y); }
};
}
