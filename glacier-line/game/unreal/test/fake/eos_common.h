// Not the EOS SDK of Epic: only the names that GlFriends.cpp uses, written down from the public description, with a small service inside the program (fake_eos.cpp). The real headers lie in Engine/Source/ThirdParty/EOSSDK
#pragma once
#include <cstdint>
#define EOS_CALL
#define EOS_DECLARE_FUNC(ret) extern "C" __attribute__((visibility("default"))) ret
typedef int32_t EOS_Bool;
#define EOS_TRUE 1
#define EOS_FALSE 0
typedef uint64_t EOS_NotificationId;
#define EOS_INVALID_NOTIFICATIONID ((EOS_NotificationId)0)
enum class EOS_EResult : int32_t { EOS_Success = 0, EOS_NoConnection = 1, EOS_InvalidCredentials = 2, EOS_InvalidUser = 3, EOS_InvalidAuth = 4, EOS_AccessDenied = 5, EOS_MissingPermissions = 6, EOS_TooManyRequests = 8, EOS_AlreadyPending = 9, EOS_InvalidParameters = 10, EOS_InvalidRequest = 11, EOS_IncompatibleVersion = 13, EOS_NotConfigured = 14, EOS_AlreadyConfigured = 15, EOS_Canceled = 17, EOS_NotFound = 18, EOS_OperationWillRetry = 19, EOS_LimitExceeded = 22, EOS_DuplicateNotAllowed = 24, EOS_TimedOut = 27, EOS_ServiceFailure = 32, EOS_Lobby_NotOwner = 9000, EOS_Lobby_LobbyAlreadyExists = 9002, EOS_Lobby_TooManyPlayers = 9004, EOS_Lobby_NoPermission = 9005 };
EOS_DECLARE_FUNC(EOS_Bool) EOS_EResult_IsOperationComplete(EOS_EResult Result);
EOS_DECLARE_FUNC(const char*) EOS_EResult_ToString(EOS_EResult Result);
typedef struct EOS_PlatformHandle* EOS_HPlatform; typedef struct EOS_ConnectHandle* EOS_HConnect; typedef struct EOS_LobbyHandle* EOS_HLobby; typedef struct EOS_P2PHandle* EOS_HP2P;
typedef struct EOS_ProductUserIdDetails* EOS_ProductUserId; typedef struct EOS_ContinuanceTokenDetails* EOS_ContinuanceToken;
#define EOS_PRODUCTUSERID_MAX_LENGTH 32
EOS_DECLARE_FUNC(EOS_EResult) EOS_ProductUserId_ToString(EOS_ProductUserId AccountId, char* OutBuffer, int32_t* InOutBufferLength);
enum class EOS_EExternalCredentialType : int32_t { EOS_ECT_EPIC = 0, EOS_ECT_DEVICEID_ACCESS_TOKEN = 10 };
enum class EOS_ELoginStatus : int32_t { EOS_LS_NotLoggedIn = 0, EOS_LS_UsingLocalProfile = 1, EOS_LS_LoggedIn = 2 };
