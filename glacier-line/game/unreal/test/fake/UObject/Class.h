// CoreUObject: UObject/Class.h
#pragma once
#include "CoreMinimal.h"
#include "UObject/Field.h"
#include "UObject/Object.h"
#include "UObject/ObjectPtr.h"
#include "UObject/TopLevelAssetPath.h"
class FObjectInitializer; class FProperty; class UPackage;
class COREUOBJECT_API UField : public UObject { FAKE_CLASS(UField, UObject) UField(const FObjectInitializer& I); UField* Next = nullptr;
#if WITH_EDITORONLY_DATA
	FText GetDisplayNameText() const; const FString& GetMetaData(const TCHAR* Key) const; bool HasMetaData(const TCHAR* Key) const;
#endif
};
class COREUOBJECT_API UStruct : public UField {
	FAKE_CLASS(UStruct, UField) UStruct(const FObjectInitializer& I);
	UStruct* GetSuperStruct() const { return SuperStruct; } int32 GetStructureSize() const { return PropertiesSize; } int32 GetPropertiesSize() const { return PropertiesSize; } bool IsChildOf(const UStruct* SomeBase) const { for (const UStruct* s = this; s; s = s->SuperStruct) if (s == SomeBase) return true; return false; } template <class T> bool IsChildOf() const { return IsChildOf(T::StaticClass()); } FProperty* FindPropertyByName(FName InName) const;
	UField* Children = nullptr; FField* ChildProperties = nullptr; int32 PropertiesSize = 0, MinAlignment = 1;
	FProperty* FakeAdd(FProperty* p); UStruct* SuperStruct = nullptr;
};
class COREUOBJECT_API UScriptStruct : public UStruct { FAKE_CLASS(UScriptStruct, UStruct) UScriptStruct(const FObjectInitializer& I); void InitializeStruct(void* Dest, int32 ArrayDim = 1) const; void DestroyStruct(void* Dest, int32 ArrayDim = 1) const; void CopyScriptStruct(void* Dest, void const* Src, int32 ArrayDim = 1) const; void (*FakeInit)(void*) = nullptr; void (*FakeEnd)(void*) = nullptr; void (*FakeCopy)(void*, const void*) = nullptr; };
class COREUOBJECT_API UFunction : public UStruct { FAKE_CLASS(UFunction, UStruct) UFunction(const FObjectInitializer& I); EFunctionFlags FunctionFlags = FUNC_None; bool HasAnyFunctionFlags(EFunctionFlags f) const { return (FunctionFlags & f) != 0; } void (*FakeCall)(UObject*, void*) = nullptr; };
class COREUOBJECT_API UEnum : public UField { FAKE_CLASS(UEnum, UField) UEnum(const FObjectInitializer& I); enum class ECppForm { Regular, Namespaced, EnumClass }; FString GetNameStringByValue(int64 v) const; FString GetNameStringByIndex(int32 i) const; FText GetDisplayNameTextByValue(int64 v) const { return FText::FromString(GetNameStringByValue(v)); } FName GetNameByValue(int64 v) const; int64 GetValueByName(FName n) const; int64 GetValueByNameString(const FString& s) const { return GetValueByName(FName(*s)); } int64 GetValueByIndex(int32 i) const { return Names[i].Value; } int32 NumEnums() const { return Names.Num(); } int64 GetMaxEnumValue() const; TArray<TPair<FName, int64>> Names; };
class COREUOBJECT_API UClass : public UStruct {
	FAKE_CLASS(UClass, UStruct) UClass(const FObjectInitializer& I);
	typedef void (*ClassConstructorType)(const FObjectInitializer&); ClassConstructorType ClassConstructor = nullptr; EClassFlags ClassFlags = CLASS_None; TObjectPtr<UObject> ClassDefaultObject; FName ClassConfigName;
	UClass* GetSuperClass() const { return (UClass*)GetSuperStruct(); } UObject* GetDefaultObject(bool bCreateIfNeeded = true) const { (void)bCreateIfNeeded; return FakeDefault(); } template <class T> T* GetDefaultObject() const { UObject* Ret = GetDefaultObject(); check(Ret && Ret->IsA(T::StaticClass())); return (T*)Ret; } FName GetDefaultObjectName() const; bool HasAnyClassFlags(EClassFlags f) const { return (ClassFlags & f) != 0; } bool HasAllClassFlags(EClassFlags f) const { return (ClassFlags & f) == f; } EClassFlags GetClassFlags() const { return ClassFlags; } UFunction* FindFunctionByName(FName InName) const; bool ImplementsInterface(const UClass* i) const { (void)i; return false; } FTopLevelAssetPath GetClassPathName() const; UObject* GetDefaultSubobjectByName(FName n) const; const FString GetConfigName() const;
	TArray<UFunction*> FakeFunctions; void (*FakeNew)(void*, const FObjectInitializer&) = nullptr; UObject* FakeDefault() const; const TCHAR* FakeCpp = nullptr;
};
template <class T> FORCEINLINE const T* GetDefault() { return (const T*)T::StaticClass()->GetDefaultObject(); } template <class T> FORCEINLINE const T* GetDefault(const UClass* Class) { return (const T*)Class->GetDefaultObject(); } template <class T> FORCEINLINE T* GetMutableDefault() { return (T*)T::StaticClass()->GetDefaultObject(); } template <class T> FORCEINLINE T* GetMutableDefault(const UClass* Class) { return (T*)Class->GetDefaultObject(); }
template <typename EnumType> UEnum* StaticEnum(); template <typename StructType> UScriptStruct* StaticStruct() { return StructType::StaticStruct(); } template <typename T> UClass* StaticClass() { return T::StaticClass(); }
template <class CPPSTRUCT> struct TStructOpsTypeTraitsBase2 { enum { WithZeroConstructor = false, WithNoInitConstructor = false, WithNoDestructor = false, WithCopy = true, WithIdenticalViaEquality = false, WithIdentical = false, WithExportTextItem = false, WithImportTextItem = false, WithAddStructReferencedObjects = false, WithSerializer = false, WithStructuredSerializer = false, WithPostSerialize = false, WithNetSerializer = false, WithNetDeltaSerializer = false }; }; template <class CPPSTRUCT> struct TStructOpsTypeTraits : public TStructOpsTypeTraitsBase2<CPPSTRUCT> {};
template <class T> struct TBaseStructure { static UScriptStruct* Get() { return T::StaticStruct(); } };
