// Engine: Engine/EngineTypes.h
#pragma once
#include "CoreMinimal.h"
#include "UObject/ObjectMacros.h"
#include "UObject/Object.h"
#include "UObject/Class.h"
#include "Templates/SubclassOf.h"
#include "Engine/EngineBaseTypes.h"
#include "Engine/TimerHandle.h"
#include "Containers/EnumAsByte.h"
class AActor; class UPrimitiveComponent; class USceneComponent; class UStaticMesh; class UTexture2D; class UMaterialInterface;
enum { NumInlinedActorComponents = 24 };
namespace ECollisionEnabled { enum Type : int { NoCollision, QueryOnly, PhysicsOnly, QueryAndPhysics, ProbeOnly, QueryAndProbe }; } enum ECollisionChannel : int { ECC_WorldStatic, ECC_WorldDynamic, ECC_Pawn, ECC_Visibility, ECC_Camera, ECC_PhysicsBody, ECC_Vehicle, ECC_Destructible, ECC_GameTraceChannel1 = 14, ECC_MAX = 32 }; enum ECollisionResponse : int { ECR_Ignore, ECR_Overlap, ECR_Block, ECR_MAX };
namespace EComponentMobility { enum Type : int { Static, Stationary, Movable }; } enum class EAttachmentRule : uint8 { KeepRelative, KeepWorld, SnapToTarget }; enum class EDetachmentRule : uint8 { KeepRelative, KeepWorld };
struct ENGINE_API FAttachmentTransformRules { static FAttachmentTransformRules KeepRelativeTransform, KeepWorldTransform, SnapToTargetNotIncludingScale, SnapToTargetIncludingScale; FAttachmentTransformRules(EAttachmentRule InRule, bool bInWeldSimulatedBodies) : LocationRule(InRule), RotationRule(InRule), ScaleRule(InRule), bWeldSimulatedBodies(bInWeldSimulatedBodies) {} FAttachmentTransformRules(EAttachmentRule l, EAttachmentRule r, EAttachmentRule s, bool w) : LocationRule(l), RotationRule(r), ScaleRule(s), bWeldSimulatedBodies(w) {} EAttachmentRule LocationRule, RotationRule, ScaleRule; bool bWeldSimulatedBodies; };
struct ENGINE_API FDetachmentTransformRules { static FDetachmentTransformRules KeepRelativeTransform, KeepWorldTransform; FDetachmentTransformRules(EDetachmentRule InRule, bool bInCallModify) : LocationRule(InRule), RotationRule(InRule), ScaleRule(InRule), bCallModify(bInCallModify) {} EDetachmentRule LocationRule, RotationRule, ScaleRule; bool bCallModify; };
namespace EAttachLocation { enum Type : int { KeepRelativeOffset, KeepWorldPosition, SnapToTarget, SnapToTargetIncludingScale }; } enum class ETeleportType : uint8 { None, TeleportPhysics, ResetPhysics }; FORCEINLINE ETeleportType TeleportFlagToEnum(bool b) { return b ? ETeleportType::TeleportPhysics : ETeleportType::None; } namespace EEndPlayReason { enum Type : int { Destroyed, LevelTransition, EndPlayInEditor, RemovedFromWorld, Quit }; } enum ENetRole : int { ROLE_None, ROLE_SimulatedProxy, ROLE_AutonomousProxy, ROLE_Authority, ROLE_MAX }; enum ENetDormancy : int { DORM_Never, DORM_Awake, DORM_DormantAll, DORM_DormantPartial, DORM_Initial, DORM_MAX };
namespace EAutoReceiveInput { enum Type : int { Disabled, Player0, Player1, Player2, Player3, Player4, Player5, Player6, Player7 }; } enum class EAutoPossessAI : uint8 { Disabled, PlacedInWorld, Spawned, PlacedInWorldOrSpawned }; namespace EWorldType { enum Type : int { None, Game, Editor, PIE, EditorPreview, GamePreview, GameRPC, Inactive }; } enum class ESpawnActorCollisionHandlingMethod : uint8 { Undefined, AlwaysSpawn, AdjustIfPossibleButAlwaysSpawn, AdjustIfPossibleButDontSpawnIfColliding, DontSpawnIfColliding }; enum class ESpawnActorScaleMethod : uint8 { OverrideRootScale, MultiplyWithRoot, SelectDefaultAtRuntime };
enum EBlendMode : int { BLEND_Opaque, BLEND_Masked, BLEND_Translucent, BLEND_Additive, BLEND_Modulate, BLEND_AlphaComposite, BLEND_AlphaHoldout, BLEND_TranslucentColoredTransmittance, BLEND_MAX }; enum EMaterialShadingModel : int { MSM_Unlit, MSM_DefaultLit, MSM_Subsurface, MSM_PreintegratedSkin, MSM_ClearCoat, MSM_SubsurfaceProfile, MSM_TwoSidedFoliage, MSM_Hair, MSM_Cloth, MSM_Eye, MSM_SingleLayerWater, MSM_ThinTranslucent };
namespace EDynamicGlobalIlluminationMethod { enum Type : int { None, Lumen, ScreenSpace, Plugin }; } namespace EReflectionMethod { enum Type : int { None, Lumen, ScreenSpace }; }
struct ENGINE_API FLightingChannels { uint8 bChannel0 : 1 = 1; uint8 bChannel1 : 1 = 0; uint8 bChannel2 : 1 = 0; };
enum class ENaniteFallbackTarget : uint8 { Auto, PercentTriangles, RelativeError }; enum class ENaniteGenerateFallback : uint8 { PlatformDefault, Enabled }; enum class ENaniteShapePreservation : uint8 { None, PreserveArea, Voxelize };
struct FMeshDisplacementMap { TObjectPtr<UTexture2D> Texture; float Magnitude = 0, Center = 0; };
struct ENGINE_API FMeshNaniteSettings {
	uint8 bEnabled : 1 = 0; uint8 bExplicitTangents : 1 = 0; uint8 bLerpUVs : 1 = 1; uint8 bSeparable : 1 = 0; uint8 bVoxelNDF : 1 = 1; uint8 bVoxelOpacity : 1 = 0; ENaniteShapePreservation ShapePreservation = ENaniteShapePreservation::None;          // until 5.6 this was the switch bPreserveArea
	int32 PositionPrecision = MIN_int32, NormalPrecision = -1, TangentPrecision = -1, BoneWeightPrecision = -1; uint32 TargetMinimumResidencyInKB = 0; float KeepPercentTriangles = 1.f, TrimRelativeError = 0.f; ENaniteGenerateFallback GenerateFallback = ENaniteGenerateFallback::PlatformDefault; ENaniteFallbackTarget FallbackTarget = ENaniteFallbackTarget::Auto; float FallbackPercentTriangles = 1.f, FallbackRelativeError = 1.f, MaxEdgeLengthFactor = 0.f; int32 NumRays = 1, VoxelLevel = 0; float RayBackUp = 0.f; int32 DisplacementUVChannel = 0; TArray<FMeshDisplacementMap> DisplacementMaps;
	static UScriptStruct* StaticStruct(); bool operator==(const FMeshNaniteSettings& o) const;
};
struct ENGINE_API FMeshBuildSettings {
	uint8 bUseMikkTSpace : 1 = 1; uint8 bRecomputeNormals : 1 = 1; uint8 bRecomputeTangents : 1 = 1; uint8 bComputeWeightedNormals : 1 = 0; uint8 bRemoveDegenerates : 1 = 1; uint8 bBuildReversedIndexBuffer : 1 = 1; uint8 bUseHighPrecisionTangentBasis : 1 = 0; uint8 bUseFullPrecisionUVs : 1 = 0; uint8 bUseBackwardsCompatibleF16TruncUVs : 1 = 0; uint8 bGenerateLightmapUVs : 1 = 1; uint8 bGenerateDistanceFieldAsIfTwoSided : 1 = 0; uint8 bSupportFaceRemap : 1 = 0;
	int32 MinLightmapResolution = 64, SrcLightmapIndex = 0, DstLightmapIndex = 1; FVector BuildScale3D = FVector(1.0, 1.0, 1.0); float DistanceFieldResolutionScale = 1.f; TObjectPtr<UStaticMesh> DistanceFieldReplacementMesh; int32 MaxLumenMeshCards = 12; static UScriptStruct* StaticStruct();
};
struct FMeshReductionSettings; struct FDamageEvent; struct FHitResult;
