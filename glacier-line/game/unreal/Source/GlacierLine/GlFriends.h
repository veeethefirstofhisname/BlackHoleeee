// Playing together over the internet with a short code: one computer opens a game and gets a code, the others type it. This class only carries bytes between numbers of guests, it knows nothing of the game (DESIGN.md, section 8, "Friends with a code").
// The service behind it is Epic Online Services. Whether it is built in decides GlacierLine.Build.cs; without it everything here is still there and answers "not set up".
#pragma once

#include "CoreMinimal.h"
#include "Templates/Function.h"
#include "Templates/SharedPointer.h"

/// Game thread only. Ask Tick() once per picture as long as it lives, also while nothing is open
class GLACIERLINE_API FGlFriends
{
public:
	/// Opening: the code is being made, or the host is being looked for; Failed: Trouble() says why, for a guest this is the end
	enum class EState : uint8 { Closed, Opening, Open, Failed };
	static constexpr int32 MostGuests = 7, MostQuick = 900;

	FGlFriends();
	~FGlFriends();
	FGlFriends(const FGlFriends&) = delete;
	FGlFriends& operator=(const FGlFriends&) = delete;

	/// the service is built in, and the five numbers of the owner stand in Content/Data/friends.json. The file is read once per program
	static bool IsSetUp();
	/// what a player has written as a code: capital letters without the line, "K7QF2MXA". Empty: this is no code
	static FString ReadCode(const FString& Written);
	/// "K7QF-2MXA"
	static FString ShowCode(const FString& Code);

	/// Host: others may come. When the service cannot be reached the game goes on without them, and it is tried again
	void Host();
	/// guest: looks for the host with this code
	void Join(const FString& Code);
	/// says good-bye and leaves. Always possible
	void Close();

	EState State() const;
	/// host: what the friends have to type, as it is shown. Empty as long as there is none
	FString Code() const;
	/// one sentence for the player, or empty
	const FString& Trouble() const;

	/// To: number of the guest, 0 = the host. Safe parcels may have up to 256 KB and arrive in order, the others at most MostQuick bytes and may be lost
	void Send(int32 To, const uint8* Bytes, int32 Size, bool bSafe);
	/// takes what has come, sends what waits, looks at the clock. Everything below is called from inside
	void Tick(double Seconds);

	/// host: guest 1 to 7 is there, is gone
	TFunction<void(int32)> Came, Gone;
	/// From: number of the guest, 0 = the host
	TFunction<void(int32, const TArray<uint8>&)> Arrived;

private:
	struct FInside;
	TSharedPtr<FInside> In;
};
