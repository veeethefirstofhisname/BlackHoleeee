// Core: Modules/ModuleManager.h
#pragma once
#include "Modules/ModuleInterface.h"
#include "UObject/NameTypes.h"
#include "Misc/AssertionMacros.h"
class FDefaultModuleImpl : public IModuleInterface {}; class FDefaultGameModuleImpl : public FDefaultModuleImpl { virtual bool IsGameModule() const override { return true; } };
enum class EModuleLoadResult { Success, FileNotFound, FileIncompatible, CouldNotBeLoadedByOS, FailedToInitialize };
class CORE_API FModuleManager {
public:
	static FModuleManager& Get(); IModuleInterface* LoadModule(const FName InModuleName); IModuleInterface& LoadModuleChecked(const FName InModuleName); IModuleInterface* GetModule(const FName InModuleName); bool IsModuleLoaded(const FName InModuleName) const; bool ModuleExists(const TCHAR* ModuleName, FString* OutModuleFilePath = nullptr) const;
	template <typename T> static T& LoadModuleChecked(const FName InModuleName) { return static_cast<T&>(Get().LoadModuleChecked(InModuleName)); } template <typename T> static T* LoadModulePtr(const FName InModuleName) { return static_cast<T*>(Get().LoadModule(InModuleName)); } template <typename T> static T& GetModuleChecked(const FName InModuleName) { IModuleInterface* m = Get().GetModule(InModuleName); checkf(m, TEXT("Tried to get module interface for unloaded module: '%s'"), *InModuleName.ToString()); return static_cast<T&>(*m); } template <typename T> static T* GetModulePtr(const FName InModuleName) { return static_cast<T*>(Get().GetModule(InModuleName)); }
	void FakeAdd(const TCHAR* Name, IModuleInterface* (*Make)());
};
namespace fake { struct FAddModule { FAddModule(const TCHAR* Name, IModuleInterface* (*Make)()) { FModuleManager::Get().FakeAdd(Name, Make); } }; }
#define IMPLEMENT_MODULE(ModuleImplClass, ModuleName) static const fake::FAddModule FakeModule_##ModuleName(TEXT(#ModuleName), []() -> IModuleInterface* { return new ModuleImplClass(); }); extern "C" DLLEXPORT void FakeMark_##ModuleName(); void FakeMark_##ModuleName() {}
#define IMPLEMENT_GAME_MODULE(ModuleImplClass, ModuleName) IMPLEMENT_MODULE(ModuleImplClass, ModuleName)
#define IMPLEMENT_PRIMARY_GAME_MODULE(ModuleImplClass, ModuleName, GameName) IMPLEMENT_MODULE(ModuleImplClass, ModuleName) extern "C" DLLEXPORT const TCHAR* FakePrimary(); const TCHAR* FakePrimary() { return TEXT(GameName); }
