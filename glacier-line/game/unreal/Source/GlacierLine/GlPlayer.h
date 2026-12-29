// The player at the computer: keys, mouse and gamepad become gl::Hands; the eye of the rules becomes the camera; bytes travel between the computers. Nobody walks or drives here, the rules do that.
#pragma once

#include "CoreMinimal.h"
#include "GameFramework/GameModeBase.h"
#include "GameFramework/Pawn.h"
#include "GameFramework/PlayerController.h"
#include "GlPlayer.generated.h"

class UGlPlay;
struct FMinimalViewInfo;

/// Parcels of any size as pieces that fit into one call between the computers, and back. A piece: one byte (1 = the last one of its parcel), then at most MostPiece bytes
struct FGlPieces
{
	static constexpr int32 MostPiece = 900, MostParcel = 256 * 1024;
	/// an empty parcel is one piece without content
	static void Cut(const uint8* Bytes, int32 Size, TArray<TArray<uint8>>& Out);
	/// 1: a whole parcel stands in Joined; 0: more has to come; -1: this makes no sense, whoever sent it is not our game
	int32 Join(const TArray<uint8>& Piece);
	/// take it before the next Join
	TArray<uint8> Joined;

private:
	bool bWhole = false;                              // Joined has been given out, the next piece begins a new parcel
};

UCLASS(NotBlueprintable)
class GLACIERLINE_API AGlPlayerController : public APlayerController
{
	GENERATED_BODY()

public:
	/// the host's number for this player: 1 to 7, 0 = the host himself
	int32 Number = 0;

	/// To the other computer of this connection: from the host to this guest, from a guest to the host. Safe parcels may have any size up to 256 KB and arrive in order; the others have at most 900 bytes and may be lost
	void Send(const uint8* Bytes, int32 Size, bool bSafe);
	/// once per picture: the next pieces of long parcels, a few at a time, so that the buffer of the engine never overflows
	void Pump();
	/// ends the connection. A guest goes back to his menu
	void Drop();

	virtual void PlayerTick(float DeltaTime) override;
	/// The eye of the rules. The engine asks the pawn, which passes it on; as long as there is no pawn it asks here
	virtual void CalcCamera(float DeltaTime, FMinimalViewInfo& OutResult) override;

private:
	UFUNCTION(Server, Reliable)
	void ServerSafe(const TArray<uint8>& Piece);
	UFUNCTION(Server, Unreliable)
	void ServerQuick(const TArray<uint8>& Piece);
	UFUNCTION(Client, Reliable)
	void ClientSafe(const TArray<uint8>& Piece);
	UFUNCTION(Client, Unreliable)
	void ClientQuick(const TArray<uint8>& Piece);

	void Take(const TArray<uint8>& Piece, bool bSafe);
	void ReadHands(UGlPlay& Play, float DeltaTime);
	void FollowMouse(bool bWants);
	/// the two motors of the gamepad, 0 to 1. The only place that knows how the engine wants it
	void Rumble(double Low, double High);

	FGlPieces Coming;
	TArray<TArray<uint8>> Going;                      // pieces of safe parcels that wait for their turn
	double Yaw = 0, Pitch = 0;                        // where the player looks, added up from mouse and stick, radians
	bool bRuns = false;                               // the left stick was pressed: runs until it is let go
	uint64 Heavy = 0, Light = 0;                      // the motors that run now, as the engine calls them
	int32 Round = -1;                                 // the game that these belong to
	int32 Mouse = -1;                                 // what the cursor does now: 1 free, 0 caught, -1 not set yet
	FVector Eye = FVector::ZeroVector;                // where the camera was in the last picture
};

/// No body and no movement: only the place where the engine asks for the camera
UCLASS(NotBlueprintable)
class GLACIERLINE_API AGlPawn : public APawn
{
	GENERATED_BODY()

public:
	AGlPawn();
	virtual void CalcCamera(float DeltaTime, FMinimalViewInfo& OutResult) override;
};

/// Lets up to seven guests in and gives each one the lowest free number
UCLASS(NotBlueprintable)
class GLACIERLINE_API AGlGameMode : public AGameModeBase
{
	GENERATED_BODY()

public:
	AGlGameMode();
	virtual void PreLogin(const FString& Options, const FString& Address, const FUniqueNetIdRepl& UniqueId, FString& ErrorMessage) override;
	virtual void PostLogin(APlayerController* NewPlayer) override;
	virtual void Logout(AController* Exiting) override;

	static constexpr int32 MostGuests = 7;
	/// what a guest reads who came too late
	static constexpr const TCHAR* Full = TEXT("The valley is full, eight players are already there.");
	/// the lowest number from 1 to 7 that is not in Used, 0 if there is none
	static int32 FreeNumber(const TArray<int32>& Used);

private:
	/// the same for those who are here now
	int32 FreeNumber() const;
};
