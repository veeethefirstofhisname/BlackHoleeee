// How it works
//
//   signing in    the computer gets a name without a person behind it (a "device id"), once; that is all the service knows about the player
//   the host      opens a lobby whose own number is made of the code. The lobby is only the book of the guests, no byte of the game goes through it
//   a guest       looks for the lobby with this number, goes in and reads who owns it
//   then          packets from computer to computer, over a relay when the routers do not let them through directly
//
// The library calls back in the middle of its own work. There only a note is written (FNotes), everything happens in our Tick().
// No pointer of ours goes into the library, only numbers: an answer that comes after we are gone finds nobody and is harmless.
//
//   channel 0, safe      0 or 1 and a piece (FGlPieces); 2 and more: words between the two FGlFriends, see EWord
//   channel 1, quick     last byte of the number of this visit, then the parcel
#include "GlFriends.h"

#include "GlacierLine.h"
#include "GlPlayer.h"
#include "GlCore.h"

#ifndef GL_FRIENDS
#define GL_FRIENDS 0
#endif

namespace
{
	// 31 signs that nobody confuses, neither in writing nor on the telephone
	const TCHAR* const Signs = TEXT("ABCDEFGHJKMNPQRSTUVWXYZ23456789");
	constexpr int32 CodeSigns = 8;
	bool IsSign(TCHAR C) { for (const TCHAR* S = Signs; *S; ++S) if (*S == C) return true; return false; }
}

FString FGlFriends::ReadCode(const FString& Written)
{
	FString Code;
	for (TCHAR C : Written)
	{
		if (C == TEXT('-') || C == TEXT(' ')) continue;
		if (C >= TEXT('a') && C <= TEXT('z')) C = static_cast<TCHAR>(C - TEXT('a') + TEXT('A'));
		if (!IsSign(C)) return FString();
		Code.AppendChar(C);
	}
	return Code.Len() == CodeSigns ? Code : FString();
}

FString FGlFriends::ShowCode(const FString& Code) { return Code.Len() == CodeSigns ? Code.Left(CodeSigns / 2) + TEXT("-") + Code.RightChop(CodeSigns / 2) : Code; }

#if GL_FRIENDS

// Who makes the connection to the service. 1: the plug-in EOSShared of the engine, which has loaded the library and keeps it going; 0: we ourselves, with EOS_Platform_Create and our own tick
#ifndef GL_FRIENDS_PLUGIN
#define GL_FRIENDS_PLUGIN 1
#endif

#include "HAL/CriticalSection.h"
#include "HAL/PlatformProcess.h"
#include "Misc/Guid.h"
#include "Misc/ScopeLock.h"

#include "IEOSSDKManager.h"
#include "eos_common.h"
#include "eos_connect.h"
#include "eos_lobby.h"
#include "eos_p2p.h"
#include "eos_sdk.h"

namespace
{
	// ------------------------------------------------------------------ numbers
	constexpr double StepTime = 30;                    // seconds that every single step may take
	constexpr double SilentTime = 90, LeftTime = 4;    // so long nothing was heard: gone (the first loading of the valley can hold the game thread for a minute); the same when the service has said already that he has left
	constexpr double PulseTime = 3;                    // at least so often something is sent, so that the other side knows that we are there
	constexpr double KnockTime = 1;                    // a guest asks again and again until the host answers
	constexpr double LingerTime = 1;                   // the good-bye needs a moment on its way before the line is cut
	constexpr double AgainTime = 15;                   // a host without a code tries again
	constexpr int32 AtOnce = 3;                        // pieces of long parcels in one picture and for one computer
	constexpr int32 MostWaiting = 4000;                // pieces, about 3.5 MB: whoever does not take them any more is gone
	constexpr int32 MostPackets = 600;                 // taken in one picture
	constexpr uint8 SafeChannel = 0, QuickChannel = 1;
	const char* const LineName = "GlacierLine";        // name of the socket: letters and digits, at most 32
	constexpr uint64 SignCount = 31;
	const char* const Bucket = "glacier:friends:1";

	// ------------------------------------------------------------------ sentences
	const TCHAR* const NoCode = TEXT("Nobody has this code at the moment. Is every sign right, and is the valley of your friend open?");
	const TCHAR* const NoAnswer = TEXT("The computer of your friend does not answer.");
	const TCHAR* const Lost = TEXT("The connection to your friend was lost.");
	const TCHAR* const Ended = TEXT("Your friend has ended the game.");
	const TCHAR* const NoInternet = TEXT("This computer has no connection to the internet.");
	const TCHAR* const NoService = TEXT("The service that connects friends cannot be reached at the moment. Please try again a little later.");
	const TCHAR* const BadNumbers = TEXT("The service for friends does not accept this game. The numbers in the file friends.json have to be checked.");

	// ------------------------------------------------------------------ the five numbers of the owner
	struct FNumbers { std::string Product, Sandbox, Deployment, Client, Secret; bool bGood = false; };
	const FNumbers& Numbers()
	{
		static const FNumbers One = []
		{
			FNumbers N;
			std::vector<std::uint8_t> File;
			if (!GlCore::Read("friends.json", File)) return N;
			// an old editor of Windows puts three bytes in front of the text
			if (File.size() > 3 && File[0] == 0xEF && File[1] == 0xBB && File[2] == 0xBF) File.erase(File.begin(), File.begin() + 3);
			gl::Json All;
			std::string Why;
			if (!gl::Json::parse(File, All, Why)) { UE_LOG(LogGlacierLine, Error, TEXT("friends: friends.json cannot be read: %s"), *GlCore::Text(Why)); return N; }
			N.bGood = true;
			const auto Take = [&N, &All](const char* Key)
			{
				std::string Text = All[Key].text();
				while (!Text.empty() && Text.back() == ' ') Text.pop_back();
				while (!Text.empty() && Text.front() == ' ') Text.erase(Text.begin());
				if (Text.empty()) { N.bGood = false; UE_LOG(LogGlacierLine, Error, TEXT("friends: \"%s\" is missing in friends.json"), UTF8_TO_TCHAR(Key)); }
				return Text;
			};
			N.Product = Take("product id");
			N.Sandbox = Take("sandbox id");
			N.Deployment = Take("deployment id");
			N.Client = Take("client id");
			N.Secret = Take("client secret");
			return N;
		}();
		return One;
	}

	// ------------------------------------------------------------------ notes
	/// what the library has answered or told. The small number of the kind travels through the library together with the visit it belongs to
	enum class EWhat : uint8 { DeviceMade, DeviceGone, SignedIn, UserMade, Expires, LobbyMade, Found, WentIn, Left, Member, Asks, Cut };
	struct FNote
	{
		EWhat What = EWhat::Left;
		uint32 Visit = 0;
		EOS_EResult Result = EOS_EResult::EOS_Success;
		EOS_ProductUserId User = nullptr;
		EOS_ContinuanceToken Token = nullptr;
		std::string Lobby;
		int32 Extra = 0;
	};

	/// The box where the notes fall in. It is found by its number; when its owner is gone there is none
	struct FNotes { TArray<FNote> List; };
	struct FBoxes { FCriticalSection Lock; TMap<uint32, FNotes*> All; uint32 Next = 0; };
	FBoxes& Boxes() { static FBoxes One; return One; }

	/// 24 bits box, 32 bits visit, 8 bits kind: fits into the pointer that the library gives back
	void* Mark(uint32 Box, uint32 Visit, EWhat What) { return reinterpret_cast<void*>((static_cast<UPTRINT>(Box) << 40) | (static_cast<UPTRINT>(Visit) << 8) | static_cast<UPTRINT>(What)); }
	void Drop(void* Data, FNote&& Note)
	{
		const UPTRINT M = reinterpret_cast<UPTRINT>(Data);
		Note.What = static_cast<EWhat>(M & 255);
		Note.Visit = static_cast<uint32>(M >> 8);
		FBoxes& B = Boxes();
		FScopeLock Hold(&B.Lock);
		if (FNotes** Box = B.All.Find(static_cast<uint32>(M >> 40))) (*Box)->List.Add(MoveTemp(Note));
	}

	template <class T> void EOS_CALL Answer(const T* Info)
	{
		// "I try it again by myself" is no answer yet
		if (!Info || !EOS_EResult_IsOperationComplete(Info->ResultCode)) return;
		FNote Note;
		Note.Result = Info->ResultCode;
		if constexpr (requires { Info->LocalUserId; }) Note.User = Info->LocalUserId;
		if constexpr (requires { Info->ContinuanceToken; }) Note.Token = Info->ContinuanceToken;
		if constexpr (requires { Info->LobbyId; }) if (Info->LobbyId) Note.Lobby = Info->LobbyId;
		Drop(Info->ClientData, MoveTemp(Note));
	}
	void EOS_CALL Expires(const EOS_Connect_AuthExpirationCallbackInfo* Info) { if (Info) Drop(Info->ClientData, FNote()); }
	void EOS_CALL Member(const EOS_Lobby_LobbyMemberStatusReceivedCallbackInfo* Info)
	{
		if (!Info) return;
		FNote Note;
		Note.User = Info->TargetUserId;
		if (Info->LobbyId) Note.Lobby = Info->LobbyId;
		Note.Extra = static_cast<int32>(Info->CurrentStatus);
		Drop(Info->ClientData, MoveTemp(Note));
	}
	void EOS_CALL Asks(const EOS_P2P_OnIncomingConnectionRequestInfo* Info) { if (!Info) return; FNote Note; Note.User = Info->RemoteUserId; Drop(Info->ClientData, MoveTemp(Note)); }
	void EOS_CALL IsCut(const EOS_P2P_OnRemoteConnectionClosedInfo* Info) { if (!Info) return; FNote Note; Note.User = Info->RemoteUserId; Note.Extra = static_cast<int32>(Info->Reason); Drop(Info->ClientData, MoveTemp(Note)); }

	// ------------------------------------------------------------------ the connection to the service
	/// Some versions of the plug-in only load the library and start it when the first one asks. Asking twice is harmless
	template <class T> bool Started(T* Manager)
	{
		if (!Manager) return false;
		if constexpr (requires { Manager->Initialize(); }) { if (!Manager->IsInitialized()) (void)Manager->Initialize(); }
		return Manager->IsInitialized();
	}
#if GL_FRIENDS_PLUGIN
	/// Sets what this version of the plug-in has, and leaves the rest alone
	template <class T> void FillIn(T& Config, const FNumbers& N)
	{
		Config.Name = TEXT("GlacierLine");
		Config.ProductId = GlCore::Text(N.Product);
		Config.SandboxId = GlCore::Text(N.Sandbox);
		Config.DeploymentId = GlCore::Text(N.Deployment);
		Config.ClientId = GlCore::Text(N.Client);
		Config.ClientSecret = GlCore::Text(N.Secret);
		// Only for files that a game keeps at the service, which we never do. But without 64 signs here some versions refuse everything
		if constexpr (requires { Config.EncryptionKey = FString(); }) Config.EncryptionKey = TEXT("1111111111111111111111111111111111111111111111111111111111111111");
		if constexpr (requires { Config.ClientEncryptionKey = FString(); }) Config.ClientEncryptionKey = TEXT("1111111111111111111111111111111111111111111111111111111111111111");      // the same under its newer name
		// the window of the shop that would lie over the game
		if constexpr (requires { Config.bDisableOverlay = true; }) Config.bDisableOverlay = true;
		if constexpr (requires { Config.bDisableSocialOverlay = true; }) Config.bDisableSocialOverlay = true;
	}
	struct FService
	{
		IEOSPlatformHandlePtr Held;
		EOS_HPlatform Handle = nullptr;
		bool Open(const FNumbers& N)
		{
			IEOSSDKManager* Manager = IEOSSDKManager::Get();
			if (!Started(Manager)) { UE_LOG(LogGlacierLine, Error, TEXT("friends: the plug-in EOSShared is not running")); return false; }
			FEOSSDKPlatformConfig Config;
			FillIn(Config, N);
			// "it is there already" is a good answer, too: in the editor every game begins here anew
			Manager->AddPlatformConfig(Config);
			Held = Manager->CreatePlatform(Config.Name);
			if (Held.IsValid()) Handle = *Held;
			return Handle != nullptr;
		}
		/// the plug-in does it, too, but perhaps not in every picture
		void Tick() { if (Handle) EOS_Platform_Tick(Handle); }
		void Shut() { Handle = nullptr; Held.Reset(); }
	};
#else
	struct FService
	{
		EOS_HPlatform Handle = nullptr;
		bool Open(const FNumbers& N)
		{
			// the plug-in has still loaded and started the library; a second EOS_Initialize would be refused
			IEOSSDKManager* Manager = IEOSSDKManager::Get();
			if (!Started(Manager)) { UE_LOG(LogGlacierLine, Error, TEXT("friends: the plug-in EOSShared is not running")); return false; }
			EOS_Platform_Options How = {};
			How.ApiVersion = EOS_PLATFORM_OPTIONS_API_LATEST;
			How.ProductId = N.Product.c_str();
			How.SandboxId = N.Sandbox.c_str();
			How.DeploymentId = N.Deployment.c_str();
			How.ClientCredentials.ClientId = N.Client.c_str();
			How.ClientCredentials.ClientSecret = N.Secret.c_str();
			How.Flags = EOS_PF_DISABLE_OVERLAY;
			Handle = EOS_Platform_Create(&How);
			return Handle != nullptr;
		}
		void Tick() { if (Handle) EOS_Platform_Tick(Handle); }
		void Shut() { if (Handle) EOS_Platform_Release(Handle); Handle = nullptr; }
	};
#endif
}

// ================================================================== the inside
struct FGlFriends::FInside
{
	/// Between the two FGlFriends, first byte on the safe channel. Hello and Welcome carry the number of the visit (4 bytes); Bye a reason
	enum class EWord : uint8 { Hello = 2, Welcome = 3, Bye = 4, Pulse = 5 };
	enum class EBye : uint8 { Ends = 0, Full = 1, Unknown = 2 };
	enum class EStep : uint8 { Idle, Forget, Device, SignIn, NewUser, Make, Look, GoIn, GoInById, Knock, Ready, Waits };
	enum class ERole : uint8 { None, Host, Guest };

	/// another computer whose packets are taken. For a guest there is only one, at place 0: the host. For the host the places are the numbers
	struct FPeer
	{
		EOS_ProductUserId User = nullptr;
		uint32 Stamp = 0;                                  // the number of the visit, made by the guest
		double Heard = 0, Sent = 0;                        // on our clock
		bool bLeft = false;                                // the service says that he has gone out of the lobby
		FGlPieces Coming;
		TArray<TArray<uint8>> Going;
	};
	/// somebody who has knocked but is no guest (yet)
	struct FStranger { EOS_ProductUserId User = nullptr; double Since = 0, Looked = -1; bool bIn = false, bAnswered = false; };
	struct FEvent { enum class EKind : uint8 { Came, Gone, Parcel } Kind; int32 Who; TArray<uint8> Bytes; };

	const uint32 Box;
	FNotes Notes;
	FService Service;
	EOS_HConnect Connect = nullptr;
	EOS_HLobby Lobby = nullptr;
	EOS_HP2P Line = nullptr;
	EOS_ProductUserId Me = nullptr;

	ERole Role = ERole::None;
	EStep Step = EStep::Idle;
	EState Shown = EState::Closed;
	FString Code, Sentence;
	uint32 Visit = 0;                                 // grows with every game: answers for an older one are only looked at to tidy up
	double Clock = 0, Since = 0;                      // seconds; since when this step lasts
	bool bRenewed = false;                            // a new device id has been tried in this visit
	bool bRefresh = false;                            // the entry at the service is being made longer while the game goes on
	double RefreshAt = 0;
	int32 Tries = 0;                                  // codes that somebody else had already
	std::string LobbyIn;                              // the lobby we are in
	EOS_HLobbySearch Search = nullptr;
	EOS_HLobbyDetails Details = nullptr;
	EOS_NotificationId ExpiryNote = EOS_INVALID_NOTIFICATIONID, MemberNote = EOS_INVALID_NOTIFICATIONID, AskNote = EOS_INVALID_NOTIFICATIONID, CutNote = EOS_INVALID_NOTIFICATIONID;

	FPeer Peers[MostGuests + 1];
	TArray<FStranger> Strangers;
	TArray<FEvent> Events;
	uint32 Stamp = 0;                                 // guest: the number of this visit
	double Knocked = 0;

	// the end of the last game: the line still stands for a moment, and what comes next waits
	double Lingers = -1;                              // until then, on our clock. < 0: no line stands
	int32 Leaving = 0;                                // lobbies that we are leaving
	double LeavingSince = 0;
	ERole Next = ERole::None;
	FString NextCode;

	FInside() : Box([] { FBoxes& B = Boxes(); FScopeLock Hold(&B.Lock); B.Next = B.Next % 0xFFFFFFu + 1; return B.Next; }())
	{
		FBoxes& B = Boxes();
		FScopeLock Hold(&B.Lock);
		B.All.Add(Box, &Notes);
	}
	~FInside()
	{
		const bool bWas = Lingers >= 0 || Role != ERole::None || Leaving > 0;
		Close();
		// the program ends: the good-bye still has to go out, there will be no other picture
		if (bWas && Service.Handle) for (int32 I = 0; I < 30 && (I < 10 || Leaving > 0); ++I) { EOS_Platform_Tick(Service.Handle); Read(true); FPlatformProcess::Sleep(.01f); }
		CutLines();
		if (Connect && ExpiryNote != EOS_INVALID_NOTIFICATIONID) EOS_Connect_RemoveNotifyAuthExpiration(Connect, ExpiryNote);
		Service.Shut();
		FBoxes& B = Boxes();
		FScopeLock Hold(&B.Lock);
		B.All.Remove(Box);
	}

	void* Note(EWhat What) const { return Mark(Box, Visit, What); }
	void Go(EStep To) { Step = To; Since = Clock; }
	static const TCHAR* Text(EOS_EResult Result) { static FString Last; Last = UTF8_TO_TCHAR(EOS_EResult_ToString(Result)); return *Last; }
	static bool Same(EOS_ProductUserId A, EOS_ProductUserId B)
	{
		if (A == B || !A || !B) return A == B;
		char One[EOS_PRODUCTUSERID_MAX_LENGTH + 1] = {}, Two[EOS_PRODUCTUSERID_MAX_LENGTH + 1] = {};
		int32_t LongOne = sizeof(One), LongTwo = sizeof(Two);
		return EOS_ProductUserId_ToString(A, One, &LongOne) == EOS_EResult::EOS_Success && EOS_ProductUserId_ToString(B, Two, &LongTwo) == EOS_EResult::EOS_Success && std::string(One) == Two;
	}
	/// the code as the number of a lobby: only letters and digits, and no other game has them
	static std::string LobbyOf(const FString& Its) { return "GlacierLine" + GlCore::Text(Its); }

	// ------------------------------------------------------------------ what goes wrong
	static const TCHAR* Why(EOS_EResult Result)
	{
		switch (Result)
		{
		case EOS_EResult::EOS_NoConnection: return NoInternet;
		case EOS_EResult::EOS_InvalidCredentials:
		case EOS_EResult::EOS_InvalidAuth:
		case EOS_EResult::EOS_AccessDenied:
		case EOS_EResult::EOS_MissingPermissions:
		case EOS_EResult::EOS_NotConfigured: return BadNumbers;
		default: return NoService;
		}
	}
	/// A guest goes back to his menu. A host plays on, and it is tried again later
	void Fail(const TCHAR* What)
	{
		UE_LOG(LogGlacierLine, Warning, TEXT("friends: %s (step %d)"), What, static_cast<int32>(Step));
		const bool bHost = Role == ERole::Host;
		if (!bHost) Close();
		Sentence = What;
		Shown = EState::Failed;
		if (bHost) { ++Visit; Relisten(); Go(EStep::Waits); }
	}
	void Fail(EOS_EResult Result) { UE_LOG(LogGlacierLine, Warning, TEXT("friends: the service says %s"), Text(Result)); Fail(Why(Result)); }

	// ------------------------------------------------------------------ beginning
	void Begin(ERole What, const FString& With)
	{
		Close();
		Shown = EState::Opening;
		if (Lingers >= 0 || Leaving > 0) { Next = What; NextCode = With; return; }
		++Visit;
		Role = What;
		Code = With;
		Tries = 0;
		bRenewed = false;
		if (Role == ERole::Guest) Stamp = FGuid::NewGuid().A | 1;
		SignIn();
	}
	/// Every way begins here. Whoever is known already goes straight on
	void SignIn()
	{
		if (!Service.Handle)
		{
			if (!Service.Open(Numbers())) { Fail(BadNumbers); return; }
			Connect = EOS_Platform_GetConnectInterface(Service.Handle);
			Lobby = EOS_Platform_GetLobbyInterface(Service.Handle);
			Line = EOS_Platform_GetP2PInterface(Service.Handle);
			EOS_P2P_SetRelayControlOptions Relay = {};
			Relay.ApiVersion = EOS_P2P_SETRELAYCONTROL_API_LATEST;
			Relay.RelayControl = EOS_ERelayControl::EOS_RC_AllowRelays;
			EOS_P2P_SetRelayControl(Line, &Relay);
			EOS_Connect_AddNotifyAuthExpirationOptions How = {};
			How.ApiVersion = EOS_CONNECT_ADDNOTIFYAUTHEXPIRATION_API_LATEST;
			ExpiryNote = EOS_Connect_AddNotifyAuthExpiration(Connect, &How, Mark(Box, 0, EWhat::Expires), &Expires);
		}
		// the entry at the service may have run out meanwhile, for example while the computer slept
		if (Me && EOS_Connect_GetLoginStatus(Connect, Me) != EOS_ELoginStatus::EOS_LS_LoggedIn) Me = nullptr;
		if (Me) { SignedIn(); return; }
		MakeDevice();
	}
	void MakeDevice()
	{
		Go(EStep::Device);
		EOS_Connect_CreateDeviceIdOptions How = {};
		How.ApiVersion = EOS_CONNECT_CREATEDEVICEID_API_LATEST;
		How.DeviceModel = "PC Windows";                   // nothing about this computer
		EOS_Connect_CreateDeviceId(Connect, &How, Note(EWhat::DeviceMade), &Answer<EOS_Connect_CreateDeviceIdCallbackInfo>);
	}
	void AskIn()
	{
		EOS_Connect_Credentials Pass = {};
		Pass.ApiVersion = EOS_CONNECT_CREDENTIALS_API_LATEST;
		Pass.Token = nullptr;                             // the library knows it
		Pass.Type = EOS_EExternalCredentialType::EOS_ECT_DEVICEID_ACCESS_TOKEN;
		EOS_Connect_UserLoginInfo Person = {};
		Person.ApiVersion = EOS_CONNECT_USERLOGININFO_API_LATEST;
		Person.DisplayName = "Player";                    // it wants one. The real name only goes to the friends, not to the service
		EOS_Connect_LoginOptions How = {};
		How.ApiVersion = EOS_CONNECT_LOGIN_API_LATEST;
		How.Credentials = &Pass;
		How.UserLoginInfo = &Person;
		EOS_Connect_Login(Connect, &How, Note(EWhat::SignedIn), &Answer<EOS_Connect_LoginCallbackInfo>);
	}
	void SignedIn() { if (Role == ERole::Host) Make(); else if (Role == ERole::Guest) Look(); }

	/// Two rented computers that were copied from the same picture of a disk have the same device id, and nobody can visit himself. A new one is made then, once
	bool Renew()
	{
		if (bRenewed) return false;
		bRenewed = true;
		LetGo();
		Me = nullptr;
		Go(EStep::Forget);
		UE_LOG(LogGlacierLine, Display, TEXT("friends: this computer gets a new device id"));
		EOS_Connect_DeleteDeviceIdOptions How = {};
		How.ApiVersion = EOS_CONNECT_DELETEDEVICEID_API_LATEST;
		EOS_Connect_DeleteDeviceId(Connect, &How, Note(EWhat::DeviceGone), &Answer<EOS_Connect_DeleteDeviceIdCallbackInfo>);
		return true;
	}

	/// from now on we hear who knocks and whose line breaks
	void Listen()
	{
		if (AskNote != EOS_INVALID_NOTIFICATIONID) return;
		const EOS_P2P_SocketId Name = Socket();
		EOS_P2P_AddNotifyPeerConnectionRequestOptions Ask = {};
		Ask.ApiVersion = EOS_P2P_ADDNOTIFYPEERCONNECTIONREQUEST_API_LATEST;
		Ask.LocalUserId = Me;
		Ask.SocketId = &Name;
		AskNote = EOS_P2P_AddNotifyPeerConnectionRequest(Line, &Ask, Note(EWhat::Asks), &Asks);
		EOS_P2P_AddNotifyPeerConnectionClosedOptions End = {};
		End.ApiVersion = EOS_P2P_ADDNOTIFYPEERCONNECTIONCLOSED_API_LATEST;
		End.LocalUserId = Me;
		End.SocketId = &Name;
		CutNote = EOS_P2P_AddNotifyPeerConnectionClosed(Line, &End, Note(EWhat::Cut), &IsCut);
		EOS_Lobby_AddNotifyLobbyMemberStatusReceivedOptions Who = {};
		Who.ApiVersion = EOS_LOBBY_ADDNOTIFYLOBBYMEMBERSTATUSRECEIVED_API_LATEST;
		MemberNote = EOS_Lobby_AddNotifyLobbyMemberStatusReceived(Lobby, &Who, Note(EWhat::Member), &Member);
	}

	// ------------------------------------------------------------------ the host
	static FString NewCode()
	{
		const FGuid Dice = FGuid::NewGuid();
		// 64 bits of it: 31 to the power of 8 are 40
		uint64 Number = (static_cast<uint64>(Dice.A ^ Dice.C) << 32) | (Dice.B ^ Dice.D);
		FString Out;
		for (int32 I = 0; I < CodeSigns; ++I) { Out.AppendChar(Signs[Number % SignCount]); Number /= SignCount; }
		return Out;
	}
	void Make()
	{
		if (Code.IsEmpty()) Code = NewCode();
		Go(EStep::Make);
		const std::string Name = LobbyOf(Code);
		EOS_Lobby_CreateLobbyOptions How = {};
		How.ApiVersion = EOS_LOBBY_CREATELOBBY_API_LATEST;
		How.LocalUserId = Me;
		How.MaxLobbyMembers = MostGuests + 1;
		How.PermissionLevel = EOS_ELobbyPermissionLevel::EOS_LPL_PUBLICADVERTISED;      // "public" means: whoever has the number finds it
		How.bPresenceEnabled = EOS_FALSE;
		How.bAllowInvites = EOS_FALSE;
		How.BucketId = Bucket;
		How.bDisableHostMigration = EOS_TRUE;
		How.bEnableRTCRoom = EOS_FALSE;
		How.LobbyId = Name.c_str();
		How.bEnableJoinById = EOS_TRUE;
		EOS_Lobby_CreateLobby(Lobby, &How, Note(EWhat::LobbyMade), &Answer<EOS_Lobby_CreateLobbyCallbackInfo>);
	}
	/// is this one in the book of our lobby?
	bool IsMember(EOS_ProductUserId User) const
	{
		if (LobbyIn.empty()) return false;
		EOS_Lobby_CopyLobbyDetailsHandleOptions How = {};
		How.ApiVersion = EOS_LOBBY_COPYLOBBYDETAILSHANDLE_API_LATEST;
		How.LobbyId = LobbyIn.c_str();
		How.LocalUserId = Me;
		EOS_HLobbyDetails Book = nullptr;
		if (EOS_Lobby_CopyLobbyDetailsHandle(Lobby, &How, &Book) != EOS_EResult::EOS_Success || !Book) return false;
		EOS_LobbyDetails_GetMemberCountOptions Many = {};
		Many.ApiVersion = EOS_LOBBYDETAILS_GETMEMBERCOUNT_API_LATEST;
		bool bIn = false;
		for (uint32 I = 0, N = EOS_LobbyDetails_GetMemberCount(Book, &Many); I < N && !bIn; ++I)
		{
			EOS_LobbyDetails_GetMemberByIndexOptions One = {};
			One.ApiVersion = EOS_LOBBYDETAILS_GETMEMBERBYINDEX_API_LATEST;
			One.MemberIndex = I;
			bIn = Same(EOS_LobbyDetails_GetMemberByIndex(Book, &One), User);
		}
		EOS_LobbyDetails_Release(Book);
		return bIn;
	}
	int32 PlaceOf(EOS_ProductUserId User) const { for (int32 I = 0; I <= MostGuests; ++I) if (Peers[I].User && Same(Peers[I].User, User)) return I; return INDEX_NONE; }
	/// a guest is gone. bCut: the line, too
	void Lose(int32 Guest, bool bCut)
	{
		const EOS_ProductUserId User = Peers[Guest].User;
		Peers[Guest] = FPeer();
		Events.Add({FEvent::EKind::Gone, Guest, {}});
		if (bCut) Hang(User);
		UE_LOG(LogGlacierLine, Display, TEXT("friends: guest %d is gone"), Guest);
	}
	void Admit(FStranger& Who, uint32 Number)
	{
		int32 Place = PlaceOf(Who.User);
		if (Place != INDEX_NONE && Peers[Place].Stamp == Number) { Welcome(Place); return; }          // he has not heard the first answer yet
		if (Place != INDEX_NONE) Lose(Place, false);                                                       // the same computer once more: its old game is over
		for (Place = 1; Place <= MostGuests && Peers[Place].User; ++Place) {}
		if (Place > MostGuests) { Bye(Who.User, EBye::Full); Who.bAnswered = true; return; }
		FPeer& P = Peers[Place];
		P.User = Who.User;
		P.Stamp = Number;
		P.Heard = P.Sent = Clock;
		Events.Add({FEvent::EKind::Came, Place, {}});
		Welcome(Place);
		UE_LOG(LogGlacierLine, Display, TEXT("friends: guest %d is there"), Place);
	}
	void Welcome(int32 Place) { Word(Peers[Place].User, EWord::Welcome, Peers[Place].Stamp); Peers[Place].Sent = Clock; }

	// ------------------------------------------------------------------ the guest
	void Look()
	{
		Go(EStep::Look);
		EOS_Lobby_CreateLobbySearchOptions New = {};
		New.ApiVersion = EOS_LOBBY_CREATELOBBYSEARCH_API_LATEST;
		New.MaxResults = 1;
		EOS_EResult Result = EOS_Lobby_CreateLobbySearch(Lobby, &New, &Search);
		if (Result != EOS_EResult::EOS_Success || !Search) { Fail(Result); return; }
		const std::string Name = LobbyOf(Code);
		EOS_LobbySearch_SetLobbyIdOptions By = {};
		By.ApiVersion = EOS_LOBBYSEARCH_SETLOBBYID_API_LATEST;
		By.LobbyId = Name.c_str();
		Result = EOS_LobbySearch_SetLobbyId(Search, &By);
		if (Result != EOS_EResult::EOS_Success) { Fail(Result); return; }
		EOS_LobbySearch_FindOptions Find = {};
		Find.ApiVersion = EOS_LOBBYSEARCH_FIND_API_LATEST;
		Find.LocalUserId = Me;
		EOS_LobbySearch_Find(Search, &Find, Note(EWhat::Found), &Answer<EOS_LobbySearch_FindCallbackInfo>);
	}
	static EOS_ProductUserId OwnerOf(EOS_HLobbyDetails Book)
	{
		EOS_LobbyDetails_GetLobbyOwnerOptions How = {};
		How.ApiVersion = EOS_LOBBYDETAILS_GETLOBBYOWNER_API_LATEST;
		return EOS_LobbyDetails_GetLobbyOwner(Book, &How);
	}
	void GoIn()
	{
		EOS_LobbySearch_GetSearchResultCountOptions Many = {};
		Many.ApiVersion = EOS_LOBBYSEARCH_GETSEARCHRESULTCOUNT_API_LATEST;
		if (EOS_LobbySearch_GetSearchResultCount(Search, &Many) == 0) { GoInById(); return; }
		EOS_LobbySearch_CopySearchResultByIndexOptions First = {};
		First.ApiVersion = EOS_LOBBYSEARCH_COPYSEARCHRESULTBYINDEX_API_LATEST;
		First.LobbyIndex = 0;
		if (EOS_LobbySearch_CopySearchResultByIndex(Search, &First, &Details) != EOS_EResult::EOS_Success || !Details) { GoInById(); return; }
		if (Same(OwnerOf(Details), Me)) { if (!Renew()) Fail(NoCode); return; }
		Go(EStep::GoIn);
		EOS_Lobby_JoinLobbyOptions How = {};
		How.ApiVersion = EOS_LOBBY_JOINLOBBY_API_LATEST;
		How.LobbyDetailsHandle = Details;
		How.LocalUserId = Me;
		How.bPresenceEnabled = EOS_FALSE;
		EOS_Lobby_JoinLobby(Lobby, &How, Note(EWhat::WentIn), &Answer<EOS_Lobby_JoinLobbyCallbackInfo>);
	}
	/// The search does not find a lobby that is full. This way we are told so, and whoever is quicker than the lists of the service gets in as well
	void GoInById()
	{
		Go(EStep::GoInById);
		const std::string Name = LobbyOf(Code);
		EOS_Lobby_JoinLobbyByIdOptions How = {};
		How.ApiVersion = EOS_LOBBY_JOINLOBBYBYID_API_LATEST;
		How.LobbyId = Name.c_str();
		How.LocalUserId = Me;
		How.bPresenceEnabled = EOS_FALSE;
		EOS_Lobby_JoinLobbyById(Lobby, &How, Note(EWhat::WentIn), &Answer<EOS_Lobby_JoinLobbyByIdCallbackInfo>);
	}
	void Knock()
	{
		EOS_ProductUserId Owner = Details ? OwnerOf(Details) : nullptr;
		if (!Owner)
		{
			EOS_Lobby_CopyLobbyDetailsHandleOptions How = {};
			How.ApiVersion = EOS_LOBBY_COPYLOBBYDETAILSHANDLE_API_LATEST;
			How.LobbyId = LobbyIn.c_str();
			How.LocalUserId = Me;
			EOS_HLobbyDetails Book = nullptr;
			if (EOS_Lobby_CopyLobbyDetailsHandle(Lobby, &How, &Book) == EOS_EResult::EOS_Success && Book) { Owner = OwnerOf(Book); EOS_LobbyDetails_Release(Book); }
		}
		LetGo();
		if (!Owner || Same(Owner, Me)) { Fail(NoAnswer); return; }
		Listen();
		Peers[0] = FPeer();
		Peers[0].User = Owner;
		Peers[0].Stamp = Stamp;
		Peers[0].Heard = Clock;
		Knocked = Clock;
		Word(Owner, EWord::Hello, Stamp);
		Go(EStep::Knock);
	}
	/// the results of the search
	void LetGo()
	{
		if (Details) { EOS_LobbyDetails_Release(Details); Details = nullptr; }
		if (Search) { EOS_LobbySearch_Release(Search); Search = nullptr; }
	}

	// ------------------------------------------------------------------ packets
	static EOS_P2P_SocketId Socket()
	{
		EOS_P2P_SocketId Name = {};
		Name.ApiVersion = EOS_P2P_SOCKETID_API_LATEST;
		FCStringAnsi::Strncpy(Name.SocketName, LineName, sizeof(Name.SocketName));
		return Name;
	}
	bool Put(EOS_ProductUserId To, const uint8* Bytes, int32 Size, bool bSafe) const
	{
		const EOS_P2P_SocketId Name = Socket();
		EOS_P2P_SendPacketOptions How = {};
		How.ApiVersion = EOS_P2P_SENDPACKET_API_LATEST;
		How.LocalUserId = Me;
		How.RemoteUserId = To;
		How.SocketId = &Name;
		How.Channel = bSafe ? SafeChannel : QuickChannel;
		How.DataLengthBytes = static_cast<uint32_t>(Size);
		How.Data = Bytes;
		How.bAllowDelayedDelivery = bSafe ? EOS_TRUE : EOS_FALSE;
		How.Reliability = bSafe ? EOS_EPacketReliability::EOS_PR_ReliableOrdered : EOS_EPacketReliability::EOS_PR_UnreliableUnordered;
		How.bDisableAutoAcceptConnection = EOS_FALSE;
		return EOS_P2P_SendPacket(Line, &How) == EOS_EResult::EOS_Success;
	}
	void Word(EOS_ProductUserId To, EWord What, uint32 Number) const
	{
		const uint8 Bytes[5] = {static_cast<uint8>(What), static_cast<uint8>(Number), static_cast<uint8>(Number >> 8), static_cast<uint8>(Number >> 16), static_cast<uint8>(Number >> 24)};
		Put(To, Bytes, 5, true);
	}
	void Bye(EOS_ProductUserId To, EBye Reason) const { Word(To, EWord::Bye, static_cast<uint32>(Reason)); }
	void Hang(EOS_ProductUserId From) const
	{
		const EOS_P2P_SocketId Name = Socket();
		EOS_P2P_CloseConnectionOptions How = {};
		How.ApiVersion = EOS_P2P_CLOSECONNECTION_API_LATEST;
		How.LocalUserId = Me;
		How.RemoteUserId = From;
		How.SocketId = &Name;
		EOS_P2P_CloseConnection(Line, &How);
	}
	void Take()
	{
		if (!Line || !Me || AskNote == EOS_INVALID_NOTIFICATIONID) return;
		TArray<uint8> Bytes;
		for (int32 I = 0; I < MostPackets; ++I)
		{
			Bytes.SetNumUninitialized(EOS_P2P_MAX_PACKET_SIZE);
			EOS_P2P_ReceivePacketOptions How = {};
			How.ApiVersion = EOS_P2P_RECEIVEPACKET_API_LATEST;
			How.LocalUserId = Me;
			How.MaxDataSizeBytes = EOS_P2P_MAX_PACKET_SIZE;
			How.RequestedChannel = nullptr;
			EOS_ProductUserId From = nullptr;
			EOS_P2P_SocketId Name = {};
			uint8_t Channel = 0;
			uint32_t Size = 0;
			if (EOS_P2P_ReceivePacket(Line, &How, &From, &Name, &Channel, Bytes.GetData(), &Size) != EOS_EResult::EOS_Success) return;
			// after the end of a game the box is only emptied
			if (Role == ERole::None || Size == 0 || Size > EOS_P2P_MAX_PACKET_SIZE) continue;
			Bytes.SetNum(static_cast<int32>(Size));
			One(From, Channel == SafeChannel, Bytes);
			if (Role == ERole::None) return;
		}
	}
	static uint32 NumberIn(const TArray<uint8>& B) { return B.Num() < 5 ? 0u : B[1] | (static_cast<uint32>(B[2]) << 8) | (static_cast<uint32>(B[3]) << 16) | (static_cast<uint32>(B[4]) << 24); }
	void One(EOS_ProductUserId From, bool bSafe, const TArray<uint8>& Bytes)
	{
		const int32 Place = PlaceOf(From);
		const bool bWord = bSafe && Bytes[0] >= static_cast<uint8>(EWord::Hello);
		const EWord What = bWord ? static_cast<EWord>(Bytes[0]) : EWord::Pulse;
		if (Role == ERole::Host && bWord && What == EWord::Hello)
		{
			FStranger* Who = Strangers.FindByPredicate([From](const FStranger& S) { return Same(S.User, From); });
			if (!Who) { Strangers.Add({From, Clock, -1, true, false}); Who = &Strangers.Last(); }
			Admit(*Who, NumberIn(Bytes));
			return;
		}
		if (Place == INDEX_NONE)
		{
			// a guest who was silent for too long and does not know it, or somebody on his way out
			FStranger* Who = Role == ERole::Host && !(bWord && What == EWord::Bye) ? Strangers.FindByPredicate([From](const FStranger& S) { return Same(S.User, From); }) : nullptr;
			if (Who && !Who->bAnswered) { Who->bAnswered = true; Bye(From, EBye::Unknown); }
			return;
		}
		FPeer& P = Peers[Place];
		P.Heard = Clock;
		if (bWord)
		{
			if (What == EWord::Welcome && Role == ERole::Guest && Step == EStep::Knock && NumberIn(Bytes) == Stamp)
			{
				P.Coming = FGlPieces();
				Go(EStep::Ready);
				Shown = EState::Open;
				UE_LOG(LogGlacierLine, Display, TEXT("friends: the host has let us in"));
			}
			else if (What == EWord::Bye && Role == ERole::Host) { Lose(Place, true); }
			else if (What == EWord::Bye && NumberIn(Bytes) == static_cast<uint32>(EBye::Full)) Fail(AGlGameMode::Full);
			else if (What == EWord::Bye) { if (Step == EStep::Ready) Fail(NumberIn(Bytes) == static_cast<uint32>(EBye::Unknown) ? Lost : Ended); else if (NumberIn(Bytes) == static_cast<uint32>(EBye::Ends)) Fail(Ended); }
			return;
		}
		if (Step != EStep::Ready && Role == ERole::Guest) return;       // still from our last visit
		if (!bSafe)
		{
			if (Bytes[0] == static_cast<uint8>(P.Stamp) && Bytes.Num() > 1) Events.Add({FEvent::EKind::Parcel, Place, TArray<uint8>(Bytes.GetData() + 1, Bytes.Num() - 1)});
			return;
		}
		const int32 Whole = P.Coming.Join(Bytes);
		if (Whole > 0) Events.Add({FEvent::EKind::Parcel, Place, P.Coming.Joined});
		else if (Whole < 0) { UE_LOG(LogGlacierLine, Warning, TEXT("friends: pieces that make no sense")); if (Role == ERole::Guest) Fail(Lost); else { Bye(From, EBye::Unknown); Lose(Place, false); } }
	}
	void Send(int32 To, const uint8* Bytes, int32 Size, bool bSafe)
	{
		if (To < 0 || To > MostGuests || !Peers[To].User || (Role == ERole::Guest && Step != EStep::Ready)) return;
		FPeer& P = Peers[To];
		if (bSafe) { FGlPieces::Cut(Bytes, Size, P.Going); return; }
		if (Size > MostQuick) { UE_LOG(LogGlacierLine, Error, TEXT("friends: a quick parcel with %d bytes"), Size); return; }
		uint8 Out[MostQuick + 1];
		Out[0] = static_cast<uint8>(P.Stamp);
		FMemory::Memcpy(Out + 1, Bytes, static_cast<SIZE_T>(Size));
		if (Put(P.User, Out, Size + 1, false)) P.Sent = Clock;
	}
	void Pump()
	{
		for (int32 I = 0; I <= MostGuests; ++I)
		{
			FPeer& P = Peers[I];
			if (!P.User) continue;
			int32 Out = 0;
			// what the library does not take now stays and is tried again
			while (Out < P.Going.Num() && Out < AtOnce && Put(P.User, P.Going[Out].GetData(), P.Going[Out].Num(), true)) ++Out;
			if (Out > 0) { P.Going.RemoveAt(0, Out); P.Sent = Clock; }
			if (Clock - P.Sent > PulseTime) { Word(P.User, EWord::Pulse, 0); P.Sent = Clock; }
		}
	}

	// ------------------------------------------------------------------ the end
	void Leave(const std::string& Which, bool bOwn)
	{
		if (Which.empty() || !Me) return;
		++Leaving;
		LeavingSince = Clock;
		if (bOwn)
		{
			EOS_Lobby_DestroyLobbyOptions How = {};
			How.ApiVersion = EOS_LOBBY_DESTROYLOBBY_API_LATEST;
			How.LocalUserId = Me;
			How.LobbyId = Which.c_str();
			EOS_Lobby_DestroyLobby(Lobby, &How, Note(EWhat::Left), &Answer<EOS_Lobby_DestroyLobbyCallbackInfo>);
		}
		else
		{
			EOS_Lobby_LeaveLobbyOptions How = {};
			How.ApiVersion = EOS_LOBBY_LEAVELOBBY_API_LATEST;
			How.LocalUserId = Me;
			How.LobbyId = Which.c_str();
			EOS_Lobby_LeaveLobby(Lobby, &How, Note(EWhat::Left), &Answer<EOS_Lobby_LeaveLobbyCallbackInfo>);
		}
	}
	void Close()
	{
		Next = ERole::None;
		Shown = EState::Closed;
		Sentence.Reset();
		Events.Reset();
		if (Role == ERole::None) return;
		for (FPeer& P : Peers) { if (P.User) Bye(P.User, EBye::Ends); P = FPeer(); }
		Strangers.Reset();
		LetGo();
		Leave(LobbyIn, Role == ERole::Host);
		LobbyIn.clear();
		if (AskNote != EOS_INVALID_NOTIFICATIONID) Lingers = Clock + LingerTime;
		Role = ERole::None;
		Code.Reset();
		++Visit;
		Go(EStep::Idle);
	}
	void CutLines()
	{
		Lingers = -1;
		if (AskNote == EOS_INVALID_NOTIFICATIONID) return;
		EOS_P2P_RemoveNotifyPeerConnectionRequest(Line, AskNote);
		EOS_P2P_RemoveNotifyPeerConnectionClosed(Line, CutNote);
		EOS_Lobby_RemoveNotifyLobbyMemberStatusReceived(Lobby, MemberNote);
		const EOS_P2P_SocketId Name = Socket();
		EOS_P2P_CloseConnectionsOptions How = {};
		How.ApiVersion = EOS_P2P_CLOSECONNECTIONS_API_LATEST;
		How.LocalUserId = Me;
		How.SocketId = &Name;
		EOS_P2P_CloseConnections(Line, &How);
		Take();
		AskNote = CutNote = MemberNote = EOS_INVALID_NOTIFICATIONID;
	}

	// ------------------------------------------------------------------ the notes, one after the other
	void Read(bool bEnd = false)
	{
		TArray<FNote> List;
		{ FScopeLock Hold(&Boxes().Lock); Swap(List, Notes.List); }
		for (const FNote& N : List)
		{
			const bool bGood = N.Result == EOS_EResult::EOS_Success, bNow = N.Visit == Visit && Role != ERole::None;
			if (N.What == EWhat::Left) { Leaving = FMath::Max(Leaving - 1, 0); continue; }
			// a lobby that was made or entered after we had given it up
			if (!bNow && bGood && (N.What == EWhat::LobbyMade || N.What == EWhat::WentIn) && N.Lobby != LobbyIn) { Leave(N.Lobby, N.What == EWhat::LobbyMade); continue; }
			if (bEnd) continue;
			if (N.What == EWhat::Expires) { bRefresh = true; RefreshAt = Clock; continue; }
			if (N.What == EWhat::SignedIn && Me) { if (bGood) bRefresh = false; else UE_LOG(LogGlacierLine, Warning, TEXT("friends: not signed in again, %s"), Text(N.Result)); continue; }
			if (!bNow) continue;
			switch (N.What)
			{
			case EWhat::DeviceGone:
				if (Step == EStep::Forget) MakeDevice();
				break;
			case EWhat::DeviceMade:
				if (Step != EStep::Device) break;
				if (bGood || N.Result == EOS_EResult::EOS_DuplicateNotAllowed) { Go(EStep::SignIn); AskIn(); } else Fail(N.Result);
				break;
			case EWhat::SignedIn:
				if (Step != EStep::SignIn) break;
				if (bGood && N.User) { Me = N.User; SignedIn(); }
				else if (N.Result == EOS_EResult::EOS_InvalidUser && N.Token)
				{
					Go(EStep::NewUser);
					EOS_Connect_CreateUserOptions How = {};
					How.ApiVersion = EOS_CONNECT_CREATEUSER_API_LATEST;
					How.ContinuanceToken = N.Token;
					EOS_Connect_CreateUser(Connect, &How, Note(EWhat::UserMade), &Answer<EOS_Connect_CreateUserCallbackInfo>);
				}
				else Fail(N.Result);
				break;
			case EWhat::UserMade:
				if (Step != EStep::NewUser) break;
				if (bGood && N.User) { Me = N.User; SignedIn(); } else Fail(N.Result);
				break;
			case EWhat::LobbyMade:
				if (Step != EStep::Make) break;
				if (bGood)
				{
					LobbyIn = N.Lobby.empty() ? LobbyOf(Code) : N.Lobby;
					Sentence.Reset();
					Listen();
					Go(EStep::Ready);
					Shown = EState::Open;
					UE_LOG(LogGlacierLine, Display, TEXT("friends: the valley is open for friends"));
				}
				// somebody else has this code. If friends are here it is our own old one, which the service has not forgotten yet: then it is waited for
				else if (N.Result == EOS_EResult::EOS_Lobby_LobbyAlreadyExists && AskNote == EOS_INVALID_NOTIFICATIONID && ++Tries < 6) { Code.Reset(); Make(); }
				else Fail(N.Result);
				break;
			case EWhat::Found:
				if (Step != EStep::Look) break;
				if (bGood) GoIn(); else if (N.Result == EOS_EResult::EOS_NotFound) GoInById(); else Fail(N.Result);
				break;
			case EWhat::WentIn:
				if (Step != EStep::GoIn && Step != EStep::GoInById) break;
				if (bGood) { LobbyIn = N.Lobby.empty() ? LobbyOf(Code) : N.Lobby; Knock(); }
				else if (N.Result == EOS_EResult::EOS_Lobby_TooManyPlayers) Fail(AGlGameMode::Full);
				else if (N.Result == EOS_EResult::EOS_NoConnection || N.Result == EOS_EResult::EOS_TimedOut || N.Result == EOS_EResult::EOS_AccessDenied || N.Result == EOS_EResult::EOS_MissingPermissions) Fail(N.Result);
				else if (Step == EStep::GoInById || N.Result == EOS_EResult::EOS_NotFound) { UE_LOG(LogGlacierLine, Display, TEXT("friends: %s"), Text(N.Result)); Fail(NoCode); }
				else if (!Renew()) Fail(N.Result);
				break;
			case EWhat::Member: Tell(N); break;
			case EWhat::Asks: Asked(N.User); break;
			case EWhat::Cut:
				if (Role == ERole::Guest) { Take(); if (Role == ERole::None) break; }        // his good-bye may lie before it, and says more
				if (const int32 Place = PlaceOf(N.User); Place != INDEX_NONE)
				{
					UE_LOG(LogGlacierLine, Display, TEXT("friends: a line was cut, reason %d"), N.Extra);
					if (Role == ERole::Host) Lose(Place, false); else if (Step == EStep::Ready) Fail(Lost);
				}
				if (Role == ERole::Host) Strangers.RemoveAll([&N](const FStranger& S) { return Same(S.User, N.User); });
				break;
			default: break;
			}
		}
	}
	void Tell(const FNote& N)
	{
		if (Role != ERole::Host || LobbyIn.empty() || N.Lobby != LobbyIn) return;
		const EOS_ELobbyMemberStatus What = static_cast<EOS_ELobbyMemberStatus>(N.Extra);
		if (What == EOS_ELobbyMemberStatus::EOS_LMS_CLOSED || (Same(N.User, Me) && (What == EOS_ELobbyMemberStatus::EOS_LMS_LEFT || What == EOS_ELobbyMemberStatus::EOS_LMS_DISCONNECTED || What == EOS_ELobbyMemberStatus::EOS_LMS_KICKED)))
		{
			// The service has lost the lobby, for example after a short break of the internet. Whoever is here stays, for the others it is made again with the same code
			UE_LOG(LogGlacierLine, Warning, TEXT("friends: the lobby is closed, it is made again"));
			LobbyIn.clear();
			Shown = EState::Opening;
			++Visit;
			Relisten();
			Go(EStep::Waits);
			Since = Clock - AgainTime + 2;
		}
		else if (What == EOS_ELobbyMemberStatus::EOS_LMS_LEFT || What == EOS_ELobbyMemberStatus::EOS_LMS_KICKED)
		{
			// Usually he has said good-bye himself. If he is back already this is old news, so only the patience becomes shorter
			if (const int32 Place = PlaceOf(N.User); Place != INDEX_NONE) Peers[Place].bLeft = true;
		}
	}
	/// the calls of the library carry the number of the visit: a new number, new calls. The lines stand all the while
	void Relisten()
	{
		if (AskNote == EOS_INVALID_NOTIFICATIONID) return;
		const EOS_NotificationId Ask = AskNote, End = CutNote, Who = MemberNote;
		AskNote = CutNote = MemberNote = EOS_INVALID_NOTIFICATIONID;
		Listen();
		EOS_P2P_RemoveNotifyPeerConnectionRequest(Line, Ask);
		EOS_P2P_RemoveNotifyPeerConnectionClosed(Line, End);
		EOS_Lobby_RemoveNotifyLobbyMemberStatusReceived(Lobby, Who);
	}

	// ------------------------------------------------------------------ who may come in
	void Asked(EOS_ProductUserId User)
	{
		if (Role == ERole::Guest) { if (Same(User, Peers[0].User)) Accept(User); return; }
		FStranger* Who = Strangers.FindByPredicate([User](const FStranger& S) { return Same(S.User, User); });
		if (!Who) { Strangers.AddDefaulted(); Who = &Strangers.Last(); }
		*Who = FStranger();
		Who->User = User;
		Who->Since = Clock;
	}
	void Accept(EOS_ProductUserId User) const
	{
		const EOS_P2P_SocketId Name = Socket();
		EOS_P2P_AcceptConnectionOptions How = {};
		How.ApiVersion = EOS_P2P_ACCEPTCONNECTION_API_LATEST;
		How.LocalUserId = Me;
		How.RemoteUserId = User;
		How.SocketId = &Name;
		EOS_P2P_AcceptConnection(Line, &How);
	}
	/// the book of the lobby is sometimes a little later than the first packet of the new guest, so it is looked into again and again for a while
	void Door()
	{
		for (int32 I = Strangers.Num() - 1; I >= 0; --I)
		{
			FStranger& S = Strangers[I];
			if (!S.bIn && Clock - S.Looked > .25) { S.Looked = Clock; if (IsMember(S.User)) { S.bIn = true; Accept(S.User); } }
			if (Clock - S.Since < StepTime) continue;
			if (PlaceOf(S.User) == INDEX_NONE) Hang(S.User);
			Strangers.RemoveAt(I);
		}
	}

	// ------------------------------------------------------------------ one picture
	void Tick(double Seconds)
	{
		Clock += FMath::Max(Seconds, 0.);
		Service.Tick();
		if (Lingers >= 0 || Leaving > 0)
		{
			Read();
			if (Lingers >= 0 && Clock > Lingers) CutLines();
			if (Leaving > 0 && Clock - LeavingSince > 5) Leaving = 0;
			if (Lingers < 0 && Leaving == 0 && Next != ERole::None) { const ERole What = Next; const FString With = NextCode; Begin(What, With); }
			if (Role == ERole::None) return;
		}
		Read();
		if (bRefresh && Me && Clock >= RefreshAt) { RefreshAt = Clock + StepTime; AskIn(); }
		if (Role == ERole::None) return;
		Take();
		if (Role == ERole::None) return;
		if (Role == ERole::Host) Door();
		if (Step == EStep::Waits) { if (Clock - Since > AgainTime) SignIn(); }
		else if (Step == EStep::Knock)
		{
			if (Clock - Since > StepTime) { Fail(NoAnswer); return; }
			if (Clock - Knocked > KnockTime) { Knocked = Clock; Word(Peers[0].User, EWord::Hello, Stamp); }
		}
		else if (Step != EStep::Ready && Clock - Since > StepTime) { UE_LOG(LogGlacierLine, Warning, TEXT("friends: no answer of the service")); Fail(NoService); return; }
		for (int32 I = 0; I <= MostGuests; ++I)
		{
			FPeer& P = Peers[I];
			if (!P.User || Step == EStep::Knock) continue;
			if (Clock - P.Heard <= (P.bLeft ? LeftTime : SilentTime) && P.Going.Num() <= MostWaiting) { if (P.bLeft && Clock - P.Heard < .5) P.bLeft = false; continue; }
			if (Role == ERole::Guest) { Fail(NoAnswer); return; }
			Lose(I, true);
		}
		Pump();
	}
};

FGlFriends::FGlFriends() {}
FGlFriends::~FGlFriends() {}
bool FGlFriends::IsSetUp() { return Numbers().bGood; }
void FGlFriends::Host() { if (!IsSetUp()) return; if (!In.IsValid()) In = MakeShared<FInside>(); In->Begin(FInside::ERole::Host, FString()); }
void FGlFriends::Join(const FString& Code) { if (!IsSetUp()) return; if (!In.IsValid()) In = MakeShared<FInside>(); In->Begin(FInside::ERole::Guest, ReadCode(Code)); }
void FGlFriends::Close() { if (In.IsValid()) In->Close(); }
FGlFriends::EState FGlFriends::State() const { return In.IsValid() ? In->Shown : EState::Closed; }
FString FGlFriends::Code() const { return In.IsValid() && In->Role == FInside::ERole::Host && (In->Shown == EState::Open || !In->LobbyIn.empty()) ? ShowCode(In->Code) : FString(); }
const FString& FGlFriends::Trouble() const { static const FString None; return In.IsValid() ? In->Sentence : None; }
void FGlFriends::Send(int32 To, const uint8* Bytes, int32 Size, bool bSafe) { if (In.IsValid()) In->Send(To, Bytes, Size, bSafe); }
void FGlFriends::Tick(double Seconds)
{
	if (!In.IsValid()) return;
	In->Tick(Seconds);
	// told at the very end: whoever hears it may close or begin something new
	TArray<FInside::FEvent> Told;
	Swap(Told, In->Events);
	const uint32 Visit = In->Visit;
	for (const FInside::FEvent& E : Told)
	{
		if (E.Kind == FInside::FEvent::EKind::Came) { if (Came) Came(E.Who); }
		else if (E.Kind == FInside::FEvent::EKind::Gone) { if (Gone) Gone(E.Who); }
		else if (Arrived) Arrived(E.Who, E.Bytes);
		if (In->Visit != Visit) return;
	}
}

#else

// not built in: the menu asks IsSetUp() and shows the old way
struct FGlFriends::FInside {};
FGlFriends::FGlFriends() {}
FGlFriends::~FGlFriends() {}
bool FGlFriends::IsSetUp() { return false; }
void FGlFriends::Host() {}
void FGlFriends::Join(const FString&) {}
void FGlFriends::Close() {}
FGlFriends::EState FGlFriends::State() const { return EState::Closed; }
FString FGlFriends::Code() const { return FString(); }
const FString& FGlFriends::Trouble() const { static const FString None(TEXT("Playing with a code is not set up in this game.")); return None; }
void FGlFriends::Send(int32, const uint8*, int32, bool) {}
void FGlFriends::Tick(double) {}

#endif
