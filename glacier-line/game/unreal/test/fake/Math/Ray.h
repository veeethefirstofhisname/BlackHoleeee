// Core: Math/Ray.h
#pragma once
#include "Math/Vector.h"
namespace UE::Math { template <typename T> struct TRay { TVector<T> Origin, Direction; TRay() : Origin(0, 0, 0), Direction(0, 0, 1) {} TRay(const TVector<T>& O, const TVector<T>& D, bool bDirectionIsNormalized = false) : Origin(O), Direction(D) { if (!bDirectionIsNormalized) Direction.Normalize(); } TVector<T> PointAt(T P) const { return Origin + Direction * P; } T GetParameter(const TVector<T>& P) const { return Direction | (P - Origin); } }; }
