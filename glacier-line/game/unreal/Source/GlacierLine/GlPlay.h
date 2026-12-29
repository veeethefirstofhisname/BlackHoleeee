// The heart of the game in Unreal. Reads the valley, holds the session of the rules, asks it once in every picture what is to be seen, heard and written, and leads the actors that show it (DESIGN.md, "The order inside one picture").
// Also here: what the menu asks for (begin, join, leave, pause), saved games, bytes from and to the other players, and what the player has chosen in the settings.
#pragma once

#include <memory>

#include "CoreMinimal.h"
#include "Misc/DateTime.h"
#include "Subsystems/GameInstanceSubsystem.h"
#include "Tickable.h"
#include "GlPlay.generated.h"

namespace gl { struct Hands; struct Show; struct Valley; }

/// Reading: the valley is being read and built (also after every change of the map); Menu: the valley lives behind the menu; Joining: waiting for the host; Playing
enum class EGlState : uint8 { Reading, Menu, Joining, Playing };

/// How to begin. Chapter: "" the open valley, "c1" to "c7". Slot: a saved game (then Chapter does not matter). bFriends: others may join. Address: join somebody there, by a code ("K7QF-2MXA") or an address ("192.168.178.20"), "" = play here
struct FGlStart { FString Chapter; FString Slot; bool bFriends = false; FString Address; };

/// a saved game. Title: "The village", or "The lake road, with Jonas" for the copy of a friend's game; Facts: "3 of 7 paper bands, 11:20"; When: when it was written, local time; Chapter: 1 to 7, 0 = the open valley; With: the friend who led it
struct FGlSaved { FString Slot, Title, Facts, With; FDateTime When; int32 Chapter = 0; };

/// the game of a host who has gone: his name, our copy of his game (empty: none has come yet), and what brought us to him
struct FGlLost { FString Host, Slot, Address; };

/// What the player has chosen in the settings, kept in choices.txt (GlSaves.h). Game thread only.
/// Mouse: 1 = as usual; Volume, Music: 0 to 1; Fov: the usual angle across, degrees (the rules make it wider and narrower in vehicles); Shake: 0 to 1; Quality: 0 low to 3 very high
struct FGlChoices
{
	FString Name;
	double Mouse = 1, Volume = 1, Music = .7, Fov = 78, Shake = 1;
	bool bInvert = false, bSubtitles = true, bInstruments = true;
	int32 Quality = 3;
	double Vibration = 1;                              // of the gamepad
	bool bStop = true;                                 // a lone player's world stops while he looks at another window
	bool bFollow = true;                               // the view of a driver turns back to the road
	FString Learned;                                   // which keys the player knows (gl::Teach::text). Written while he plays

	/// the one and only, read from the file at the first call
	static FGlChoices& Get();
	/// writes everything to the file
	void Save();
	/// makes the engine follow them: how fine the picture is. Everything else is read by those who need it, in every picture
	void Apply();
};

UCLASS(NotBlueprintable)
class GLACIERLINE_API UGlPlay : public UGameInstanceSubsystem, public FTickableGameObject
{
	GENERATED_BODY()

public:
	/// null in the editor when no game runs
	static UGlPlay* Get(const UObject* Near);

	EGlState State() const;
	/// 0 to 1, reading and building together
	double Progress() const;
	/// a sentence for the player when something went wrong, otherwise empty. The next Begin() clears it
	const FString& Trouble() const;
	/// what is to be seen, heard and written now. Always valid (empty before the valley has been read), and it stays as it is until the next tick
	const gl::Show& Now() const;
	/// null until the valley has been read
	std::shared_ptr<const gl::Valley> Valley() const;

	// ------------------------------------------------------------------ the menu
	void Begin(const FGlStart& How);
	/// leaves everything; the host saves before
	void ToMenu();
	/// closes the pause
	void Continue();
	/// the pause menu is open
	bool IsPaused() const;
	/// a lone player stops the world, with friends it goes on
	void Pause(bool bOn);
	/// newest first
	TArray<FGlSaved> Saves() const;
	void SaveNow();
	/// deletes a saved game and its older files
	void Erase(const FString& Slot);
	/// seconds since this game was written to the disk, -1: not yet
	double SavedAgo() const;
	/// not empty after the host of a game has gone, until something else begins
	const FGlLost& Lost() const;
	/// why the game has stopped by itself, one sentence. Empty: the player has opened the pause
	FString StoppedBecause() const;
	/// "28 December 2026, 3f9a1c07": the day and the sign of this game. Friends need the same
	FString Edition() const;
	/// names of the others in the game
	TArray<FString> Friends() const;
	/// this computer decides: only here games are saved
	bool IsHost() const;
	/// Friends meet with a short code over the internet (GlFriends.h). false: with addresses, as long as the owner has not set it up
	static bool HasCodes();
	/// what the friends of this host have to type, "K7QF-2MXA". Empty when no game with friends runs here, or when there is no code (yet): then CodeNews() says why in one sentence
	FString Code() const;
	FString CodeNews() const;

	// ------------------------------------------------------------------ the player controllers and the game mode (GlPlayer.cpp)
	void Hands(const gl::Hands& H);
	/// host: guest 1 to 7 is connected, has left
	void Came(int32 Guest);
	void Gone(int32 Guest);
	/// a whole parcel of another computer. From: number of the guest, 0 = the host
	void Arrived(int32 From, const TArray<uint8>& Bytes);
	/// grows with every new game: then the player looks straight ahead again
	int32 Round() const;
	/// this game cannot go on: back to the menu, which shows the sentence. May be called at any moment, it happens in the next step
	void GiveUp(const FString& Why);

	// ------------------------------------------------------------------ the engine
	virtual bool ShouldCreateSubsystem(UObject* Outer) const override;
	virtual void Initialize(FSubsystemCollectionBase& Collection) override;
	virtual void Deinitialize() override;
	virtual void Tick(float DeltaTime) override;
	virtual ETickableTickType GetTickableTickType() const override;
	virtual bool IsTickable() const override;
	virtual bool IsTickableWhenPaused() const override { return true; }
	virtual UWorld* GetTickableGameObjectWorld() const override;
	virtual TStatId GetStatId() const override;

private:
	/// everything that needs the types of the rules (GlPlay.cpp)
	struct FInside;
	TSharedPtr<FInside> In;
};
