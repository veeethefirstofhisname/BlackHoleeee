// Not the plug-in EOSShared of Unreal: the few names that GlFriends.cpp uses (see eos_common.h). Every CreatePlatform here is another computer
#pragma once
#include "CoreMinimal.h"
#include "eos_sdk.h"
struct FEOSSDKPlatformConfig { FString Name, ProductId, SandboxId, ClientId, ClientSecret, EncryptionKey, RelyingPartyURI, OverrideCountryCode, OverrideLocaleCode, DeploymentId, CacheDirectory; bool bIsServer = false, bLoadingInEditor = false, bDisableOverlay = false, bDisableSocialOverlay = false; };
class IEOSPlatformHandle { public: virtual ~IEOSPlatformHandle() {} virtual void Tick() = 0; virtual operator EOS_HPlatform() const = 0; };
using IEOSPlatformHandlePtr = TSharedPtr<IEOSPlatformHandle, ESPMode::ThreadSafe>;
class IEOSSDKManager { public: virtual ~IEOSSDKManager() {} ENGINE_API static IEOSSDKManager* Get(); virtual EOS_EResult Initialize() = 0; virtual bool IsInitialized() const = 0; virtual bool AddPlatformConfig(const FEOSSDKPlatformConfig& PlatformConfig, bool bOverwriteExistingConfig = false) = 0; virtual IEOSPlatformHandlePtr CreatePlatform(const FString& PlatformConfigName, FName InstanceName = NAME_None) = 0; };
