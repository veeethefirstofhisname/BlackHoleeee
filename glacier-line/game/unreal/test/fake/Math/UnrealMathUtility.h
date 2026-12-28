// Core: Math/UnrealMathUtility.h
#pragma once
#include "CoreTypes.h"
#include "Math/MathFwd.h"
#include "Math/NumericLimits.h"
#include "Misc/AssertionMacros.h"
#include <cmath>
#undef PI
#define UE_PI (3.1415926535897932f)
#define UE_SMALL_NUMBER (1.e-8f)
#define UE_KINDA_SMALL_NUMBER (1.e-4f)
#define UE_BIG_NUMBER (3.4e+38f)
#define UE_EULERS_NUMBER (2.71828182845904523536f)
#define UE_GOLDEN_RATIO (1.6180339887498948482045868343656381f)
#define UE_MAX_FLT 3.402823466e+38F
#define UE_FLOAT_NON_FRACTIONAL (8388608.f)
#define UE_DOUBLE_PI (3.141592653589793238462643383279502884197169399)
#define UE_DOUBLE_SMALL_NUMBER (1.e-8)
#define UE_DOUBLE_KINDA_SMALL_NUMBER (1.e-4)
#define UE_DOUBLE_BIG_NUMBER (3.4e+38)
#define UE_INV_PI (0.31830988618f)
#define UE_HALF_PI (1.57079632679f)
#define UE_TWO_PI (6.28318530717f)
#define UE_PI_SQUARED (9.86960440108f)
#define UE_DOUBLE_INV_PI (0.31830988618379067154)
#define UE_DOUBLE_HALF_PI (1.57079632679489661923)
#define UE_DOUBLE_TWO_PI (6.28318530717958647692)
#define UE_SQRT_2 (1.4142135623730950488016887242097f)
#define UE_SQRT_3 (1.7320508075688772935274463415059f)
#define UE_INV_SQRT_2 (0.70710678118654752440084436210485f)
#define UE_DOUBLE_SQRT_2 (1.4142135623730950488016887242097)
#define UE_DOUBLE_SQRT_3 (1.7320508075688772935274463415059)
#define UE_DOUBLE_INV_SQRT_2 (0.70710678118654752440084436210485)
#define UE_DELTA (0.00001f)
#define UE_THRESH_POINT_ON_PLANE (0.10f)
#define UE_THRESH_POINTS_ARE_SAME (0.00002f)
#define UE_THRESH_VECTORS_ARE_NEAR (0.0004f)
#define UE_THRESH_NORMALS_ARE_PARALLEL (0.999845f)
#define UE_THRESH_VECTOR_NORMALIZED (0.01f)
#define UE_THRESH_QUAT_NORMALIZED (0.01f)
// the old short names, still there in 5.9 for projects
#define PI UE_PI
#define SMALL_NUMBER UE_SMALL_NUMBER
#define KINDA_SMALL_NUMBER UE_KINDA_SMALL_NUMBER
#define BIG_NUMBER UE_BIG_NUMBER
#define EULERS_NUMBER UE_EULERS_NUMBER
#define MAX_FLT UE_MAX_FLT
#define DOUBLE_PI UE_DOUBLE_PI
#define DOUBLE_SMALL_NUMBER UE_DOUBLE_SMALL_NUMBER
#define DOUBLE_KINDA_SMALL_NUMBER UE_DOUBLE_KINDA_SMALL_NUMBER
#define INV_PI UE_INV_PI
#define HALF_PI UE_HALF_PI
#define TWO_PI UE_TWO_PI
#define DELTA UE_DELTA

#define FAKE_MIX2(Func) static constexpr double Func(const double X, const float Y) { return Func<double>(X, Y); } static constexpr double Func(const float X, const double Y) { return Func<double>(X, Y); }
#define FAKE_MIX3(Func) static constexpr double Func(const double X, const double Y, const float Z) { return Func<double>(X, Y, Z); } static constexpr double Func(const double X, const float Y, const double Z) { return Func<double>(X, Y, Z); } static constexpr double Func(const float X, const double Y, const double Z) { return Func<double>(X, Y, Z); } \
	static constexpr double Func(const double X, const float Y, const float Z) { return Func<double>(X, Y, Z); } static constexpr double Func(const float X, const double Y, const float Z) { return Func<double>(X, Y, Z); } static constexpr double Func(const float X, const float Y, const double Z) { return Func<double>(X, Y, Z); }
#define FAKE_MIXI(Func) static constexpr int64 Func(const int64 X, const int32 Y) { return Func<int64>(X, Y); } static constexpr int64 Func(const int32 X, const int64 Y) { return Func<int64>(X, Y); } static constexpr int32 Func(const int32 X, const int16 Y) { return Func<int32>(X, Y); } static constexpr int32 Func(const int16 X, const int32 Y) { return Func<int32>(X, Y); } static constexpr int32 Func(const int32 X, const int8 Y) { return Func<int32>(X, Y); } static constexpr int32 Func(const int8 X, const int32 Y) { return Func<int32>(X, Y); }
#define FAKE_REAL1(Func, Expr) static float Func(float Value) { return static_cast<float>(Expr); } static double Func(double Value) { return Expr; }
#define FAKE_REAL2(Func, Expr) static float Func(float X, float Y) { return static_cast<float>(Expr); } static double Func(double X, double Y) { return Expr; } static double Func(float X, double Y) { return Expr; } static double Func(double X, float Y) { return Expr; }

/// two numbers of different kinds do not fit into Min, Max and Clamp: only float with double, and whole numbers with sign
struct FMath {
	// whole numbers
	static constexpr int32 TruncToInt32(float F) { return static_cast<int32>(F); } static constexpr int32 TruncToInt32(double F) { return static_cast<int32>(F); } static constexpr int64 TruncToInt64(double F) { return static_cast<int64>(F); } static constexpr int32 TruncToInt(float F) { return static_cast<int32>(F); } static constexpr int64 TruncToInt(double F) { return static_cast<int64>(F); }
	static float TruncToFloat(float F) { return std::trunc(F); } static double TruncToDouble(double F) { return std::trunc(F); } static double TruncToFloat(double F) { return std::trunc(F); }
	static int32 FloorToInt32(float F) { return static_cast<int32>(std::floor(F)); } static int32 FloorToInt32(double F) { return static_cast<int32>(std::floor(F)); } static int64 FloorToInt64(double F) { return static_cast<int64>(std::floor(F)); } static int32 FloorToInt(float F) { return static_cast<int32>(std::floor(F)); } static int64 FloorToInt(double F) { return static_cast<int64>(std::floor(F)); }
	static float FloorToFloat(float F) { return std::floor(F); } static double FloorToDouble(double F) { return std::floor(F); } static double FloorToFloat(double F) { return std::floor(F); }
	static int32 RoundToInt32(float F) { return FloorToInt32(F + .5f); } static int32 RoundToInt32(double F) { return FloorToInt32(F + .5); } static int64 RoundToInt64(double F) { return FloorToInt64(F + .5); } static int32 RoundToInt(float F) { return FloorToInt32(F + .5f); } static int64 RoundToInt(double F) { return FloorToInt64(F + .5); }
	static float RoundToFloat(float F) { return std::floor(F + .5f); } static double RoundToDouble(double F) { return std::floor(F + .5); } static double RoundToFloat(double F) { return std::floor(F + .5); }
	static int32 CeilToInt32(float F) { return static_cast<int32>(std::ceil(F)); } static int32 CeilToInt32(double F) { return static_cast<int32>(std::ceil(F)); } static int64 CeilToInt64(double F) { return static_cast<int64>(std::ceil(F)); } static int32 CeilToInt(float F) { return static_cast<int32>(std::ceil(F)); } static int64 CeilToInt(double F) { return static_cast<int64>(std::ceil(F)); }
	static float CeilToFloat(float F) { return std::ceil(F); } static double CeilToDouble(double F) { return std::ceil(F); } static double CeilToFloat(double F) { return std::ceil(F); }
	// functions of one or two numbers
	FAKE_REAL1(Exp, std::exp(Value)) FAKE_REAL1(Exp2, std::exp2(Value)) FAKE_REAL1(Loge, std::log(Value)) FAKE_REAL1(Log2, std::log2(Value)) FAKE_REAL2(LogX, (std::log(Y) / std::log(X)))
	FAKE_REAL1(Sin, std::sin(Value)) FAKE_REAL1(Asin, std::asin(Value < -1 ? -1 : (Value < 1 ? Value : 1))) FAKE_REAL1(Sinh, std::sinh(Value)) FAKE_REAL1(Cos, std::cos(Value)) FAKE_REAL1(Acos, std::acos(Value < -1 ? -1 : (Value < 1 ? Value : 1))) FAKE_REAL1(Cosh, std::cosh(Value)) FAKE_REAL1(Tan, std::tan(Value)) FAKE_REAL1(Atan, std::atan(Value)) FAKE_REAL1(Tanh, std::tanh(Value))
	FAKE_REAL2(Atan2, std::atan2(X, Y)) FAKE_REAL2(Pow, std::pow(X, Y)) FAKE_REAL2(Fmod, std::fmod(X, Y))
	FAKE_REAL1(Sqrt, std::sqrt(Value)) FAKE_REAL1(InvSqrt, (1 / std::sqrt(Value))) FAKE_REAL1(InvSqrtEst, (1 / std::sqrt(Value))) FAKE_REAL1(Cbrt, std::cbrt(Value)) FAKE_REAL1(Frac, (Value - std::floor(Value))) FAKE_REAL1(Fractional, (Value - std::trunc(Value)))
	template <typename T> static T FastAsin(T V) { return static_cast<T>(std::asin(static_cast<double>(V < -1 ? -1 : (V < 1 ? V : 1)))); }
	template <class T> static constexpr T Square(const T A) { return A * A; }
	template <class T> static constexpr T Cube(const T A) { return A * A * A; }
	static bool IsNaN(float A) { return std::isnan(A); } static bool IsNaN(double A) { return std::isnan(A); } static bool IsFinite(float A) { return std::isfinite(A); } static bool IsFinite(double A) { return std::isfinite(A); }
	// random
	static int32 Rand() { return FakeRand() & 0x7fff; } static int32 Rand32() { return FakeRand(); } static void RandInit(int32 Seed) { FakeSeed() = static_cast<uint64>(static_cast<uint32>(Seed)); } static void SRandInit(int32 Seed) { FakeSeed() = static_cast<uint64>(static_cast<uint32>(Seed)); }
	static float FRand() { return static_cast<float>(FakeRand() & 0xffffff) / 16777216.f; } static float SRand() { return FRand(); }
	static int32 RandHelper(int32 A) { return A > 0 ? Min(TruncToInt32(FRand() * static_cast<float>(A)), A - 1) : 0; }
	static int32 RandRange(int32 InMin, int32 InMax) { return InMin + RandHelper((InMax - InMin) + 1); }
	static float RandRange(float InMin, float InMax) { return FRandRange(InMin, InMax); } static double RandRange(double InMin, double InMax) { return FRandRange(InMin, InMax); }
	static float FRandRange(float InMin, float InMax) { return InMin + (InMax - InMin) * FRand(); } static double FRandRange(double InMin, double InMax) { return InMin + (InMax - InMin) * FRand(); }
	static bool RandBool() { return RandRange(0, 1) == 1; }
	static FVector VRand(); static FVector VRandCone(FVector const& Dir, float ConeHalfAngleRad);
	// comparing, holding between
	template <class T> static constexpr T Abs(const T A) { return A < T(0) ? T(-A) : A; }
	template <class T> static constexpr T Sign(const T A) { return A > T(0) ? T(1) : (A < T(0) ? T(-1) : T(0)); }
	template <class T> static constexpr T Max(const T A, const T B) { return B < A ? A : B; }
	template <class T> static constexpr T Min(const T A, const T B) { return A < B ? A : B; }
	FAKE_MIX2(Max) FAKE_MIX2(Min) FAKE_MIXI(Max) FAKE_MIXI(Min)
	template <class T> static constexpr T Max3(const T A, const T B, const T C) { return Max(Max(A, B), C); }
	template <class T> static constexpr T Min3(const T A, const T B, const T C) { return Min(Min(A, B), C); }
	template <class T> static constexpr T Clamp(const T X, const T MinValue, const T MaxValue) { return Max(Min(X, MaxValue), MinValue); }
	FAKE_MIX3(Clamp)
	static constexpr int64 Clamp(const int64 X, const int32 Mn, const int32 Mx) { return Clamp<int64>(X, Mn, Mx); }
	template <class T> static constexpr T Wrap(const T X, const T MinV, const T MaxV) { T Size = MaxV - MinV, EndVal = X; while (EndVal < MinV) EndVal += Size; while (EndVal > MaxV) EndVal -= Size; return EndVal; }
	static bool IsNearlyEqual(float A, float B, float ErrorTolerance = UE_SMALL_NUMBER) { return Abs<float>(A - B) <= ErrorTolerance; }
	static bool IsNearlyEqual(double A, double B, double ErrorTolerance = UE_DOUBLE_SMALL_NUMBER) { return Abs<double>(A - B) <= ErrorTolerance; }
	static bool IsNearlyEqual(float A, double B, double E = UE_DOUBLE_SMALL_NUMBER) { return Abs<double>(A - B) <= E; } static bool IsNearlyEqual(double A, float B, double E = UE_DOUBLE_SMALL_NUMBER) { return Abs<double>(A - B) <= E; }
	static bool IsNearlyZero(float Value, float ErrorTolerance = UE_SMALL_NUMBER) { return Abs<float>(Value) <= ErrorTolerance; }
	static bool IsNearlyZero(double Value, double ErrorTolerance = UE_DOUBLE_SMALL_NUMBER) { return Abs<double>(Value) <= ErrorTolerance; }
	template <class U> static constexpr bool IsWithin(const U& TestValue, const U& MinValue, const U& MaxValue) { return TestValue >= MinValue && TestValue < MaxValue; }
	template <class U> static constexpr bool IsWithinInclusive(const U& TestValue, const U& MinValue, const U& MaxValue) { return TestValue >= MinValue && TestValue <= MaxValue; }
	template <typename T> static constexpr bool IsPowerOfTwo(T Value) { return (Value & (Value - 1)) == T(0); }
	static uint32 FloorLog2(uint32 V) { return V ? 31u - static_cast<uint32>(__builtin_clz(V)) : 0u; } static uint32 CeilLogTwo(uint32 V) { return V <= 1 ? 0u : FloorLog2(V - 1) + 1; } static uint32 RoundUpToPowerOfTwo(uint32 V) { return 1u << CeilLogTwo(V); }
	template <class T> static constexpr T DivideAndRoundUp(T Dividend, T Divisor) { return (Dividend + Divisor - 1) / Divisor; }
	template <class T> static constexpr T DivideAndRoundDown(T Dividend, T Divisor) { return Dividend / Divisor; }
	static double GridSnap(double Location, double Grid) { return Grid == 0.0 ? Location : std::floor((Location + Grid / 2.0) / Grid) * Grid; } static float GridSnap(float Location, float Grid) { return Grid == 0.f ? Location : std::floor((Location + Grid / 2.f) / Grid) * Grid; }
	static int32 CountBits(uint64 V) { return __builtin_popcountll(V); }
	// angles
	static void SinCos(double* ScalarSin, double* ScalarCos, double Value) { *ScalarSin = std::sin(Value); *ScalarCos = std::cos(Value); } static void SinCos(float* ScalarSin, float* ScalarCos, float Value) { *ScalarSin = std::sin(Value); *ScalarCos = std::cos(Value); }
	template <class T> static constexpr auto RadiansToDegrees(T const& RadVal) -> decltype(RadVal * (180.f / UE_PI)) { return RadVal * (180.f / UE_PI); } static constexpr double RadiansToDegrees(double const& V) { return V * (180.0 / UE_DOUBLE_PI); } static constexpr float RadiansToDegrees(float const& V) { return V * (180.f / UE_PI); }
	template <class T> static constexpr auto DegreesToRadians(T const& DegVal) -> decltype(DegVal * (UE_PI / 180.f)) { return DegVal * (UE_PI / 180.f); } static constexpr double DegreesToRadians(double const& V) { return V * (UE_DOUBLE_PI / 180.0); } static constexpr float DegreesToRadians(float const& V) { return V * (UE_PI / 180.f); }
	template <typename T> static T FindDeltaAngleDegrees(T A1, T A2) { T d = A2 - A1; d = static_cast<T>(std::fmod(d, T(360))); if (d > T(180)) d -= T(360); else if (d < T(-180)) d += T(360); return d; }
	template <typename T> static T FindDeltaAngleRadians(T A1, T A2) { return UnwindRadians(A2 - A1); }
	static float UnwindRadians(float A) { while (A > UE_PI) A -= UE_PI * 2.0f; while (A < -UE_PI) A += UE_PI * 2.0f; return A; } static double UnwindRadians(double A) { while (A > UE_DOUBLE_PI) A -= UE_DOUBLE_TWO_PI; while (A < -UE_DOUBLE_PI) A += UE_DOUBLE_TWO_PI; return A; }
	template <typename T> static T UnwindDegrees(T A) { while (A > T(180)) A -= T(360); while (A < T(-180)) A += T(360); return A; }
	static float ClampAngle(float AngleDegrees, float MinAngleDegrees, float MaxAngleDegrees) { const float MaxDelta = Wrap(MaxAngleDegrees - MinAngleDegrees, 0.f, 360.f) * .5f, RangeCenter = Wrap(MinAngleDegrees + MaxDelta, 0.f, 360.f), D = UnwindDegrees(AngleDegrees - RangeCenter); if (D > MaxDelta) return UnwindDegrees(RangeCenter + MaxDelta); if (D < -MaxDelta) return UnwindDegrees(RangeCenter - MaxDelta); return UnwindDegrees(AngleDegrees); }
	// between two values
	template <typename T, typename T2> static constexpr auto GetRangePct(T MinValue, T MaxValue, T2 Value) { const auto d = MaxValue - MinValue; return d == 0 ? (Value >= MaxValue ? decltype((Value - MinValue) / d)(1) : decltype((Value - MinValue) / d)(0)) : (Value - MinValue) / d; }
	template <typename T, typename T2> static auto GetMappedRangeValueClamped(const UE::Math::TVector2<T>& InputRange, const UE::Math::TVector2<T>& OutputRange, const T2 Value);
	template <typename T, typename T2> static auto GetMappedRangeValueUnclamped(const UE::Math::TVector2<T>& InputRange, const UE::Math::TVector2<T>& OutputRange, const T2 Value);
	template <class T, class U, std::enable_if_t<!std::is_integral_v<U>, int> = 0> static constexpr T Lerp(const T& A, const T& B, const U& Alpha) { if constexpr (std::is_same_v<T, float> && std::is_same_v<U, double>) return static_cast<float>(A + (B - A) * Alpha); else return static_cast<T>(A + Alpha * (B - A)); }
	static constexpr double Lerp(const double& A, const float& B, const double& Alpha) { return A + Alpha * (B - A); } static constexpr double Lerp(const float& A, const double& B, const double& Alpha) { return A + Alpha * (B - A); } static constexpr double Lerp(const double& A, const float& B, const float& Alpha) { return A + Alpha * (B - A); } static constexpr double Lerp(const float& A, const double& B, const float& Alpha) { return A + Alpha * (B - A); }
	template <class T> static T LerpStable(const T& A, const T& B, double Alpha) { return static_cast<T>((A * (1.0 - Alpha)) + (B * Alpha)); }
	template <class T, class U> static T BiLerp(const T& P00, const T& P10, const T& P01, const T& P11, const U& FracX, const U& FracY) { return Lerp(Lerp(P00, P10, FracX), Lerp(P01, P11, FracX), FracY); }
	template <class T, class U> static T CubicInterp(const T& P0, const T& T0, const T& P1, const T& T1, const U& A) { const U A2 = A * A, A3 = A2 * A; return T((((2 * A3) - (3 * A2) + 1) * P0) + ((A3 - (2 * A2) + A) * T0) + ((A3 - A2) * T1) + (((-2 * A3) + (3 * A2)) * P1)); }
	template <class T> static T InterpEaseIn(const T& A, const T& B, float Alpha, float Exp) { return Lerp<T>(A, B, Pow(Alpha, Exp)); }
	template <class T> static T InterpEaseOut(const T& A, const T& B, float Alpha, float Exp) { return Lerp<T>(A, B, 1.f - Pow(1.f - Alpha, Exp)); }
	template <class T> static T InterpEaseInOut(const T& A, const T& B, float Alpha, float Exp) { return Lerp<T>(A, B, Alpha < 0.5f ? InterpEaseIn(0.f, 1.f, Alpha * 2.f, Exp) * 0.5f : InterpEaseOut(0.f, 1.f, Alpha * 2.f - 1.f, Exp) * 0.5f + 0.5f); }
	template <typename T> static constexpr T SmoothStep(T A, T B, T X) { if (X < A) return T(0); if (X >= B) return T(1); const T f = (X - A) / (B - A); return f * f * (T(3) - T(2) * f); }
	template <typename T1, typename T2 = T1, typename T3 = T2, typename T4 = T3> static auto FInterpTo(T1 Current, T2 Target, T3 DeltaTime, T4 InterpSpeed) { using R = decltype(T1() * T2() * T3() * T4()); if (InterpSpeed <= 0) return static_cast<R>(Target); const R Dist = Target - Current; if (Square(Dist) < UE_SMALL_NUMBER) return static_cast<R>(Target); return static_cast<R>(Current + Dist * Clamp<R>(DeltaTime * InterpSpeed, 0, 1)); }
	template <typename T1, typename T2 = T1, typename T3 = T2, typename T4 = T3> static auto FInterpConstantTo(T1 Current, T2 Target, T3 DeltaTime, T4 InterpSpeed) { using R = decltype(T1() * T2() * T3() * T4()); const R Dist = Target - Current; if (Square(Dist) < UE_SMALL_NUMBER) return static_cast<R>(Target); const R Step = InterpSpeed * DeltaTime; return static_cast<R>(Current + Clamp<R>(Dist, -Step, Step)); }
	static FVector VInterpTo(const FVector& Current, const FVector& Target, float DeltaTime, float InterpSpeed); static FVector VInterpConstantTo(const FVector& Current, const FVector& Target, float DeltaTime, float InterpSpeed); static FRotator RInterpTo(const FRotator& Current, const FRotator& Target, float DeltaTime, float InterpSpeed); static FRotator RInterpConstantTo(const FRotator& Current, const FRotator& Target, float DeltaTime, float InterpSpeed); static FQuat QInterpTo(const FQuat& Current, const FQuat& Target, float DeltaTime, float InterpSpeed); static FLinearColor CInterpTo(const FLinearColor& Current, const FLinearColor& Target, float DeltaTime, float InterpSpeed);
	static float MakePulsatingValue(const double InCurrentTime, const float InPulsesPerSecond, const float InPhase = 0.0f) { return 0.5f + 0.5f * Sin(((0.25f + InPhase) * UE_TWO_PI) + (static_cast<float>(Fmod(InCurrentTime * static_cast<double>(InPulsesPerSecond), 1.0)) * UE_TWO_PI)); }
	static CORE_API float PerlinNoise1D(float Value); static CORE_API float PerlinNoise2D(const FVector2D& Location); static CORE_API float PerlinNoise3D(const FVector& Location);
	static FVector ClosestPointOnSegment(const FVector& Point, const FVector& StartPoint, const FVector& EndPoint); static double PointDistToSegment(const FVector& Point, const FVector& StartPoint, const FVector& EndPoint); static FVector RayPlaneIntersection(const FVector& RayOrigin, const FVector& RayDirection, const FPlane& Plane); static FVector LinePlaneIntersection(const FVector& Point1, const FVector& Point2, const FPlane& Plane);
private:
	static uint64& FakeSeed() { static thread_local uint64 s = 12345; return s; }
	static int32 FakeRand() { uint64& s = FakeSeed(); s = s * 6364136223846793005ull + 1442695040888963407ull; return static_cast<int32>((s >> 33) & 0x7fffffff); }
};
