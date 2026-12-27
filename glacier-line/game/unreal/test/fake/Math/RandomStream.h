// Core: Math/RandomStream.h
#pragma once
#include "Math/UnrealMathUtility.h"
#include "Math/Vector.h"
/// random numbers that are the same every time for the same seed
struct FRandomStream {
	FRandomStream() : InitialSeed(0), Seed(0) {}
	FRandomStream(int32 InSeed) { Initialize(InSeed); }
	void Initialize(int32 InSeed) { InitialSeed = InSeed; Seed = InSeed; } void Reset() const { Seed = InitialSeed; } int32 GetInitialSeed() const { return InitialSeed; } int32 GetCurrentSeed() const { return Seed; } void GenerateNewSeed() { Initialize(FMath::Rand()); }
	float GetFraction() const { FakeStep(); return __builtin_bit_cast(float, 0x3F800000u | (static_cast<uint32>(Seed) >> 9)) - 1.f; } float FRand() const { return GetFraction(); } uint32 GetUnsignedInt() const { FakeStep(); return static_cast<uint32>(Seed); }
	float FRandRange(float InMin, float InMax) const { return InMin + (InMax - InMin) * FRand(); } double FRandRange(double InMin, double InMax) const { return InMin + (InMax - InMin) * FRand(); } int32 RandHelper(int32 A) const { return A > 0 ? FMath::TruncToInt32(GetFraction() * float(A)) : 0; } int32 RandRange(int32 InMin, int32 InMax) const { return InMin + RandHelper((InMax - InMin) + 1); }
	FVector VRand() const { FVector r; double l; do { r = FVector(GetFraction() * 2.0 - 1.0, GetFraction() * 2.0 - 1.0, GetFraction() * 2.0 - 1.0); l = r.SizeSquared(); } while (l > 1.0 || l < UE_KINDA_SMALL_NUMBER); return r * (1.0 / FMath::Sqrt(l)); } FVector GetUnitVector() const { return VRand(); }
private: void FakeStep() const { Seed = static_cast<int32>(static_cast<uint32>(Seed) * 196314165u + 907633515u); } int32 InitialSeed; mutable int32 Seed;
};
