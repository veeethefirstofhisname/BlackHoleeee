// Engine: Engine/Attenuation.h
#pragma once
#include "CoreMinimal.h"
#include "UObject/ObjectMacros.h"
#include "Containers/EnumAsByte.h"
#include "Curves/CurveFloat.h"
enum class EAttenuationDistanceModel : uint8 { Linear, Logarithmic, Inverse, LogReverse, NaturalSound, Custom }; namespace EAttenuationShape { enum Type : int { Sphere, Capsule, Box, Cone }; } enum class ENaturalSoundFalloffMode : uint8 { Continues, Silent, Hold };
struct ENGINE_API FBaseAttenuationSettings { virtual ~FBaseAttenuationSettings() {} EAttenuationDistanceModel DistanceAlgorithm = EAttenuationDistanceModel::Linear; TEnumAsByte<EAttenuationShape::Type> AttenuationShape = EAttenuationShape::Sphere; ENaturalSoundFalloffMode FalloffMode = ENaturalSoundFalloffMode::Continues; float dBAttenuationAtMax = -60.f; FVector AttenuationShapeExtents = FVector(400.0, 0.0, 0.0); float ConeOffset = 0.f, FalloffDistance = 3600.f, ConeSphereRadius = 0.f, ConeSphereFalloffDistance = 0.f; FRuntimeFloatCurve CustomAttenuationCurve; virtual float GetMaxDimension() const { return (float)AttenuationShapeExtents.GetMax() + FalloffDistance; } virtual float Evaluate(const FTransform& Origin, const FVector& Location, float DistanceScale = 1.f) const; };
