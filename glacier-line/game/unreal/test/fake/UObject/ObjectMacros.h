// CoreUObject: UObject/ObjectMacros.h
#pragma once
#include "CoreTypes.h"
#include "Misc/EnumClassFlags.h"
#include "UObject/Script.h"
enum EObjectFlags : uint32 { RF_NoFlags = 0x00000000, RF_Public = 0x00000001, RF_Standalone = 0x00000002, RF_MarkAsNative = 0x00000004, RF_Transactional = 0x00000008, RF_ClassDefaultObject = 0x00000010, RF_ArchetypeObject = 0x00000020, RF_Transient = 0x00000040, RF_MarkAsRootSet = 0x00000080, RF_TagGarbageTemp = 0x00000100, RF_NeedInitialization = 0x00000200, RF_NeedLoad = 0x00000400, RF_KeepForCooker = 0x00000800, RF_NeedPostLoad = 0x00001000, RF_NeedPostLoadSubobjects = 0x00002000, RF_NewerVersionExists = 0x00004000, RF_BeginDestroyed = 0x00008000, RF_FinishDestroyed = 0x00010000, RF_BeingRegenerated = 0x00020000, RF_DefaultSubObject = 0x00040000, RF_WasLoaded = 0x00080000, RF_TextExportTransient = 0x00100000, RF_LoadCompleted = 0x00200000, RF_InheritableComponentTemplate = 0x00400000, RF_DuplicateTransient = 0x00800000, RF_StrongRefOnFrame = 0x01000000, RF_NonPIEDuplicateTransient = 0x02000000, RF_WillBeLoaded = 0x08000000, RF_HasExternalPackage = 0x10000000, RF_MirroredGarbage = 0x40000000 }; ENUM_CLASS_FLAGS(EObjectFlags)
#define RF_PropagateToSubObjects ((EObjectFlags)(RF_Public | RF_ArchetypeObject | RF_Transactional | RF_Transient))
enum EClassFlags : uint32 { CLASS_None = 0x00000000u, CLASS_Abstract = 0x00000001u, CLASS_DefaultConfig = 0x00000002u, CLASS_Config = 0x00000004u, CLASS_Transient = 0x00000008u, CLASS_Native = 0x00000080u, CLASS_NotPlaceable = 0x00000200u, CLASS_PerObjectConfig = 0x00000400u, CLASS_EditInlineNew = 0x00001000u, CLASS_CollapseCategories = 0x00002000u, CLASS_Interface = 0x00004000u, CLASS_Hidden = 0x01000000u, CLASS_Deprecated = 0x02000000u, CLASS_HideDropDown = 0x04000000u, CLASS_GlobalUserConfig = 0x08000000u, CLASS_Intrinsic = 0x10000000u, CLASS_Constructed = 0x20000000u, CLASS_NewerVersionExists = 0x80000000u }; ENUM_CLASS_FLAGS(EClassFlags)
enum EPropertyFlags : uint64 { CPF_None = 0, CPF_Edit = 0x0000000000000001, CPF_BlueprintVisible = 0x0000000000000004, CPF_Net = 0x0000000000000020, CPF_Transient = 0x0000000000002000, CPF_Config = 0x0000000000004000, CPF_GlobalConfig = 0x0000000000040000 };
enum ELoadFlags { LOAD_None = 0x00000000, LOAD_Async = 0x00000001, LOAD_NoWarn = 0x00000002, LOAD_EditorOnly = 0x00000004, LOAD_NoVerify = 0x00000010, LOAD_Quiet = 0x00002000, LOAD_FindIfFail = 0x00004000, LOAD_DisableCompileOnLoad = 0x00100000 };
enum ESaveFlags { SAVE_None = 0x00000000, SAVE_NoError = 0x00000001, SAVE_FromAutosave = 0x00000002, SAVE_KeepDirty = 0x00000004, SAVE_KeepGUID = 0x00000008, SAVE_Async = 0x00000010, SAVE_Unversioned_Native = 0x00000020, SAVE_CutdownPackage = 0x00000040 }; ENUM_CLASS_FLAGS(ESaveFlags)
enum EInternal { EC_InternalUseOnlyConstructor }; enum EPackageFlags { PKG_None = 0x00000000, PKG_NewlyCreated = 0x00000001, PKG_ClientOptional = 0x00000002, PKG_CompiledIn = 0x00000010, PKG_EditorOnly = 0x00000040, PKG_ContainsMap = 0x00020000, PKG_PlayInEditor = 0x01000000, PKG_ContainsScript = 0x00200000, PKG_DisallowExport = 0x00400000 };
enum EStaticConstructor { EC_StaticConstructor };
#define COMPILED_IN_FLAGS(TStaticFlags) (TStaticFlags | CLASS_Intrinsic)
#define BODY_MACRO_COMBINE_INNER(A, B, C, D) A##B##C##D
#define BODY_MACRO_COMBINE(A, B, C, D) BODY_MACRO_COMBINE_INNER(A, B, C, D)
#define GENERATED_BODY_LEGACY(...) BODY_MACRO_COMBINE(CURRENT_FILE_ID, _, __LINE__, _GENERATED_BODY_LEGACY)
#define GENERATED_BODY(...) BODY_MACRO_COMBINE(CURRENT_FILE_ID, _, __LINE__, _GENERATED_BODY)
#define GENERATED_USTRUCT_BODY(...) GENERATED_BODY()
#define GENERATED_UCLASS_BODY(...) GENERATED_BODY_LEGACY()
#define UPROPERTY(...)
#define UFUNCTION(...)
#define USTRUCT(...)
#define UMETA(...)
#define UPARAM(...)
#define UENUM(...)
#define UDELEGATE(...)
#define UE_NONCOPYABLE_UOBJECT(TypeName)
#define UCLASS(...) BODY_MACRO_COMBINE(CURRENT_FILE_ID, _, __LINE__, _PROLOG)
#define UINTERFACE(...) UCLASS()
class UClass; class UObject; class FObjectInitializer; class FVTableHelper;
namespace fake {
struct FRefs;                                            // collects what an object holds
struct FAccess;
}
