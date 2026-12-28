// see eos_common.h
#pragma once
#include "eos_common.h"
#define EOS_P2P_MAX_PACKET_SIZE 1170
#define EOS_P2P_SOCKETID_SOCKETNAME_SIZE 33
#define EOS_P2P_SOCKETID_API_LATEST 1
#define EOS_P2P_SENDPACKET_API_LATEST 3
#define EOS_P2P_RECEIVEPACKET_API_LATEST 2
#define EOS_P2P_ADDNOTIFYPEERCONNECTIONREQUEST_API_LATEST 1
#define EOS_P2P_ADDNOTIFYPEERCONNECTIONCLOSED_API_LATEST 1
#define EOS_P2P_ACCEPTCONNECTION_API_LATEST 1
#define EOS_P2P_CLOSECONNECTION_API_LATEST 1
#define EOS_P2P_CLOSECONNECTIONS_API_LATEST 1
#define EOS_P2P_SETRELAYCONTROL_API_LATEST 1
enum class EOS_EPacketReliability : int32_t { EOS_PR_UnreliableUnordered = 0, EOS_PR_ReliableUnordered = 1, EOS_PR_ReliableOrdered = 2 };
enum class EOS_ERelayControl : int32_t { EOS_RC_NoRelays = 0, EOS_RC_AllowRelays = 1, EOS_RC_ForceRelays = 2 };
enum class EOS_EConnectionClosedReason : int32_t { EOS_CCR_Unknown = 0, EOS_CCR_ClosedByLocalUser = 1, EOS_CCR_ClosedByPeer = 2, EOS_CCR_TimedOut = 3 };
typedef struct EOS_P2P_SocketId { int32_t ApiVersion; char SocketName[EOS_P2P_SOCKETID_SOCKETNAME_SIZE]; } EOS_P2P_SocketId;
typedef struct EOS_P2P_SendPacketOptions { int32_t ApiVersion; EOS_ProductUserId LocalUserId; EOS_ProductUserId RemoteUserId; const EOS_P2P_SocketId* SocketId; uint8_t Channel; uint32_t DataLengthBytes; const void* Data; EOS_Bool bAllowDelayedDelivery; EOS_EPacketReliability Reliability; EOS_Bool bDisableAutoAcceptConnection; } EOS_P2P_SendPacketOptions;
typedef struct EOS_P2P_ReceivePacketOptions { int32_t ApiVersion; EOS_ProductUserId LocalUserId; uint32_t MaxDataSizeBytes; const uint8_t* RequestedChannel; } EOS_P2P_ReceivePacketOptions;
typedef struct EOS_P2P_AddNotifyPeerConnectionRequestOptions { int32_t ApiVersion; EOS_ProductUserId LocalUserId; const EOS_P2P_SocketId* SocketId; } EOS_P2P_AddNotifyPeerConnectionRequestOptions;
typedef struct EOS_P2P_AddNotifyPeerConnectionClosedOptions { int32_t ApiVersion; EOS_ProductUserId LocalUserId; const EOS_P2P_SocketId* SocketId; } EOS_P2P_AddNotifyPeerConnectionClosedOptions;
typedef struct EOS_P2P_AcceptConnectionOptions { int32_t ApiVersion; EOS_ProductUserId LocalUserId; EOS_ProductUserId RemoteUserId; const EOS_P2P_SocketId* SocketId; } EOS_P2P_AcceptConnectionOptions;
typedef struct EOS_P2P_CloseConnectionOptions { int32_t ApiVersion; EOS_ProductUserId LocalUserId; EOS_ProductUserId RemoteUserId; const EOS_P2P_SocketId* SocketId; } EOS_P2P_CloseConnectionOptions;
typedef struct EOS_P2P_CloseConnectionsOptions { int32_t ApiVersion; EOS_ProductUserId LocalUserId; const EOS_P2P_SocketId* SocketId; } EOS_P2P_CloseConnectionsOptions;
typedef struct EOS_P2P_SetRelayControlOptions { int32_t ApiVersion; EOS_ERelayControl RelayControl; } EOS_P2P_SetRelayControlOptions;
typedef struct EOS_P2P_OnIncomingConnectionRequestInfo { void* ClientData; EOS_ProductUserId LocalUserId; EOS_ProductUserId RemoteUserId; const EOS_P2P_SocketId* SocketId; } EOS_P2P_OnIncomingConnectionRequestInfo;
typedef struct EOS_P2P_OnRemoteConnectionClosedInfo { void* ClientData; EOS_ProductUserId LocalUserId; EOS_ProductUserId RemoteUserId; const EOS_P2P_SocketId* SocketId; EOS_EConnectionClosedReason Reason; } EOS_P2P_OnRemoteConnectionClosedInfo;
typedef void (EOS_CALL* EOS_P2P_OnIncomingConnectionRequestCallback)(const EOS_P2P_OnIncomingConnectionRequestInfo* Data);
typedef void (EOS_CALL* EOS_P2P_OnRemoteConnectionClosedCallback)(const EOS_P2P_OnRemoteConnectionClosedInfo* Data);
EOS_DECLARE_FUNC(EOS_EResult) EOS_P2P_SendPacket(EOS_HP2P Handle, const EOS_P2P_SendPacketOptions* Options);
EOS_DECLARE_FUNC(EOS_EResult) EOS_P2P_ReceivePacket(EOS_HP2P Handle, const EOS_P2P_ReceivePacketOptions* Options, EOS_ProductUserId* OutPeerId, EOS_P2P_SocketId* OutSocketId, uint8_t* OutChannel, void* OutData, uint32_t* OutBytesWritten);
EOS_DECLARE_FUNC(EOS_NotificationId) EOS_P2P_AddNotifyPeerConnectionRequest(EOS_HP2P Handle, const EOS_P2P_AddNotifyPeerConnectionRequestOptions* Options, void* ClientData, EOS_P2P_OnIncomingConnectionRequestCallback ConnectionRequestHandler);
EOS_DECLARE_FUNC(void) EOS_P2P_RemoveNotifyPeerConnectionRequest(EOS_HP2P Handle, EOS_NotificationId NotificationId);
EOS_DECLARE_FUNC(EOS_NotificationId) EOS_P2P_AddNotifyPeerConnectionClosed(EOS_HP2P Handle, const EOS_P2P_AddNotifyPeerConnectionClosedOptions* Options, void* ClientData, EOS_P2P_OnRemoteConnectionClosedCallback ConnectionClosedHandler);
EOS_DECLARE_FUNC(void) EOS_P2P_RemoveNotifyPeerConnectionClosed(EOS_HP2P Handle, EOS_NotificationId NotificationId);
EOS_DECLARE_FUNC(EOS_EResult) EOS_P2P_AcceptConnection(EOS_HP2P Handle, const EOS_P2P_AcceptConnectionOptions* Options);
EOS_DECLARE_FUNC(EOS_EResult) EOS_P2P_CloseConnection(EOS_HP2P Handle, const EOS_P2P_CloseConnectionOptions* Options);
EOS_DECLARE_FUNC(EOS_EResult) EOS_P2P_CloseConnections(EOS_HP2P Handle, const EOS_P2P_CloseConnectionsOptions* Options);
EOS_DECLARE_FUNC(EOS_EResult) EOS_P2P_SetRelayControl(EOS_HP2P Handle, const EOS_P2P_SetRelayControlOptions* Options);
