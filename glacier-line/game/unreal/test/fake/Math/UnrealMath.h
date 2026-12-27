// Core: Math/UnrealMath.h
#pragma once
#include "Math/UnrealMathUtility.h"
#include "Math/Vector.h"
#include "Math/Vector2D.h"
#include "Math/Vector4.h"
#include "Math/Rotator.h"
#include "Math/Matrix.h"
#include "Math/Quat.h"
#include "Math/QuatRotationTranslationMatrix.h"
#include "Math/RotationMatrix.h"
#include "Math/TranslationMatrix.h"
#include "Math/ScaleMatrix.h"
#include "Math/Transform.h"
#include "Math/Box.h"
#include "Math/Box2D.h"
#include "Math/Sphere.h"
#include "Math/BoxSphereBounds.h"
#include "Math/Color.h"
#include "Math/IntPoint.h"
#include "Math/IntRect.h"
#include "Math/IntVector.h"
#include "Math/Ray.h"
inline FVector FMath::VRandCone(FVector const& Dir, float ConeHalfAngleRad) { if (ConeHalfAngleRad <= 0.f) return Dir.GetSafeNormal(); const float U = FRand(), V = FRand(), Theta = 2.f * UE_PI * U, Phi = Fmod(Acos((2.f * V) - 1.f), ConeHalfAngleRad); const FMatrix M = FRotationMatrix(Dir.Rotation()); FVector r = FVector(M.GetScaledAxis(EAxis::X)).RotateAngleAxisRad(Phi, M.GetScaledAxis(EAxis::Y)); return r.RotateAngleAxisRad(Theta, M.GetScaledAxis(EAxis::X)).GetSafeNormal(); }
inline FVector FMath::RayPlaneIntersection(const FVector& O, const FVector& D, const FPlane& P) { const FVector N(P.X, P.Y, P.Z); return O + D * (((N * P.W - O) | N) / (D | N)); }
inline FVector FMath::LinePlaneIntersection(const FVector& A, const FVector& B, const FPlane& P) { const FVector N(P.X, P.Y, P.Z); return A + (B - A) * ((P.W - (A | N)) / ((B - A) | N)); }
