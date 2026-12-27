// Core: Math/TranslationMatrix.h
#pragma once
#include "Math/Matrix.h"
namespace UE::Math { template <typename T> struct TTranslationMatrix : public TMatrix<T> { TTranslationMatrix(const TVector<T>& Delta) : TMatrix<T>(TPlane<T>(1, 0, 0, 0), TPlane<T>(0, 1, 0, 0), TPlane<T>(0, 0, 1, 0), TPlane<T>(Delta.X, Delta.Y, Delta.Z, 1)) {} static TMatrix<T> Make(const TVector<T>& Delta) { return TTranslationMatrix(Delta); } }; }
using FTranslationMatrix = UE::Math::TTranslationMatrix<double>;
