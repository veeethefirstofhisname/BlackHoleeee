// see eos_common.h
#pragma once
#include "eos_common.h"
#define EOS_PLATFORM_OPTIONS_API_LATEST 14
#define EOS_PF_LOADING_IN_EDITOR 0x00001
#define EOS_PF_DISABLE_OVERLAY 0x00002
typedef struct EOS_Platform_ClientCredentials { const char* ClientId; const char* ClientSecret; } EOS_Platform_ClientCredentials;
typedef struct EOS_Platform_Options { int32_t ApiVersion; void* Reserved; const char* ProductId; const char* SandboxId; EOS_Platform_ClientCredentials ClientCredentials; EOS_Bool bIsServer; const char* EncryptionKey; const char* OverrideCountryCode; const char* OverrideLocaleCode; const char* DeploymentId; uint64_t Flags; const char* CacheDirectory; uint32_t TickBudgetInMilliseconds; } EOS_Platform_Options;
EOS_DECLARE_FUNC(EOS_HPlatform) EOS_Platform_Create(const EOS_Platform_Options* Options);
EOS_DECLARE_FUNC(void) EOS_Platform_Release(EOS_HPlatform Handle);
EOS_DECLARE_FUNC(void) EOS_Platform_Tick(EOS_HPlatform Handle);
EOS_DECLARE_FUNC(EOS_HConnect) EOS_Platform_GetConnectInterface(EOS_HPlatform Handle);
EOS_DECLARE_FUNC(EOS_HLobby) EOS_Platform_GetLobbyInterface(EOS_HPlatform Handle);
EOS_DECLARE_FUNC(EOS_HP2P) EOS_Platform_GetP2PInterface(EOS_HPlatform Handle);
