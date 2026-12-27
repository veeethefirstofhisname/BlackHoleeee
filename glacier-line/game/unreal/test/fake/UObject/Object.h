// CoreUObject: UObject/Object.h
#pragma once
#include "CoreMinimal.h"
#include "UObject/ObjectMacros.h"
#include "UObject/UObjectBaseUtility.h"
#include "UObject/PrimaryAssetId.h"
class FProperty; class UFunction; class UScriptStruct; class UWorld; class FLifetimeProperty; class FObjectPreSaveContext; class FObjectPostSaveContext; class FReferenceCollector; class FConfigCacheIni; class ITargetPlatform; class UClass; class FOutputDevice; class UEngine; struct FPropertyChangedEvent; struct FPropertyChangedChainEvent; struct FFrame; struct FResourceSizeEx; class FEditPropertyChain;
class COREUOBJECT_API FVTableHelper {};
namespace EDuplicateMode { enum Type { Normal, World, PIE }; }
// what GENERATED_BODY() gives to a class of the engine. The classes of the project get theirs from headers.py
#define FAKE_CLASS(TClass, TSuper) \
	TClass(TClass&&) = delete; TClass(const TClass&) = delete; TClass& operator=(TClass&&) = delete; TClass& operator=(const TClass&) = delete; friend struct fake::FAccess; \
public: \
	using Super = TSuper; using ThisClass = TClass; static UClass* StaticClass(); void* operator new(const size_t, void* InMem) { return InMem; } void operator delete(void*, void*) {} void operator delete(void*) {} TClass(FVTableHelper& Helper) : Super(Helper) {}
class COREUOBJECT_API UObject : public UObjectBaseUtility {
	UObject(UObject&&) = delete; UObject(const UObject&) = delete; UObject& operator=(UObject&&) = delete; UObject& operator=(const UObject&) = delete; friend struct fake::FAccess;
public:
	using Super = UObject; using ThisClass = UObject; static UClass* StaticClass(); static const TCHAR* StaticConfigName() { return TEXT("Engine"); } void* operator new(const size_t, void* InMem) { return InMem; } void operator delete(void*, void*) {} void operator delete(void*) {}
	UObject(); UObject(const FObjectInitializer& ObjectInitializer); UObject(EStaticConstructor, EObjectFlags InFlags); UObject(FVTableHelper& Helper);
	UObject* CreateDefaultSubobject(FName SubobjectFName, UClass* ReturnType, UClass* ClassToCreateByDefault, bool bIsRequired, bool bIsTransient);
	template <class TReturnType> TReturnType* CreateEditorOnlyDefaultSubobject(FName SubobjectName, bool bTransient = false) { return WITH_EDITORONLY_DATA ? CreateDefaultSubobject<TReturnType>(SubobjectName, bTransient) : nullptr; }
	template <class TReturnType> TReturnType* CreateDefaultSubobject(FName SubobjectName, bool bTransient = false) { UClass* ReturnType = TReturnType::StaticClass(); return static_cast<TReturnType*>(CreateDefaultSubobject(SubobjectName, ReturnType, ReturnType, true, bTransient)); }
	template <class TReturnType, class TClassToConstructByDefault> TReturnType* CreateDefaultSubobject(FName SubobjectName, bool bTransient = false) { static_assert(std::is_base_of_v<TReturnType, TClassToConstructByDefault>); return static_cast<TReturnType*>(CreateDefaultSubobject(SubobjectName, TReturnType::StaticClass(), TClassToConstructByDefault::StaticClass(), true, bTransient)); }
	template <class TReturnType> TReturnType* CreateOptionalDefaultSubobject(FName SubobjectName, bool bTransient = false) { UClass* ReturnType = TReturnType::StaticClass(); return static_cast<TReturnType*>(CreateDefaultSubobject(SubobjectName, ReturnType, ReturnType, false, bTransient)); }
	virtual void PostInitProperties() {} virtual void PostCDOContruct() {} virtual void PreSave(FObjectPreSaveContext SaveContext); virtual bool Modify(bool bAlwaysMarkDirty = true); virtual void PostLoad() {} virtual void BeginDestroy(); virtual bool IsReadyForFinishDestroy() { return true; } virtual void FinishDestroy(); virtual void Serialize(FArchive& Ar) { (void)Ar; } virtual void ShutdownAfterError() {} virtual void PostRename(UObject* OldOuter, const FName OldName) { (void)OldOuter; (void)OldName; } virtual void PostDuplicate(bool bDuplicateForPIE) { (void)bDuplicateForPIE; }
	virtual bool NeedsLoadForClient() const { return true; } virtual bool NeedsLoadForServer() const { return true; } virtual bool NeedsLoadForEditorGame() const { return false; } virtual bool IsEditorOnly() const { return false; } virtual bool IsPostLoadThreadSafe() const { return false; } virtual bool HasNonEditorOnlyReferences() const { return false; } virtual void GetResourceSizeEx(FResourceSizeEx& CumulativeResourceSize) { (void)CumulativeResourceSize; } virtual FString GetDesc() { return FString(); }
	virtual void PostNetReceive() {} virtual void PreNetReceive() {} virtual void PostRepNotifies() {} virtual void GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const; virtual bool IsNameStableForNetworking() const; virtual bool IsFullNameStableForNetworking() const; virtual bool IsSupportedForNetworking() const; virtual UWorld* GetWorld() const; virtual FPrimaryAssetId GetPrimaryAssetId() const { return FPrimaryAssetId(); } virtual bool IsLocalizedResource() const { return false; }
	virtual void ProcessEvent(UFunction* Function, void* Parms); virtual int32 GetFunctionCallspace(UFunction* Function, FFrame* Stack) { (void)Function; (void)Stack; return 2; }
	bool Rename(const TCHAR* NewName = nullptr, UObject* NewOuter = nullptr, uint32 Flags = 0); bool ConditionalBeginDestroy(); void ConditionalPostLoad() {} void LoadConfig(UClass* ConfigClass = nullptr, const TCHAR* Filename = nullptr, uint32 PropagationFlags = 0, FProperty* PropertyToLoad = nullptr); void ReloadConfig(UClass* ConfigClass = nullptr, const TCHAR* Filename = nullptr, uint32 PropagationFlags = 0, FProperty* PropertyToLoad = nullptr) { LoadConfig(ConfigClass, Filename, PropagationFlags, PropertyToLoad); } void SaveConfig(uint64 Flags = CPF_Config, const TCHAR* Filename = nullptr, FConfigCacheIni* Config = nullptr, bool bAllowCopyToDefaultObject = true); bool TryUpdateDefaultConfigFile(const FString& SpecificFileLocation = TEXT(""), bool bWarnIfFail = true);
	UFunction* FindFunction(FName InName) const; UFunction* FindFunctionChecked(FName InName) const; UObject* GetArchetype() const; bool IsAsset() const; bool IsInBlueprint() const { return false; } static void AddReferencedObjects(UObject* InThis, FReferenceCollector& Collector) { (void)InThis; (void)Collector; }
#if WITH_EDITOR
	virtual void PreEditChange(FProperty* PropertyAboutToChange) { (void)PropertyAboutToChange; } virtual void PreEditChange(FEditPropertyChain& PropertyAboutToChange) { (void)PropertyAboutToChange; } virtual bool CanEditChange(const FProperty* InProperty) const { (void)InProperty; return true; } void PostEditChange(); virtual void PostEditChangeProperty(FPropertyChangedEvent& PropertyChangedEvent) { (void)PropertyChangedEvent; } virtual void PostEditChangeChainProperty(FPropertyChangedChainEvent& PropertyChangedEvent); virtual void PreEditUndo() {} virtual void PostEditUndo() {}
#endif
protected:
	virtual void FakeVisit(fake::FRefs& Refs) { (void)Refs; }           // names every object that a UPROPERTY of this one holds
	virtual void FakeConfig(bool bRead) { (void)bRead; }                 // UPROPERTY(Config)
};
bool COREUOBJECT_API IsValid(const UObject* Test);
FORCEINLINE bool IsValidChecked(const UObject* Test) { check(Test); return IsValid(Test); }
