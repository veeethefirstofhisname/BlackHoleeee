// AssetRegistry: AssetRegistry/AssetRegistryModule.h
#pragma once
#include "CoreMinimal.h"
#include "AssetRegistry/IAssetRegistry.h"
#include "Modules/ModuleManager.h"
class FAssetRegistryModule : public IModuleInterface { public: virtual IAssetRegistry& Get() const { return IAssetRegistry::GetChecked(); } static void AssetCreated(UObject* NewAsset) { IAssetRegistry::GetChecked().AssetCreated(NewAsset); } static void AssetDeleted(UObject* DeletedAsset) { IAssetRegistry::GetChecked().AssetDeleted(DeletedAsset); } };
