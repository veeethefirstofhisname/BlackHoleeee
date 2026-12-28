// see eos_common.h
#pragma once
#include "eos_common.h"
#define EOS_LOBBY_CREATELOBBY_API_LATEST 10
#define EOS_LOBBY_DESTROYLOBBY_API_LATEST 1
#define EOS_LOBBY_JOINLOBBY_API_LATEST 5
#define EOS_LOBBY_JOINLOBBYBYID_API_LATEST 3
#define EOS_LOBBY_LEAVELOBBY_API_LATEST 1
#define EOS_LOBBY_CREATELOBBYSEARCH_API_LATEST 1
#define EOS_LOBBY_COPYLOBBYDETAILSHANDLE_API_LATEST 1
#define EOS_LOBBY_ADDNOTIFYLOBBYMEMBERSTATUSRECEIVED_API_LATEST 1
#define EOS_LOBBYSEARCH_SETLOBBYID_API_LATEST 1
#define EOS_LOBBYSEARCH_FIND_API_LATEST 1
#define EOS_LOBBYSEARCH_GETSEARCHRESULTCOUNT_API_LATEST 1
#define EOS_LOBBYSEARCH_COPYSEARCHRESULTBYINDEX_API_LATEST 1
#define EOS_LOBBYDETAILS_GETLOBBYOWNER_API_LATEST 1
#define EOS_LOBBYDETAILS_GETMEMBERCOUNT_API_LATEST 1
#define EOS_LOBBYDETAILS_GETMEMBERBYINDEX_API_LATEST 1
typedef const char* EOS_LobbyId; typedef struct EOS_LobbyDetailsHandle* EOS_HLobbyDetails; typedef struct EOS_LobbySearchHandle* EOS_HLobbySearch;
enum class EOS_ELobbyPermissionLevel : int32_t { EOS_LPL_PUBLICADVERTISED = 0, EOS_LPL_JOINVIAPRESENCE = 1, EOS_LPL_INVITEONLY = 2 };
enum class EOS_ELobbyMemberStatus : int32_t { EOS_LMS_JOINED = 0, EOS_LMS_LEFT = 1, EOS_LMS_DISCONNECTED = 2, EOS_LMS_KICKED = 3, EOS_LMS_PROMOTED = 4, EOS_LMS_CLOSED = 5 };
typedef struct EOS_Lobby_LocalRTCOptions EOS_Lobby_LocalRTCOptions;
typedef struct EOS_Lobby_CreateLobbyOptions { int32_t ApiVersion; EOS_ProductUserId LocalUserId; uint32_t MaxLobbyMembers; EOS_ELobbyPermissionLevel PermissionLevel; EOS_Bool bPresenceEnabled; EOS_Bool bAllowInvites; const char* BucketId; EOS_Bool bDisableHostMigration; EOS_Bool bEnableRTCRoom; const EOS_Lobby_LocalRTCOptions* LocalRTCOptions; EOS_LobbyId LobbyId; EOS_Bool bEnableJoinById; EOS_Bool bRejoinAfterKickRequiresInvite; } EOS_Lobby_CreateLobbyOptions;
#define FAKE_LOBBY_INFO(Name) typedef struct Name##CallbackInfo { EOS_EResult ResultCode; void* ClientData; EOS_LobbyId LobbyId; } Name##CallbackInfo;
FAKE_LOBBY_INFO(EOS_Lobby_CreateLobby) FAKE_LOBBY_INFO(EOS_Lobby_DestroyLobby) FAKE_LOBBY_INFO(EOS_Lobby_JoinLobby) FAKE_LOBBY_INFO(EOS_Lobby_JoinLobbyById) FAKE_LOBBY_INFO(EOS_Lobby_LeaveLobby)
typedef void (EOS_CALL* EOS_Lobby_OnCreateLobbyCallback)(const EOS_Lobby_CreateLobbyCallbackInfo* Data);
typedef void (EOS_CALL* EOS_Lobby_OnDestroyLobbyCallback)(const EOS_Lobby_DestroyLobbyCallbackInfo* Data);
typedef void (EOS_CALL* EOS_Lobby_OnJoinLobbyCallback)(const EOS_Lobby_JoinLobbyCallbackInfo* Data);
typedef void (EOS_CALL* EOS_Lobby_OnJoinLobbyByIdCallback)(const EOS_Lobby_JoinLobbyByIdCallbackInfo* Data);
typedef void (EOS_CALL* EOS_Lobby_OnLeaveLobbyCallback)(const EOS_Lobby_LeaveLobbyCallbackInfo* Data);
typedef struct EOS_Lobby_DestroyLobbyOptions { int32_t ApiVersion; EOS_ProductUserId LocalUserId; EOS_LobbyId LobbyId; } EOS_Lobby_DestroyLobbyOptions;
typedef struct EOS_Lobby_LeaveLobbyOptions { int32_t ApiVersion; EOS_ProductUserId LocalUserId; EOS_LobbyId LobbyId; } EOS_Lobby_LeaveLobbyOptions;
typedef struct EOS_Lobby_JoinLobbyOptions { int32_t ApiVersion; EOS_HLobbyDetails LobbyDetailsHandle; EOS_ProductUserId LocalUserId; EOS_Bool bPresenceEnabled; const EOS_Lobby_LocalRTCOptions* LocalRTCOptions; } EOS_Lobby_JoinLobbyOptions;
typedef struct EOS_Lobby_JoinLobbyByIdOptions { int32_t ApiVersion; EOS_LobbyId LobbyId; EOS_ProductUserId LocalUserId; EOS_Bool bPresenceEnabled; const EOS_Lobby_LocalRTCOptions* LocalRTCOptions; } EOS_Lobby_JoinLobbyByIdOptions;
typedef struct EOS_Lobby_CreateLobbySearchOptions { int32_t ApiVersion; uint32_t MaxResults; } EOS_Lobby_CreateLobbySearchOptions;
typedef struct EOS_Lobby_CopyLobbyDetailsHandleOptions { int32_t ApiVersion; EOS_LobbyId LobbyId; EOS_ProductUserId LocalUserId; } EOS_Lobby_CopyLobbyDetailsHandleOptions;
typedef struct EOS_Lobby_AddNotifyLobbyMemberStatusReceivedOptions { int32_t ApiVersion; } EOS_Lobby_AddNotifyLobbyMemberStatusReceivedOptions;
typedef struct EOS_Lobby_LobbyMemberStatusReceivedCallbackInfo { void* ClientData; EOS_LobbyId LobbyId; EOS_ProductUserId TargetUserId; EOS_ELobbyMemberStatus CurrentStatus; } EOS_Lobby_LobbyMemberStatusReceivedCallbackInfo;
typedef void (EOS_CALL* EOS_Lobby_OnLobbyMemberStatusReceivedCallback)(const EOS_Lobby_LobbyMemberStatusReceivedCallbackInfo* Data);
typedef struct EOS_LobbySearch_SetLobbyIdOptions { int32_t ApiVersion; EOS_LobbyId LobbyId; } EOS_LobbySearch_SetLobbyIdOptions;
typedef struct EOS_LobbySearch_FindOptions { int32_t ApiVersion; EOS_ProductUserId LocalUserId; } EOS_LobbySearch_FindOptions;
typedef struct EOS_LobbySearch_FindCallbackInfo { EOS_EResult ResultCode; void* ClientData; } EOS_LobbySearch_FindCallbackInfo;
typedef void (EOS_CALL* EOS_LobbySearch_OnFindCallback)(const EOS_LobbySearch_FindCallbackInfo* Data);
typedef struct EOS_LobbySearch_GetSearchResultCountOptions { int32_t ApiVersion; } EOS_LobbySearch_GetSearchResultCountOptions;
typedef struct EOS_LobbySearch_CopySearchResultByIndexOptions { int32_t ApiVersion; uint32_t LobbyIndex; } EOS_LobbySearch_CopySearchResultByIndexOptions;
typedef struct EOS_LobbyDetails_GetLobbyOwnerOptions { int32_t ApiVersion; } EOS_LobbyDetails_GetLobbyOwnerOptions;
typedef struct EOS_LobbyDetails_GetMemberCountOptions { int32_t ApiVersion; } EOS_LobbyDetails_GetMemberCountOptions;
typedef struct EOS_LobbyDetails_GetMemberByIndexOptions { int32_t ApiVersion; uint32_t MemberIndex; } EOS_LobbyDetails_GetMemberByIndexOptions;
EOS_DECLARE_FUNC(void) EOS_Lobby_CreateLobby(EOS_HLobby Handle, const EOS_Lobby_CreateLobbyOptions* Options, void* ClientData, const EOS_Lobby_OnCreateLobbyCallback CompletionDelegate);
EOS_DECLARE_FUNC(void) EOS_Lobby_DestroyLobby(EOS_HLobby Handle, const EOS_Lobby_DestroyLobbyOptions* Options, void* ClientData, const EOS_Lobby_OnDestroyLobbyCallback CompletionDelegate);
EOS_DECLARE_FUNC(void) EOS_Lobby_LeaveLobby(EOS_HLobby Handle, const EOS_Lobby_LeaveLobbyOptions* Options, void* ClientData, const EOS_Lobby_OnLeaveLobbyCallback CompletionDelegate);
EOS_DECLARE_FUNC(void) EOS_Lobby_JoinLobby(EOS_HLobby Handle, const EOS_Lobby_JoinLobbyOptions* Options, void* ClientData, const EOS_Lobby_OnJoinLobbyCallback CompletionDelegate);
EOS_DECLARE_FUNC(void) EOS_Lobby_JoinLobbyById(EOS_HLobby Handle, const EOS_Lobby_JoinLobbyByIdOptions* Options, void* ClientData, const EOS_Lobby_OnJoinLobbyByIdCallback CompletionDelegate);
EOS_DECLARE_FUNC(EOS_EResult) EOS_Lobby_CreateLobbySearch(EOS_HLobby Handle, const EOS_Lobby_CreateLobbySearchOptions* Options, EOS_HLobbySearch* OutLobbySearchHandle);
EOS_DECLARE_FUNC(EOS_EResult) EOS_Lobby_CopyLobbyDetailsHandle(EOS_HLobby Handle, const EOS_Lobby_CopyLobbyDetailsHandleOptions* Options, EOS_HLobbyDetails* OutLobbyDetailsHandle);
EOS_DECLARE_FUNC(EOS_NotificationId) EOS_Lobby_AddNotifyLobbyMemberStatusReceived(EOS_HLobby Handle, const EOS_Lobby_AddNotifyLobbyMemberStatusReceivedOptions* Options, void* ClientData, const EOS_Lobby_OnLobbyMemberStatusReceivedCallback NotificationFn);
EOS_DECLARE_FUNC(void) EOS_Lobby_RemoveNotifyLobbyMemberStatusReceived(EOS_HLobby Handle, EOS_NotificationId InId);
EOS_DECLARE_FUNC(EOS_EResult) EOS_LobbySearch_SetLobbyId(EOS_HLobbySearch Handle, const EOS_LobbySearch_SetLobbyIdOptions* Options);
EOS_DECLARE_FUNC(void) EOS_LobbySearch_Find(EOS_HLobbySearch Handle, const EOS_LobbySearch_FindOptions* Options, void* ClientData, const EOS_LobbySearch_OnFindCallback CompletionDelegate);
EOS_DECLARE_FUNC(uint32_t) EOS_LobbySearch_GetSearchResultCount(EOS_HLobbySearch Handle, const EOS_LobbySearch_GetSearchResultCountOptions* Options);
EOS_DECLARE_FUNC(EOS_EResult) EOS_LobbySearch_CopySearchResultByIndex(EOS_HLobbySearch Handle, const EOS_LobbySearch_CopySearchResultByIndexOptions* Options, EOS_HLobbyDetails* OutLobbyDetailsHandle);
EOS_DECLARE_FUNC(void) EOS_LobbySearch_Release(EOS_HLobbySearch LobbySearchHandle);
EOS_DECLARE_FUNC(EOS_ProductUserId) EOS_LobbyDetails_GetLobbyOwner(EOS_HLobbyDetails Handle, const EOS_LobbyDetails_GetLobbyOwnerOptions* Options);
EOS_DECLARE_FUNC(uint32_t) EOS_LobbyDetails_GetMemberCount(EOS_HLobbyDetails Handle, const EOS_LobbyDetails_GetMemberCountOptions* Options);
EOS_DECLARE_FUNC(EOS_ProductUserId) EOS_LobbyDetails_GetMemberByIndex(EOS_HLobbyDetails Handle, const EOS_LobbyDetails_GetMemberByIndexOptions* Options);
EOS_DECLARE_FUNC(void) EOS_LobbyDetails_Release(EOS_HLobbyDetails LobbyHandle);
