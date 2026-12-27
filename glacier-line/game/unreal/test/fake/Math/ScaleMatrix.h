// Core: Math/ScaleMatrix.h
#pragma once
#include "Math/Matrix.h"
namespace UE::Math { template <typename T> struct TScaleMatrix : public TMatrix<T> { TScaleMatrix(T S) : TScaleMatrix(TVector<T>(S, S, S)) {} TScaleMatrix(const TVector<T>& S) : TMatrix<T>(TPlane<T>(S.X, 0, 0, 0), TPlane<T>(0, S.Y, 0, 0), TPlane<T>(0, 0, S.Z, 0), TPlane<T>(0, 0, 0, 1)) {} static TMatrix<T> Make(T S) { return TScaleMatrix(S); } static TMatrix<T> Make(const TVector<T>& S) { return TScaleMatrix(S); } }; }
using FScaleMatrix = UE::Math::TScaleMatrix<double>;
