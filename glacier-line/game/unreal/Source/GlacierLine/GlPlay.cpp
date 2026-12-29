// Everything happens in FInside, UGlPlay only passes the calls on.
//
//   a new map     Enter()     forgets what belonged to the last one; Furnish() finds world and sky in it and makes theatre and meadow
//   a new game    Decide()    which one belongs to this map: the menu, a game of our own, or the game of a host. As soon as the valley has been read
//   a picture     Tick()      hands, step, letters to the others, the list of what is to be seen, the actors
//   the curtain   Close()     black in front of the picture whenever the eye jumps, until the grass around the new place has grown
#include "GlPlay.h"

#include <algorithm>
#include <atomic>

#include "Async/Async.h"
#include "Components/AudioComponent.h"
#include "CoreGlobals.h"
#include "Engine/Engine.h"
#include "Engine/GameInstance.h"
#include "Engine/GameViewportClient.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "Framework/Application/SlateApplication.h"
#include "GameFramework/WorldSettings.h"
#include "HAL/FileManager.h"
#include "HAL/PlatformApplicationMisc.h"
#include "HAL/PlatformTime.h"
#include "Kismet/GameplayStatics.h"
#include "Misc/ConfigCacheIni.h"
#include "Misc/CoreMisc.h"
#include "Misc/FileHelper.h"
#include "Misc/PackageName.h"
#include "Misc/Paths.h"
#include "Scalability.h"
#include "Sound/SoundWave.h"
#include "Stats/Stats.h"
#include "Widgets/SWidget.h"

#include "GlacierLine.h"
#include "GlFriends.h"
#include "GlHud.h"
#include "GlMeadow.h"
#include "GlPlayer.h"
#include "GlSaves.h"
#include "GlSky.h"
#include "GlTheatre.h"
#include "GlWorld.h"
#include "GlCore.h"

namespace
{
	const TCHAR* const TheMap = TEXT("/Game/Maps/Valley");
	constexpr double LongestStep = .25;                         // seconds. When the computer was busy with something else the world is late afterwards, but nothing jumps
	constexpr double FirstGrowth = 15, LaterGrowth = 4;         // so long the curtain waits for the grass: on a new map, after a jump
	constexpr double Leap = 40;                                 // metres between two pictures: that was no way, the eye is somewhere else now
	// Seconds that somebody who joins waits for an answer at all; for being let in by a host who may still be building his valley; for another map
	constexpr double CallTime = 40, WelcomeTime = 90, OpenTime = 10;

	// ------------------------------------------------------------------ the valley
	/// Filled by the thread that reads. The game looks into it when the thread has ended, before that only at Done
	struct FGlReading
	{
		std::atomic<double> Done{0};
		std::atomic<bool> bStop{false};
		std::shared_ptr<const gl::Valley> Valley;
		gl::Cover Cover;
		gl::Masks Masks;
		bool bPlants = false;
		std::vector<std::string> Errors;
		double Seconds = 0;

		void Read()
		{
			const double Start = FPlatformTime::Seconds();
			// when the program ends meanwhile there are no files any more, so the rules give up by themselves
			const gl::Files Files = [this, All = GlCore::Files()](const std::string& Name, std::vector<std::uint8_t>& Out) { return !bStop && All(Name, Out); };
			Valley = gl::read_valley(Files, Errors, [this](double Part) { Done = .85 * Part; });      // also makes the trees of the solid world, which the meadow needs
			if (!Valley || bStop) return;
			std::vector<std::uint8_t> Bytes;
			const bool bCover = Files("cover.txt", Bytes) && Cover.read(std::string(Bytes.begin(), Bytes.end()));
			Bytes.clear();
			bPlants = Files("masks.bin", Bytes) && Masks.read(Bytes) && bCover;
			if (!bPlants) Errors.push_back("cover.txt or masks.bin cannot be read, so nothing grows");
			Seconds = FPlatformTime::Seconds() - Start;
			Done = 1;
		}
	};

	// ------------------------------------------------------------------ the camera behind the menu
	/// Metres and degrees. Goes, Turns: the way during the whole shot; Train: metre of the railway where the engine is at the beginning, 0 = the train is not in the picture
	struct FGlShot { gl::V3 At; double Yaw, Pitch; gl::V3 Goes; double Turns, Lasts, Hour; const char* Mood; double Train; bool bUphill; };
	const FGlShot Shots[] = {
		{{-121, 2599, 30}, -14.5, -5, {-9, 5, 2.5}, 3, 28, 9.3, "fair", 0, false},                  // village and lake, as on a postcard
		{{60, 40, 300}, -40, -6, {-12, 10, -3}, -5, 30, 10.4, "fair", -260, false},                // the great bridge from the side, the train rolls down over it
		{{-1021, 3006, 12.5}, 105, -5, {9, -2.4, 1.5}, -3, 26, 18.8, "evening", 0, false},           // the lake road in the evening, the village far away at its end
		{{20, 260, 330}, 190, -14, {-8, -26, 1}, 4, 30, 7.7, "morning", 60, true},                 // the bridge from above, the train comes out of the tunnel
	};
	constexpr int32 ShotCount = static_cast<int32>(sizeof(Shots) / sizeof(Shots[0]));
	constexpr double ShotFade = .8, CurtainFade = 1.2;

	void Aim(const FGlShot& S, double Time, gl::View& Eye)
	{
		const double Part = Time / S.Lasts;
		Eye = gl::View();
		Eye.at = S.At + S.Goes * Part;
		Eye.yaw = FMath::DegreesToRadians(S.Yaw + S.Turns * Part);
		Eye.pitch = FMath::DegreesToRadians(S.Pitch);
	}

	// ------------------------------------------------------------------ saved games
	constexpr int32 OlderGames = 3;
	/// where a game is looked for: the newest file, the one that was being moved when the computer went out, the older ones
	const TCHAR* const GameEnds[] = {TEXT(".txt"), TEXT(".new"), TEXT(".1.txt"), TEXT(".2.txt"), TEXT(".3.txt")};

	FString GamesFolder() { return GlSaves::Folder(); }

	std::string ReadGame(const FString& Slot, FDateTime* When = nullptr)
	{
		IFileManager& Disk = IFileManager::Get();
		for (const TCHAR* End : GameEnds)
		{
			const FString File = GamesFolder() / Slot + End;
			TArray<uint8> Bytes;
			if (!Disk.FileExists(*File) || Disk.FileSize(*File) > 4000000 || !FFileHelper::LoadFileToArray(Bytes, *File, FILEREAD_Silent) || Bytes.Num() == 0) continue;
			std::string Text(reinterpret_cast<const char*>(Bytes.GetData()), static_cast<std::size_t>(Bytes.Num()));
			if (!gl::read_saved(Text).ok) { UE_LOG(LogGlacierLine, Warning, TEXT("saved games: %s is broken, an older one is taken"), *File); continue; }
			if (When) *When = Disk.GetTimeStamp(*File) + (FDateTime::Now() - FDateTime::UtcNow());
			return Text;
		}
		return std::string();
	}

	/// Any thread. The new file is complete before it takes the place of the old one, and the older ones stay: whatever happens meanwhile, a game is never lost
	bool WriteGame(const FString& File, const TArray<uint8>& Bytes)
	{
		IFileManager& Disk = IFileManager::Get();
		const FString Fresh = File + TEXT(".new"), Newest = File + TEXT(".txt");
		Disk.MakeDirectory(*FPaths::GetPath(File), true);
		if (!FFileHelper::SaveArrayToFile(Bytes, *Fresh)) { UE_LOG(LogGlacierLine, Error, TEXT("saved games: cannot write %s"), *Fresh); return false; }
		for (int32 I = OlderGames; I > 0; --I)
		{
			const FString From = I > 1 ? FString::Printf(TEXT("%s.%d.txt"), *File, I - 1) : Newest;
			if (Disk.FileExists(*From)) Disk.Move(*FString::Printf(TEXT("%s.%d.txt"), *File, I), *From);
		}
		const bool bDone = Disk.Move(*Newest, *Fresh);
		if (!bDone) UE_LOG(LogGlacierLine, Error, TEXT("saved games: cannot move %s"), *Fresh);
		return bDone;
	}

	// ------------------------------------------------------------------ other computers
	/// What a player has written, as the engine understands it: numbers or a name with dots, perhaps a port. Empty: this is no address
	FString TidyAddress(const FString& Written)
	{
		FString Address = Written.TrimStartAndEnd();
		if (Address.Equals(TEXT("localhost"), ESearchCase::IgnoreCase)) Address = TEXT("127.0.0.1");
		for (const TCHAR C : Address) if (!((C >= 'a' && C <= 'z') || (C >= 'A' && C <= 'Z') || (C >= '0' && C <= '9') || C == '.' || C == ':' || C == '-')) return FString();
		int32 Dot = INDEX_NONE;
		return Address.FindChar(TEXT('.'), Dot) && Dot > 0 && Address.Len() < 100 ? Address : FString();
	}

	const TCHAR* const NoHost = TEXT("The host could not be reached. Is the address right, and is the valley open for friends there?");
	const TCHAR* const NoFriend = TEXT("The computer of your friend does not answer.");
}

// ================================================================== the inside
struct UGlPlay::FInside
{
	enum class EKind : uint8 { None, Menu, Host, Guest };

	UGlPlay& Play;
	EGlState State = EGlState::Reading;
	FString Trouble, Failure;                         // Failure: has just happened, the next step goes back to the menu
	gl::Show Now;
	bool bPaused = false;

	// the valley
	TSharedPtr<FGlReading, ESPMode::ThreadSafe> Files = MakeShared<FGlReading, ESPMode::ThreadSafe>();
	TFuture<void> Thread;
	std::shared_ptr<const gl::Valley> Valley;

	// the map
	TWeakObjectPtr<UWorld> Map;
	TWeakObjectPtr<AGlWorld> World;
	TWeakObjectPtr<AGlSky> Sky;
	TWeakObjectPtr<AGlTheatre> Theatre;
	TWeakObjectPtr<AGlMeadow> Meadow;
	ENetMode Net = NM_Standalone;                     // asked once when the map is new: while a connection is being made, the engine already calls the old map a client
	bool bKnown = false, bFurnished = false, bGrows = false, bScreen = false;
	bool bStands = false, bOnce = false;              // everything on this map has been built; that has happened at least once
	bool bLeaves = false;                             // another map has been ordered, this one only waits for its end
	double Waited = 0;                                // seconds, for the host or for the other map

	// the game
	EKind Kind = EKind::None;
	std::unique_ptr<gl::Session> Session;
	FString LearnedWas;                               // what the rules know about the keys that the player knows
	uint32 LessonsSeen = 0;
	/// what the player has chosen goes into the rules, what he has learned about the keys comes out and into the settings file
	void Teach()
	{
		FGlChoices& C = FGlChoices::Get();
		gl::Likes Likes;
		Likes.follow = C.bFollow;
		Likes.shaking = FMath::Clamp(C.Shake, 0., 1.);
		Session->likes(Likes);
		if (Kind == EKind::Menu) return;
		if (C.Learned != LearnedWas) { LearnedWas = C.Learned; Session->learned(TCHAR_TO_UTF8(*C.Learned)); LessonsSeen = Session->stage.teach.news; }
		else if (Session->stage.teach.news != LessonsSeen) { LessonsSeen = Session->stage.teach.news; C.Learned = LearnedWas = GlCore::Text(Session->learned()); C.Save(); }
	}
	FGlStart Plan;                                    // what the player has chosen in the menu
	bool bPlan = false, bAsked = false;               // it has not begun yet; the map that it needs has been ordered
	TSet<int32> Guests;
	FGlFriends Friends;                               // the way with a code. Closed as long as the old one is used, with an address and the player controllers of the engine
	bool bByCode = false;                             // it carries the bytes of this game
	gl::Hands Hands;
	int32 Games = 0;
	int32 Shot = 0;
	double ShotTime = 0;
	TWeakObjectPtr<UAudioComponent> Theme;            // the music of the title, while it is heard
	double ThemeLevel = 0;
	bool bNoTheme = false;                            // the sound is missing

	// the curtain
	bool bClosed = true;
	double Curtain = 1, Shut = 0, Growth = FirstGrowth;       // 1 = black; how long it has been shut since everything else is there; the longest time
	gl::V3 Eye;                                       // of the last picture

	// saving
	FString Slot;
	unsigned SavesSeen = 0;
	bool bSaved = false;
	double SavedReal = -1;                            // the same moment on the clock of the computer; -1 = no file yet
	FGlLost Lost;                                     // a host who has gone
	FString Joined;                                   // the code or the address that brought us into this game
	gl::Away Leave;                                   // is the player at his keys?
	gl::Away::Why Stopped = gl::Away::Why::None;      // why the pause has come by itself
	double Played = 0, SavedAt = 0;                   // seconds of this game; moment of the last file on the clock of the rules
	TFuture<bool> Writing;

	TSharedPtr<SWidget> Screen;
	FDelegateHandle NetHandle, TravelHandle;

	explicit FInside(UGlPlay& Of) : Play(Of)
	{
		Aim(Shots[0], 0, Now.view);
		Now.words.black = 1;
		Friends.Came = [this](int32 Guest) { Play.Came(Guest); };
		Friends.Gone = [this](int32 Guest) { Play.Gone(Guest); };
		Friends.Arrived = [this](int32 From, const TArray<uint8>& Bytes) { Play.Arrived(From, Bytes); };
		Thread = AsyncThread([Reading = Files] { Reading->Read(); }, 8 * 1024 * 1024);
		if (GEngine)
		{
			NetHandle = GEngine->OnNetworkFailure().AddRaw(this, &FInside::NetFailed);
			TravelHandle = GEngine->OnTravelFailure().AddRaw(this, &FInside::TravelFailed);
		}
	}

	~FInside()
	{
		Save(false, true);
		Written();
		if (GEngine) { GEngine->OnNetworkFailure().Remove(NetHandle); GEngine->OnTravelFailure().Remove(TravelHandle); }
		Files->bStop = true;
		if (Thread.IsValid()) Thread.Wait();
		if (Meadow.IsValid()) Meadow->Stop();             // its threads read the plants and the solid world, which go now
		if (Screen.IsValid()) if (UGameViewportClient* View = Play.GetGameInstance()->GetGameViewportClient()) View->RemoveViewportWidgetContent(Screen.ToSharedRef());
	}

	// ------------------------------------------------------------------ the map
	void Enter(UWorld& W)
	{
		HangUp();
		Drop();
		Map = &W;
		World = nullptr;
		Sky = nullptr;
		Theatre = nullptr;
		Meadow = nullptr;
		Guests.Reset();
		bKnown = bFurnished = bGrows = bScreen = bStands = bLeaves = false;
		Waited = 0;
		State = bPlan && !Plan.Address.IsEmpty() ? EGlState::Joining : EGlState::Reading;
	}

	/// guests can arrive before the first step on a new map
	void LookAtMap() { UWorld* W = Play.GetGameInstance()->GetWorld(); if (W && Map.Get() != W) Enter(*W); }

	template <class T> static T* Find(UWorld& W) { const TActorIterator<T> It(&W); return It ? *It : nullptr; }
	template <class T> static T* Make(UWorld& W)
	{
		FActorSpawnParameters How;
		How.ObjectFlags = RF_Transient;
		How.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
		T* Made = W.SpawnActor<T>(T::StaticClass(), FTransform::Identity, How);
		if (!Made) UE_LOG(LogGlacierLine, Error, TEXT("play: cannot make %s"), *T::StaticClass()->GetName());
		return Made;
	}
	void Furnish(UWorld& W)
	{
		bFurnished = true;
		World = Find<AGlWorld>(W);
		if (!World.IsValid()) { UE_LOG(LogGlacierLine, Warning, TEXT("play: no AGlWorld in the map, one is made")); World = Make<AGlWorld>(W); }
		Sky = Find<AGlSky>(W);
		if (!Sky.IsValid()) { UE_LOG(LogGlacierLine, Warning, TEXT("play: no AGlSky in the map, one is made")); Sky = Make<AGlSky>(W); }
		Theatre = Make<AGlTheatre>(W);
		Meadow = Make<AGlMeadow>(W);
	}

	/// The screen lies in the window as long as the program runs, not only as long as there is a player: a guest has none for a moment after the map of the host has been loaded
	void ShowScreen()
	{
		if (bScreen) return;
		UGameViewportClient* View = Play.GetGameInstance()->GetGameViewportClient();
		if (!View) return;
		bScreen = true;
		if (Screen.IsValid() && Screen->GetParentWidget().IsValid()) return;
		if (!Screen.IsValid()) Screen = GlHud::Make(&Play);
		View->AddViewportWidgetContent(Screen.ToSharedRef(), 10);
	}

	void Go(UWorld& W, const TCHAR* Options)
	{
		HangUp();
		Drop();
		bLeaves = true;
		Waited = 0;
		State = EGlState::Reading;
		UGameplayStatics::OpenLevel(&W, FName(TheMap), true, Options);
	}

	/// From wherever we are. The menu itself is made in the next step, or on the next map
	void Back(UWorld& W)
	{
		if (bLeaves && State == EGlState::Joining && GEngine) GEngine->CancelPending(&W);
		Plan = FGlStart();
		bPlan = bAsked = bPaused = bLeaves = false;
		HangUp();
		Drop();
		if (Net != NM_Standalone) Go(W, TEXT("")); else State = bStands ? EGlState::Menu : EGlState::Reading;
	}

	// ------------------------------------------------------------------ the valley
	bool Fetch()
	{
		if (!Thread.IsValid() || !Thread.IsReady()) return false;
		Thread.Reset();
		Valley = Files->Valley;
		for (const std::string& What : Files->Errors) if (Valley) { UE_LOG(LogGlacierLine, Warning, TEXT("valley: %s"), *GlCore::Text(What)); } else { UE_LOG(LogGlacierLine, Error, TEXT("valley: %s"), *GlCore::Text(What)); }
		if (Valley) { UE_LOG(LogGlacierLine, Display, TEXT("valley: read in %.1f s"), Files->Seconds); return true; }
		Trouble = TEXT("The valley cannot be read. Files of the game are missing or broken. Please unpack the game again.");
		return false;
	}

	double Progress() const
	{
		if (bStands) return 1;
		const double Built = World.IsValid() ? World->Progress() : 0;
		return bOnce ? Built : .4 * (Valley ? 1 : Files->Done.load()) + .6 * Built;
	}

	// ------------------------------------------------------------------ which game
	AGlPlayerController* OwnPlayer(const UWorld& W) const { return Cast<AGlPlayerController>(Play.GetGameInstance()->GetFirstLocalPlayerController(&W)); }

	void Decide(UWorld& W, double Seconds)
	{
		const FString& Name = FGlChoices::Get().Name;
		gl::Settings How;
		How.name = Name.IsEmpty() ? std::string("Player") : GlCore::Text(Name);
		if (bByCode && bAsked)
		{
			// our own valley stays where it is: the game of the friend is shown in it as soon as his computer has let us in
			State = EGlState::Joining;
			if (Friends.State() != FGlFriends::EState::Open) return;
			Plan = FGlStart();
			bPlan = bAsked = false;
			How.host = false;
			Start(EKind::Guest, How);
			return;
		}
		if (Net == NM_Client && (bAsked || !bPlan))
		{
			// before the real one the engine puts a plain controller here, so the class tells when the line to the host stands
			State = EGlState::Joining;
			if (!OwnPlayer(W)) { if ((Waited += Seconds) > WelcomeTime) Failure = NoHost; return; }
			How.host = false;
			Start(EKind::Guest, How);
			return;
		}
		if (bPlan && !bAsked)
		{
			if (!Plan.Address.IsEmpty()) { Call(W); return; }
			// guests of the last game do not know the new one: they have to come in again
			const bool bListen = Plan.bFriends && !FGlFriends::IsSetUp();
			if (Net != (bListen ? NM_ListenServer : NM_Standalone) || Guests.Num() > 0) { bAsked = true; Go(W, bListen ? TEXT("listen") : TEXT("")); return; }
		}
		if (bPlan || Net == NM_ListenServer)              // without a plan: the program was started as a host, by the command line or in the editor
		{
			const FGlStart Wish = MoveTemp(Plan);
			Plan = FGlStart();
			bPlan = bAsked = false;
			if (!Wish.Address.IsEmpty()) Say(NoHost);         // another map came instead of the one of the host
			else
			{
				FDateTime FileTime = FDateTime::Now();
				if (!Wish.Slot.IsEmpty()) How.saved = ReadGame(Wish.Slot, &FileTime);
				if (Wish.Slot.IsEmpty() || !How.saved.empty())
				{
					const bool bCode = Wish.bFriends && Net == NM_Standalone && FGlFriends::IsSetUp();
					if (Wish.bFriends && Net != NM_ListenServer && !bCode) Say(TEXT("Friends cannot join this time: the connection for them could not be opened."));
					How.chapter = GlCore::Text(Wish.Chapter);
					How.friends = bCode || Net == NM_ListenServer;               // then they meet in the train first (core/gl_cast.h)
					// the copy of a friend's game stays as it is: from here on it is another game
					const bool bSame = !Wish.Slot.IsEmpty() && !Wish.Slot.StartsWith(TEXT("friend_"));
					Slot = bSame ? Wish.Slot : FDateTime::Now().ToString(TEXT("%Y-%m-%d_%H-%M-%S"));
					Start(EKind::Host, How);
					bSaved = bSame;
					if (!Wish.Slot.IsEmpty() && !Session->loaded) { bSaved = false; Slot += TEXT("_new"); Failure = TEXT("This saved game cannot be read any more."); }      // back to the menu, and the file stays as it is
					SavedAt = Session->play.clock;
					if (bSaved) SavedReal = FPlatformTime::Seconds() - FMath::Max(0., (FDateTime::Now() - FileTime).GetTotalSeconds());      // the pause page says how old the file is
					if (bCode) { bByCode = true; Friends.Host(); }
					return;
				}
				Say(TEXT("This saved game cannot be read any more."));
				if (Net != NM_Standalone) { Go(W, TEXT("")); return; }
			}
		}
		Start(EKind::Menu, How);
		Place(0);
	}

	void Start(EKind What, const gl::Settings& How)
	{
		Drop();
		Kind = What;
		++Games;
		Hands = gl::Hands();                              // the player looks straight ahead again, Round() tells it to the controller
		bPaused = false;
		Played = Waited = 0;
		Session = std::make_unique<gl::Session>(Valley, How);
		LearnedWas = TEXT("?");
		if (Kind == EKind::Host) for (const int32 Guest : Guests) Session->came(Guest);
		Session->show(Now);
		Now.words.black = 1;
		SavesSeen = Now.saves;
		bSaved = false;
		SavedAt = 0;
		SavedReal = -1;
		Stopped = gl::Away::Why::None;
		Close(bStands ? LaterGrowth : FirstGrowth);
		State = Kind == EKind::Guest ? EGlState::Joining : !bStands ? EGlState::Reading : Kind == EKind::Menu ? EGlState::Menu : EGlState::Playing;
	}

	/// no game: nothing is to be seen, and the eye stays where it was
	void Drop()
	{
		Session.reset();
		Kind = EKind::None;
		if (Theatre.IsValid()) Theatre->Clear();
		const gl::View Last = Now.view;
		Now = gl::Show();
		Now.view = Last;
		Now.words.black = 1;
		bClosed = true;
		Curtain = 1;
	}

	void Close(double Longest) { bClosed = true; Curtain = 1; Shut = 0; Growth = Longest; }

	void Say(const TCHAR* Sentence) { if (Trouble.IsEmpty()) Trouble = Sentence; }       // the first one is the cause, the others only follow from it

	// ------------------------------------------------------------------ other computers
	/// the way with a code: everybody else is gone from now on
	void HangUp()
	{
		if (!bByCode) return;
		bByCode = false;
		Friends.Close();
		Guests.Reset();
	}

	/// a guest whose host has gone keeps what he needs to go on. Has to be asked before the game is thrown away
	void NoteLost()
	{
		if (Kind != EKind::Guest || !Session || !Session->ready()) return;
		Lost.Host = GlCore::Text(Session->play.people[0].name);
		Lost.Slot = bSaved ? Slot : FString();
		Lost.Address = Joined;
	}

	void Call(UWorld& W)
	{
		Joined = Plan.Address;
		if (const FString Code = FGlFriends::ReadCode(Plan.Address); FGlFriends::IsSetUp() && (!Code.IsEmpty() || TidyAddress(Plan.Address).IsEmpty()))
		{
			if (Code.IsEmpty()) { Say(TEXT("This is no code. It has eight signs, for example K7QF-2MXA. The letters I, L and O and the numbers 0 and 1 are never in it.")); Back(W); return; }
			bAsked = bByCode = true;
			State = EGlState::Joining;
			UE_LOG(LogGlacierLine, Display, TEXT("play: joins with a code"));
			Friends.Join(Code);
			return;
		}
		const FString Address = TidyAddress(Plan.Address);
		APlayerController* Own = Play.GetGameInstance()->GetFirstLocalPlayerController(&W);
		if (Address.IsEmpty() || !Own) { Say(TEXT("This is no address. It has numbers and dots, for example 192.168.178.20.")); Back(W); return; }
		bAsked = bLeaves = true;
		Waited = 0;
		State = EGlState::Joining;
		UE_LOG(LogGlacierLine, Display, TEXT("play: joins %s"), *Address);
		Own->ClientTravel(Address, TRAVEL_Absolute);
	}

	/// In the editor several games live in one program and all hear of every failure. As long as a connection is being made it has no world
	bool IsOurs(const UWorld* W) const { return W ? W->GetGameInstance() == Play.GetGameInstance() : State == EGlState::Joining && bLeaves; }

	void NetFailed(UWorld* W, UNetDriver*, ENetworkFailure::Type What, const FString& Error)
	{
		if (!IsOurs(W)) return;
		UE_LOG(LogGlacierLine, Warning, TEXT("network: %s, %s"), ENetworkFailure::ToString(What), *Error);
		const TCHAR* Why = nullptr;
		switch (What)
		{
		case ENetworkFailure::NetDriverAlreadyExists:
		case ENetworkFailure::NetDriverCreateFailure:
		case ENetworkFailure::NetDriverListenFailure: Why = TEXT("The connection for friends cannot be opened. Perhaps the game is running twice on this computer."); break;
		case ENetworkFailure::OutdatedClient:
		case ENetworkFailure::OutdatedServer:
		case ENetworkFailure::NetGuidMismatch:
		case ENetworkFailure::NetChecksumMismatch: Why = TEXT("The host has another version of the game."); break;
		default: Why = State == EGlState::Joining ? (Error.Contains(AGlGameMode::Full) ? AGlGameMode::Full : NoHost) : TEXT("The host has ended the game, or the connection was lost."); break;
		}
		const bool bOpening = What == ENetworkFailure::NetDriverAlreadyExists || What == ENetworkFailure::NetDriverCreateFailure || What == ENetworkFailure::NetDriverListenFailure;
		// a host only loses a guest, and the game mode tells that; and whoever leaves on purpose does not complain
		if (!bOpening && State != EGlState::Joining && (Net != NM_Client || bLeaves)) return;
		NoteLost();                                       // the engine opens its own map at once, and with it this game is gone
		if (Failure.IsEmpty()) Failure = Why;
	}
	void TravelFailed(UWorld* W, ETravelFailure::Type What, const FString& Error)
	{
		if (!IsOurs(W)) return;
		UE_LOG(LogGlacierLine, Warning, TEXT("travel: %s, %s"), ETravelFailure::ToString(What), *Error);
		if (bLeaves && Failure.IsEmpty()) Failure = State == EGlState::Joining ? NoHost : TEXT("The valley cannot be opened. The log says why.");
	}

	/// what the rules want to tell the other computers
	void Post(UWorld& W)
	{
		const std::vector<gl::Session::Parcel> Letters = Session->take();
		if (bByCode) { for (const gl::Session::Parcel& Letter : Letters) Friends.Send(Letter.to, Letter.bytes.data(), static_cast<int32>(Letter.bytes.size()), Letter.safe); return; }
		AGlPlayerController* To[gl::kPlayers] = {};
		for (FConstPlayerControllerIterator It = W.GetPlayerControllerIterator(); It; ++It)
		{
			AGlPlayerController* C = Cast<AGlPlayerController>(It->Get());
			if (!C) continue;
			if (Kind == EKind::Guest) { if (C->IsLocalController()) To[0] = C; }
			else if (C->Number > 0 && C->Number < gl::kPlayers) To[C->Number] = C;
		}
		for (const gl::Session::Parcel& Letter : Letters) if (Letter.to >= 0 && Letter.to < gl::kPlayers && To[Letter.to]) To[Letter.to]->Send(Letter.bytes.data(), static_cast<int32>(Letter.bytes.size()), Letter.safe);
		for (AGlPlayerController* C : To) if (C) C->Pump();
	}

	// ------------------------------------------------------------------ saving
	/// bWanted: by the player or the story, otherwise a game that was only looked into for a moment leaves no file. bHere: at once and not by a helper, because at the end of the program these may be gone
	void Save(bool bWanted, bool bHere = false)
	{
		const bool bCopy = Kind == EKind::Guest;          // the copy of the host's game: only when he has sent a new one
		if ((bCopy ? !bWanted : Kind != EKind::Host) || !Session || (!bWanted && !bSaved && Played < 20)) return;
		if (bSaved && Session->play.clock - SavedAt < 1) return;       // nothing has happened since the last file, and the older ones shall stay
		const std::string Text = Session->save();
		if (Text.empty()) return;
		if (bCopy) Slot = GlCore::Text(gl::friends_file(gl::read_saved(Text)));
		bSaved = true;
		SavedAt = Session->play.clock;
		SavedReal = FPlatformTime::Seconds();
		Written();
		const FString File = GamesFolder() / Slot;
		TArray<uint8> Bytes(reinterpret_cast<const uint8*>(Text.data()), static_cast<int32>(Text.size()));
		if (bHere) WriteGame(File, Bytes); else Writing = Async(EAsyncExecution::ThreadPool, [File, Bytes = MoveTemp(Bytes)] { return WriteGame(File, Bytes); });
	}
	/// is he still there? A lone player finds the world as he left it; with friends it goes on, and what he drives comes to a stop
	void Watch(double Seconds)
	{
		const bool bAlone = Kind == EKind::Host && Guests.Num() == 0;
		gl::Away::Look L;
		L.front = FPlatformApplicationMisc::IsThisApplicationForeground();
		L.pad_used = GlHud::Gamepad();
		L.pad_there = HasGamepad(FSlateApplication::Get());
		L.utc = static_cast<double>(FDateTime::UtcNow().GetTicks()) / ETimespan::TicksPerSecond;
		L.plays = State == EGlState::Playing && !bClosed && Kind != EKind::Menu;
		L.paused = bPaused;
		L.alone = bAlone;
		L.asks = FGlChoices::Get().bStop;
		if (const gl::Away::Why Why = Leave.look(L, Seconds); Why != gl::Away::Why::None) { bPaused = true; Stopped = Why; }
		Session->away(Leave.gone() && !(bPaused && bAlone));
	}
	/// not every version of the engine may know this question: then a gamepad is always there
	template <class T> static bool HasGamepad(const T& App) { if constexpr (requires { App.IsGamepadAttached(); }) return App.IsGamepadAttached(); else return true; }

	/// waits until the last file is on the disk
	void Written()
	{
		if (!Writing.IsValid()) return;
		if (!Writing.Get()) Say(TEXT("The game could not be saved. Perhaps the disk is full."));
		Writing.Reset();
	}

	TArray<FGlSaved> List()
	{
		Written();
		TArray<FString> Found, Names;
		IFileManager::Get().FindFiles(Found, *(GamesFolder() / TEXT("*.*")), true, false);
		for (const FString& File : Found) { int32 Dot = INDEX_NONE; if (File.FindChar(TEXT('.'), Dot) && Dot > 0) Names.AddUnique(File.Left(Dot)); }
		TArray<FGlSaved> All;
		int32 Letters = 0;
		if (Valley) for (std::size_t P = Valley->letters.find("\nletter "); P != std::string::npos; P = Valley->letters.find("\nletter ", P + 1)) ++Letters;
		for (const FString& Name : Names)
		{
			FGlSaved One;
			const std::string Text = ReadGame(Name, &One.When);
			if (Text.empty()) continue;
			const gl::Saved About = gl::read_saved(Text, Valley ? &Valley->story : nullptr);
			if (!About.ok) continue;                      // of a story that this game does not know
			One.Slot = Name;
			One.With = GlCore::Text(About.with);
			One.Title = GlCore::Text(About.title) + (One.With.IsEmpty() ? FString() : TEXT(", with ") + One.With);
			One.Facts = GlCore::Text(About.facts(Letters));
			One.Chapter = About.number;
			All.Add(MoveTemp(One));
		}
		All.Sort([](const FGlSaved& A, const FGlSaved& B) { return A.When != B.When ? A.When > B.When : A.Slot > B.Slot; });
		return All;
	}

	// ------------------------------------------------------------------ the menu
	/// the camera jumps to the next place, behind the curtain
	void Place(int32 Next)
	{
		const FGlShot& S = Shots[Next];
		Shot = Next;
		ShotTime = 0;
		gl::Play& P = Session->play;
		gl::Stand Below;                                  // the rules choose the sounds by the place of the own player: it stands on the ground under the camera, unseen
		Below.at = S.At;
		const gl::Touch Ground = Valley->world.down(S.At, 2000);
		if (Ground.ok) Below.at.z -= Ground.t;
		P.place_me(Below);
		P.weather.by_itself = false;
		P.weather.hour = S.Hour;
		P.weather.set(S.Mood, true);
		if (S.Train != 0) { P.rail.place(S.bUphill ? -S.Train : S.Train, S.bUphill); P.rail.t.speed = 10; P.rail.plan = S.bUphill ? 2 : 0; P.rail.waited = 0; }
		Close(bStands ? LaterGrowth : FirstGrowth);
	}
	/// The music of the title: from the first moment, while the valley is still being read, until a game begins. It is not one of the sounds of the theatre, because the theatre is emptied then, and this has to fade away
	void Sing(UWorld& W, double Seconds)
	{
		const bool bWanted = !bPlan && !bLeaves && (Kind == EKind::None || Kind == EKind::Menu) && (State == EGlState::Menu || State == EGlState::Reading);
		UAudioComponent* Part = Theme.Get();
		if (!Part)
		{
			const FString Path = GlCore::Sound("music_title");
			if (!bWanted || bNoTheme) return;
			USoundWave* Wave = FPackageName::DoesPackageExist(FPackageName::ObjectPathToPackageName(Path)) ? LoadObject<USoundWave>(nullptr, *Path) : nullptr;
			AActor* Holder = W.GetWorldSettings();
			if (!Wave || !Holder) { bNoTheme = true; UE_LOG(LogGlacierLine, Display, TEXT("play: no music for the title")); return; }
			Wave->bLooping = true;
			Wave->VirtualizationMode = EVirtualizationMode::PlayWhenSilent;
			Part = NewObject<UAudioComponent>(Holder, NAME_None, RF_Transient);
			Part->bAutoActivate = false;
			Part->bAutoDestroy = false;
			Part->bStopWhenOwnerDestroyed = true;
			Part->bAllowSpatialization = false;
			Part->bIsUISound = true;
			Part->SetSound(Wave);
			Holder->AddInstanceComponent(Part);           // so nobody throws it away while it plays
			Part->RegisterComponent();
			Part->SetVolumeMultiplier(.01f);              // not 0: the engine may drop a sound that begins silently
			Part->Play();
			Theme = Part;
			ThemeLevel = .1;
		}
		ThemeLevel = gl::towards(ThemeLevel, bWanted ? 1 : 0, Seconds / (bWanted ? 2.5 : 4));
		if (ThemeLevel <= 0) { Part->Stop(); Part->DestroyComponent(); Theme = nullptr; return; }
		const FGlChoices& C = FGlChoices::Get();
		Part->SetVolumeMultiplier(static_cast<float>(FMath::Max(ThemeLevel * ThemeLevel * FMath::Clamp(C.Volume, 0., 2.) * FMath::Clamp(C.Music, 0., 1.), 1.e-4)));
	}
	void Film(double Seconds)
	{
		const FGlShot& S = Shots[Shot];
		if (!bClosed) ShotTime += Seconds;
		Aim(S, ShotTime, Now.view);
		Now.words = gl::Words();
		Now.sounds.erase(std::remove_if(Now.sounds.begin(), Now.sounds.end(), [](const gl::Heard& H) { return H.head && H.sound.compare(0, 6, "music_") == 0; }), Now.sounds.end());      // the title has its own
		Now.things.erase(std::remove_if(Now.things.begin(), Now.things.end(), [](const gl::Drawn& D) { return D.own; }), Now.things.end());
		if (ShotTime >= S.Lasts && (Curtain += Seconds / ShotFade) >= 1) Place((Shot + 1) % ShotCount);
	}

	// ------------------------------------------------------------------ one picture
	void Tick(double Seconds)
	{
		UWorld* W = Play.GetGameInstance()->GetWorld();
		if (!W || !W->IsGameWorld()) return;
		Seconds = FMath::Clamp(Seconds, 0., LongestStep);
		if (Map.Get() != W) Enter(*W);
		if (!bKnown) { bKnown = true; Net = W->GetNetMode(); if (Net == NM_Client) State = EGlState::Joining; }
		ShowScreen();
		Sing(*W, Seconds);
		Friends.Tick(Seconds);
		if (bByCode && Kind != EKind::Host && Friends.State() == FGlFriends::EState::Failed && Failure.IsEmpty()) Failure = Friends.Trouble();
		if (!bFurnished && W->HasBegunPlay()) Furnish(*W);        // on a guest only when the host has told about its game
		if (!Valley && !Fetch()) return;
		if (Writing.IsValid() && Writing.IsReady()) Written();
		if (!Failure.IsEmpty()) { NoteLost(); Say(*Failure); Failure.Reset(); Back(*W); }
		if (bLeaves)
		{
			Waited += Seconds;
			if (State == EGlState::Joining) { if (Waited > CallTime) Failure = NoHost; }
			else if (Waited > OpenTime) { bLeaves = bPlan = false; Net = NM_Standalone; Say(TEXT("The valley cannot be opened again. The log says why.")); }
			return;
		}
		if (!Session) Decide(*W, Seconds);
		if (!Session) return;

		Watch(Seconds);
		// a lone player stops the world. Whoever is in the menu, looks at another window or waits for the valley has no hands, but keeps the direction of view
		const bool bAlone = Kind == EKind::Host && Guests.Num() == 0, bRests = bPaused || bClosed || Kind == EKind::Menu || !FPlatformApplicationMisc::IsThisApplicationForeground();
		Teach();
		Session->play.rail.shaking = FGlChoices::Get().Shake;       // the swaying of the carriages and the head that gives way; the shaking of blows is in GlPlayer.cpp
		if (bRests) { gl::Hands Rest; Rest.yaw = Hands.yaw; Rest.pitch = Hands.pitch; Session->hands(Rest); } else Session->hands(Hands);
		if (!(bPaused && bAlone) && !(bClosed && Kind == EKind::Host && (bAlone || !bStands))) { Session->step(Seconds); Played += Seconds; }
		if (Kind != EKind::Menu) Post(*W);
		Session->show(Now);
		if (Kind == EKind::Menu) Film(Seconds);
		if (Kind == EKind::Host && bByCode && Now.words.cast.size() > 0) Now.words.code = GlCore::Text(Friends.Code());
		if ((Kind == EKind::Host || Kind == EKind::Guest) && Now.saves != SavesSeen) { SavesSeen = Now.saves; Save(true); }
		if (Kind == EKind::Guest && !Session->ready())
		{
			const std::string& Answer = Now.words.title;
			if (!Answer.empty() && Answer != "Connecting") Failure = GlCore::Text(Answer);
			else if ((Waited += Seconds) > WelcomeTime) Failure = bByCode ? NoFriend : NoHost;
		}

		// the story has taken the player somewhere else: there the grass has to grow first
		if (!bClosed && Kind != EKind::Menu && gl::length(Now.view.at - Eye) > Leap) Close(LaterGrowth);
		Eye = Now.view.at;
		if (bClosed) Curtain = 1; else if (Kind != EKind::Menu || ShotTime < Shots[Shot].Lasts) Curtain = FMath::Max(0., Curtain - Seconds / CurtainFade);
		Now.words.black = FMath::Max(Now.words.black, Curtain * Curtain * (3 - 2 * Curtain));
		const float Real = static_cast<float>(Seconds);
		if (World.IsValid()) World->Follow(Now, Real);
		if (Theatre.IsValid()) Theatre->Show(Now, Real);
		if (Sky.IsValid()) Sky->Show(Now, Real);
		if (Meadow.IsValid())
		{
			if (!bGrows && Files->bPlants) { bGrows = true; Meadow->Start(&Valley->world, &Files->Cover, &Files->Masks); }
			Meadow->Follow(GlCore::Place(Now.view.at));
		}
		if (bClosed) Look(Seconds);
	}

	/// may the curtain open?
	void Look(double Seconds)
	{
		if (!World.IsValid() || !World->IsReady() || (Kind == EKind::Guest && !Session->ready())) return;
		Shut += Seconds;
		const bool bGrown = !bGrows || !Meadow.IsValid() || Meadow->IsReady();
		if (Shut < .3 || (!bGrown && Shut < Growth)) return;
		if (!bStands)
		{
			const FString Why = World->Trouble();
			if (!Why.IsEmpty()) Say(*Why);
			UE_LOG(LogGlacierLine, Display, TEXT("play: the valley stands, %d plants%s"), Meadow.IsValid() ? Meadow->Plants() : 0, bGrown ? TEXT("") : TEXT(", more are growing"));
		}
		bClosed = false;
		bStands = bOnce = true;
		State = Kind == EKind::Menu ? EGlState::Menu : EGlState::Playing;
	}
};

// ================================================================== the outside
UGlPlay* UGlPlay::Get(const UObject* Near)
{
	const UWorld* World = Near ? Near->GetWorld() : nullptr;
	const UGameInstance* Game = World ? World->GetGameInstance() : nullptr;
	return Game ? Game->GetSubsystem<UGlPlay>() : nullptr;
}

EGlState UGlPlay::State() const { return In.IsValid() ? In->State : EGlState::Reading; }
double UGlPlay::Progress() const { return In.IsValid() ? In->Progress() : 0; }
const FString& UGlPlay::Trouble() const { static const FString None; return In.IsValid() ? In->Trouble : None; }
const gl::Show& UGlPlay::Now() const { static const gl::Show None = [] { gl::Show S; S.words.black = 1; return S; }(); return In.IsValid() ? In->Now : None; }
std::shared_ptr<const gl::Valley> UGlPlay::Valley() const { return In.IsValid() ? In->Valley : nullptr; }

void UGlPlay::Begin(const FGlStart& How)
{
	if (!In.IsValid()) return;
	FInside& I = *In;
	I.Save(false);
	UWorld* W = I.Map.Get();
	if (W && I.bLeaves) I.Back(*W);
	I.Trouble.Reset();
	I.Failure.Reset();
	I.HangUp();
	I.Drop();
	I.Plan = How;
	if (How.Address.IsEmpty() || How.Address != I.Lost.Address) I.Lost = FGlLost();
	I.bPlan = true;
	I.bAsked = I.bPaused = false;
	// Decide() does it in the next step, but the menu closes at once
	I.State = !How.Address.IsEmpty() ? EGlState::Joining : I.bStands && (!How.bFriends || FGlFriends::IsSetUp()) && I.Net == NM_Standalone ? EGlState::Playing : EGlState::Reading;
}

void UGlPlay::ToMenu()
{
	if (!In.IsValid() || !In->Valley) return;
	In->Save(false);
	if (In->State == EGlState::Playing) In->Lost = FGlLost();
	if (UWorld* W = In->Map.Get()) In->Back(*W);
}

void UGlPlay::Continue() { Pause(false); }
bool UGlPlay::IsPaused() const { return In.IsValid() && In->bPaused; }
void UGlPlay::Pause(bool bOn) { if (!In.IsValid()) return; In->bPaused = bOn && In->State == EGlState::Playing; In->Stopped = gl::Away::Why::None; }
TArray<FGlSaved> UGlPlay::Saves() const { return In.IsValid() ? In->List() : TArray<FGlSaved>(); }
void UGlPlay::SaveNow() { if (!In.IsValid()) return; In->Save(true); if (In->Kind == FInside::EKind::Host) In->Session->share(); }
void UGlPlay::Erase(const FString& Slot)
{
	if (!In.IsValid() || Slot.IsEmpty()) return;
	In->Written();
	for (const TCHAR* End : GameEnds) if (const FString File = GamesFolder() / Slot + End; IFileManager::Get().FileExists(*File)) IFileManager::Get().Delete(*File);
	if (In->Lost.Slot == Slot) In->Lost.Slot.Reset();
}
double UGlPlay::SavedAgo() const { return In.IsValid() && In->SavedReal >= 0 ? FPlatformTime::Seconds() - In->SavedReal : -1; }
const FGlLost& UGlPlay::Lost() const { static const FGlLost None; return In.IsValid() ? In->Lost : None; }
FString UGlPlay::StoppedBecause() const { return In.IsValid() && In->bPaused ? GlCore::Text(std::string(gl::Away::say(In->Stopped))) : FString(); }
FString UGlPlay::Edition() const
{
	if (!In.IsValid() || !In->Valley) return FString();
	const gl::Edition& E = In->Valley->edition;
	return GlCore::Text(E.date.empty() ? E.sign() : gl::Edition::say(E.date, true) + ", " + E.sign());
}
bool UGlPlay::IsHost() const { return In.IsValid() && In->Kind != FInside::EKind::Guest && In->State != EGlState::Joining; }
int32 UGlPlay::Round() const { return In.IsValid() ? In->Games : 0; }
void UGlPlay::GiveUp(const FString& Why) { if (!In.IsValid()) return; In->NoteLost(); if (In->Failure.IsEmpty()) In->Failure = Why; }
void UGlPlay::Hands(const gl::Hands& H) { if (In.IsValid()) In->Hands = H; }

TArray<FString> UGlPlay::Friends() const
{
	TArray<FString> Names;
	if (!In.IsValid() || !In->Session || In->Kind == FInside::EKind::Menu) return Names;
	const gl::Play& P = In->Session->play;
	for (int32 I = 0; I < gl::kPlayers; ++I) if (I != P.me && P.people[static_cast<std::size_t>(I)].here) Names.Add(GlCore::Text(P.people[static_cast<std::size_t>(I)].name));
	return Names;
}

bool UGlPlay::HasCodes() { return FGlFriends::IsSetUp(); }
FString UGlPlay::Code() const { return In.IsValid() && In->bByCode && In->Kind == FInside::EKind::Host ? In->Friends.Code() : FString(); }
FString UGlPlay::CodeNews() const
{
	if (!In.IsValid() || !In->bByCode || In->Kind != FInside::EKind::Host || !In->Friends.Code().IsEmpty()) return FString();
	return In->Friends.Trouble().IsEmpty() ? FString(TEXT("The code for your friends is being made.")) : In->Friends.Trouble() + TEXT(" It is tried again.");
}

void UGlPlay::Came(int32 Guest)
{
	if (!In.IsValid() || Guest < 1 || Guest >= gl::kPlayers) return;
	In->LookAtMap();
	In->Guests.Add(Guest);
	if (In->Kind == FInside::EKind::Host) In->Session->came(Guest);
}
void UGlPlay::Gone(int32 Guest)
{
	if (!In.IsValid()) return;
	In->Guests.Remove(Guest);
	if (In->Kind == FInside::EKind::Host) In->Session->gone(Guest);
}
void UGlPlay::Arrived(int32 From, const TArray<uint8>& Bytes)
{
	if (!In.IsValid() || Bytes.Num() == 0) return;
	In->LookAtMap();
	const bool bGuest = In->Kind == FInside::EKind::Guest;
	if (!bGuest && In->Kind != FInside::EKind::Host) return;      // too early: a guest says hello again and again until it is heard
	if (bGuest ? From == 0 : From > 0) In->Session->receive(From, Bytes.GetData(), static_cast<std::size_t>(Bytes.Num()));
}

bool UGlPlay::ShouldCreateSubsystem(UObject* Outer) const { return Super::ShouldCreateSubsystem(Outer) && !IsRunningCommandlet() && !IsRunningDedicatedServer(); }

void UGlPlay::Initialize(FSubsystemCollectionBase& Collection)
{
	Super::Initialize(Collection);
	// the editor has its own menu for the quality; there ours counts only when somebody turns it while playing
	if (!GIsEditor) FGlChoices::Get().Apply();
	In = MakeShared<FInside>(*this);
}

void UGlPlay::Deinitialize()
{
	In.Reset();
	Super::Deinitialize();
}

void UGlPlay::Tick(float DeltaTime) { if (In.IsValid()) In->Tick(DeltaTime); }
ETickableTickType UGlPlay::GetTickableTickType() const { return IsTemplate() ? ETickableTickType::Never : ETickableTickType::Conditional; }
bool UGlPlay::IsTickable() const { return In.IsValid(); }
UWorld* UGlPlay::GetTickableGameObjectWorld() const { return IsTemplate() ? nullptr : GetGameInstance()->GetWorld(); }
TStatId UGlPlay::GetStatId() const { RETURN_QUICK_DECLARE_CYCLE_STAT(UGlPlay, STATGROUP_Tickables); }

// ================================================================== the settings
namespace
{
	const TCHAR* const ChoicesSection = TEXT("GlacierLine");       // of choices.txt (GlSaves.h); only what belongs to the picture of this computer stays in GameUserSettings.ini
}

FGlChoices& FGlChoices::Get()
{
	static FGlChoices One = []
	{
		FGlChoices C;
		const auto Read = [](const TCHAR* Key, double& Value, double Least, double Most) { GlSaves::Get(ChoicesSection, Key, Value, Least, Most); };
		GlSaves::Get(ChoicesSection, TEXT("Name"), C.Name);
		Read(TEXT("Mouse"), C.Mouse, .05, 10);
		Read(TEXT("Volume"), C.Volume, 0, 1);
		Read(TEXT("Music"), C.Music, 0, 1);
		Read(TEXT("Fov"), C.Fov, 50, 110);
		Read(TEXT("Shake"), C.Shake, 0, 1);
		Read(TEXT("Vibration"), C.Vibration, 0, 1);
		GlSaves::Get(ChoicesSection, TEXT("Follow"), C.bFollow);
		GlSaves::Get(ChoicesSection, TEXT("Stop"), C.bStop);
		GlSaves::Get(ChoicesSection, TEXT("Learned"), C.Learned);
		GlSaves::Get(ChoicesSection, TEXT("Invert"), C.bInvert);
		GlSaves::Get(ChoicesSection, TEXT("Subtitles"), C.bSubtitles);
		GlSaves::Get(ChoicesSection, TEXT("Instruments"), C.bInstruments);
		double Quality = C.Quality;
		Read(TEXT("Quality"), Quality, 0, 3);
		C.Quality = FMath::RoundToInt32(Quality);
		return C;
	}();
	return One;
}

void FGlChoices::Save()
{
	const auto Write = [](const TCHAR* Key, double Value) { GlSaves::Set(ChoicesSection, Key, Value); };
	GlSaves::Set(ChoicesSection, TEXT("Name"), Name);
	Write(TEXT("Mouse"), Mouse);
	Write(TEXT("Volume"), Volume);
	Write(TEXT("Music"), Music);
	Write(TEXT("Fov"), Fov);
	Write(TEXT("Shake"), Shake);
	Write(TEXT("Vibration"), Vibration);
	GlSaves::Set(ChoicesSection, TEXT("Follow"), bFollow);
	GlSaves::Set(ChoicesSection, TEXT("Stop"), bStop);
	GlSaves::Set(ChoicesSection, TEXT("Learned"), Learned);
	GlSaves::Set(ChoicesSection, TEXT("Invert"), bInvert);
	GlSaves::Set(ChoicesSection, TEXT("Subtitles"), bSubtitles);
	GlSaves::Set(ChoicesSection, TEXT("Instruments"), bInstruments);
	Write(TEXT("Quality"), Quality);
	GlSaves::Flush();
}

void FGlChoices::Apply()
{
	static int32 Last = -1;
	const int32 Level = FMath::Clamp(Quality, 0, 3);
	if (Level == Last) return;                                // the settings page calls this at every step of every slider
	Last = Level;
	// How many points are really drawn before the engine makes them sharp: the engine has chosen that for this screen, and for the two fine levels it stays.
	// The value is written down before it is changed for the first time, because the engine keeps ours for the next start
	float Sharp = Scalability::GetQualityLevels().ResolutionQuality;
	if (GConfig && !GConfig->GetFloat(ChoicesSection, TEXT("Sharp"), Sharp, GGameUserSettingsIni)) { GConfig->SetFloat(ChoicesSection, TEXT("Sharp"), Sharp, GGameUserSettingsIni); GConfig->Flush(false, GGameUserSettingsIni); }
	Scalability::FQualityLevels Levels;
	Levels.SetFromSingleQualityLevel(Level);
	Levels.ResolutionQuality = Level == 0 ? 50.f : Level == 1 ? 59.f : Sharp;
	Scalability::SetQualityLevels(Levels);
}
