// see eos_common.h
#pragma once
#include "eos_common.h"
#define EOS_CONNECT_CREATEDEVICEID_API_LATEST 1
#define EOS_CONNECT_DELETEDEVICEID_API_LATEST 1
#define EOS_CONNECT_CREDENTIALS_API_LATEST 1
#define EOS_CONNECT_USERLOGININFO_API_LATEST 2
#define EOS_CONNECT_LOGIN_API_LATEST 2
#define EOS_CONNECT_CREATEUSER_API_LATEST 1
#define EOS_CONNECT_ADDNOTIFYAUTHEXPIRATION_API_LATEST 1
typedef struct EOS_Connect_CreateDeviceIdOptions { int32_t ApiVersion; const char* DeviceModel; } EOS_Connect_CreateDeviceIdOptions;
typedef struct EOS_Connect_CreateDeviceIdCallbackInfo { EOS_EResult ResultCode; void* ClientData; } EOS_Connect_CreateDeviceIdCallbackInfo;
typedef void (EOS_CALL* EOS_Connect_OnCreateDeviceIdCallback)(const EOS_Connect_CreateDeviceIdCallbackInfo* Data);
typedef struct EOS_Connect_DeleteDeviceIdOptions { int32_t ApiVersion; } EOS_Connect_DeleteDeviceIdOptions;
typedef struct EOS_Connect_DeleteDeviceIdCallbackInfo { EOS_EResult ResultCode; void* ClientData; } EOS_Connect_DeleteDeviceIdCallbackInfo;
typedef void (EOS_CALL* EOS_Connect_OnDeleteDeviceIdCallback)(const EOS_Connect_DeleteDeviceIdCallbackInfo* Data);
typedef struct EOS_Connect_Credentials { int32_t ApiVersion; const char* Token; EOS_EExternalCredentialType Type; } EOS_Connect_Credentials;
typedef struct EOS_Connect_UserLoginInfo { int32_t ApiVersion; const char* DisplayName; const char* NsaIdToken; } EOS_Connect_UserLoginInfo;
typedef struct EOS_Connect_LoginOptions { int32_t ApiVersion; const EOS_Connect_Credentials* Credentials; const EOS_Connect_UserLoginInfo* UserLoginInfo; } EOS_Connect_LoginOptions;
typedef struct EOS_Connect_LoginCallbackInfo { EOS_EResult ResultCode; void* ClientData; EOS_ProductUserId LocalUserId; EOS_ContinuanceToken ContinuanceToken; } EOS_Connect_LoginCallbackInfo;
typedef void (EOS_CALL* EOS_Connect_OnLoginCallback)(const EOS_Connect_LoginCallbackInfo* Data);
typedef struct EOS_Connect_CreateUserOptions { int32_t ApiVersion; EOS_ContinuanceToken ContinuanceToken; } EOS_Connect_CreateUserOptions;
typedef struct EOS_Connect_CreateUserCallbackInfo { EOS_EResult ResultCode; void* ClientData; EOS_ProductUserId LocalUserId; } EOS_Connect_CreateUserCallbackInfo;
typedef void (EOS_CALL* EOS_Connect_OnCreateUserCallback)(const EOS_Connect_CreateUserCallbackInfo* Data);
typedef struct EOS_Connect_AddNotifyAuthExpirationOptions { int32_t ApiVersion; } EOS_Connect_AddNotifyAuthExpirationOptions;
typedef struct EOS_Connect_AuthExpirationCallbackInfo { void* ClientData; EOS_ProductUserId LocalUserId; } EOS_Connect_AuthExpirationCallbackInfo;
typedef void (EOS_CALL* EOS_Connect_OnAuthExpirationCallback)(const EOS_Connect_AuthExpirationCallbackInfo* Data);
EOS_DECLARE_FUNC(void) EOS_Connect_CreateDeviceId(EOS_HConnect Handle, const EOS_Connect_CreateDeviceIdOptions* Options, void* ClientData, const EOS_Connect_OnCreateDeviceIdCallback CompletionDelegate);
EOS_DECLARE_FUNC(void) EOS_Connect_DeleteDeviceId(EOS_HConnect Handle, const EOS_Connect_DeleteDeviceIdOptions* Options, void* ClientData, const EOS_Connect_OnDeleteDeviceIdCallback CompletionDelegate);
EOS_DECLARE_FUNC(void) EOS_Connect_Login(EOS_HConnect Handle, const EOS_Connect_LoginOptions* Options, void* ClientData, const EOS_Connect_OnLoginCallback CompletionDelegate);
EOS_DECLARE_FUNC(void) EOS_Connect_CreateUser(EOS_HConnect Handle, const EOS_Connect_CreateUserOptions* Options, void* ClientData, const EOS_Connect_OnCreateUserCallback CompletionDelegate);
EOS_DECLARE_FUNC(EOS_ELoginStatus) EOS_Connect_GetLoginStatus(EOS_HConnect Handle, EOS_ProductUserId LocalUserId);
EOS_DECLARE_FUNC(EOS_NotificationId) EOS_Connect_AddNotifyAuthExpiration(EOS_HConnect Handle, const EOS_Connect_AddNotifyAuthExpirationOptions* Options, void* ClientData, const EOS_Connect_OnAuthExpirationCallback Notification);
EOS_DECLARE_FUNC(void) EOS_Connect_RemoveNotifyAuthExpiration(EOS_HConnect Handle, EOS_NotificationId InId);
