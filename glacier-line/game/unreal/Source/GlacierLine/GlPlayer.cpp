#include "GlPlayer.h"

#include "Camera/CameraTypes.h"
#include "Camera/PlayerCameraManager.h"
#include "Components/SceneComponent.h"
#include "Engine/World.h"
#include "InputCoreTypes.h"

#include "GlacierLine.h"
#include "GlHud.h"
#include "GlPlay.h"
#include "GlCore.h"

// ================================================================== parcels in pieces
void FGlPieces::Cut(const uint8* Bytes, int32 Size, TArray<TArray<uint8>>& Out)
{
	int32 At = 0;
	do
	{
		const int32 Part = FMath::Min(Size - At, MostPiece);
		TArray<uint8>& Piece = Out.AddDefaulted_GetRef();
		Piece.Reserve(Part + 1);
		Piece.Add(At + Part == Size ? 1 : 0);
		Piece.Append(Bytes + At, Part);
		At += Part;
	} while (At < Size);
}

int32 FGlPieces::Join(const TArray<uint8>& Piece)
{
	if (bWhole) { Joined.Reset(); bWhole = false; }
	const int32 Part = Piece.Num() - 1;
	// Cut() makes nothing else: only the last piece may be shorter
	if (Part < 0 || Part > MostPiece || Piece[0] > 1 || (Piece[0] == 0 && Part < MostPiece) || Joined.Num() + Part > MostParcel) { Joined.Empty(); return -1; }
	Joined.Append(Piece.GetData() + 1, Part);
	bWhole = Piece[0] == 1;
	return bWhole ? 1 : 0;
}

// ================================================================== the player at the computer
namespace
{
	// How many pieces of long parcels leave in one picture. The engine keeps every piece until the other side has confirmed it, and breaks the connection when 256 of them wait
	constexpr int32 AtOnce = 3;
	constexpr double Usual = 39;                       // half of the angle of view, degrees, for which "Mouse speed 1" is meant
	constexpr double HighestLook = 85;                 // degrees up and down

	double Spread(double Half) { return FMath::Tan(FMath::DegreesToRadians(Half)); }

	/// How much of the world is in the picture, 1 = as usual. The rules think in the usual angle and make it a little wider or narrower; the player has chosen what is usual
	double Width(const gl::View& V) { return Spread(FMath::Clamp(V.fov, 5., 150.) / 2) * Spread(FGlChoices::Get().Fov / 2) / (Spread(Usual) * Spread(Usual)); }

	/// a stick turns slowly near its middle: aiming and quick turns with the same thumb
	double Soft(double Way) { return Way * (.35 + .65 * FMath::Abs(Way)); }

	/// The eye of the rules as a camera of the engine. Wide: how much wider the screen is than 16 to 9; there more is seen at the sides, not less above and below
	void SeeAs(const gl::Show& Now, double Wide, FMinimalViewInfo& Out)
	{
		const gl::View& V = Now.view;
		double Yaw = V.yaw, Pitch = V.pitch, Roll = V.roll;
		gl::V3 At = V.at;
		if (const double Shake = FMath::Clamp(V.shake, 0., 1.) * FGlChoices::Get().Shake; Shake > .001)
		{
			// Slow waves without a pattern, six numbers that do not know each other. They follow the clock of the rules: when the world stands still, so does the picture
			const auto Wave = [T = Now.time](double Speed) { return static_cast<double>(FMath::PerlinNoise1D(static_cast<float>(FMath::Fmod(T * Speed, 256.)))); };
			const double Turn = FMath::DegreesToRadians(1.1) * Shake, Way = .025 * Shake;
			Yaw += Turn * Wave(9.1);
			Pitch += Turn * Wave(10.7);
			Roll += Turn * .8 * Wave(7.9);
			At += gl::V3(Way * Wave(8.3), Way * Wave(9.7), Way * Wave(11.3));
		}
		Out.Location = GlCore::Place(At);
		Out.Rotation = GlCore::Look(Yaw, Pitch, Roll);
		Out.FOV = static_cast<float>(2 * FMath::RadiansToDegrees(FMath::Atan(Width(V) * Spread(Usual) * Wide)));
	}
}

void AGlPlayerController::PlayerTick(float DeltaTime)
{
	Super::PlayerTick(DeltaTime);                     // here the engine sorts the keys of this picture
	if (UGlPlay* Play = UGlPlay::Get(this)) ReadHands(*Play, DeltaTime);
	{
		const UGlPlay* Play = UGlPlay::Get(this);
		const bool bFelt = Play && Play->State() == EGlState::Playing && !Play->IsPaused() && !GlHud::WantsMouse() && GlHud::Gamepad();
		const double Much = FGlChoices::Get().Vibration;
		Rumble(bFelt ? Play->Now().feel.low * Much : 0, bFelt ? Play->Now().feel.high * Much : 0);
	}
	FollowMouse(GlHud::WantsMouse());
}

void AGlPlayerController::ReadHands(UGlPlay& Play, float DeltaTime)
{
	// a key that was pressed and let go between two pictures counts too
	const auto Hit = [this](const FKey& K) { return WasInputKeyJustPressed(K); };
	const auto Down = [this](const FKey& K) { return IsInputKeyDown(K) || WasInputKeyJustPressed(K); };
	const auto Way = [&Down](const FKey& Less, const FKey& More) { return (Down(More) ? 1. : 0.) - (Down(Less) ? 1. : 0.); };
	const auto Stick = [this](const FKey& K) { return FMath::Clamp(static_cast<double>(GetInputAnalogKeyState(K)), -1., 1.); };

	if (Round != Play.Round()) { Round = Play.Round(); Yaw = Pitch = 0; bRuns = false; }
	// P: the window of the editor keeps Esc for itself
	if ((Hit(EKeys::Escape) || Hit(EKeys::Gamepad_Special_Right) || Hit(EKeys::P)) && !GlHud::Escape() && Play.State() == EGlState::Playing) Play.Pause(!Play.IsPaused());

	gl::Hands H;
	if (Play.State() == EGlState::Playing && !Play.IsPaused() && !GlHud::WantsMouse())
	{
		const gl::Show& Now = Play.Now();
		const FGlChoices& Choices = FGlChoices::Get();

		// one step of the mouse is one degree in the usual view. A narrower view turns more slowly, so that a thing passes the middle of the picture equally fast
		float X = 0, Y = 0;
		GetInputMouseDelta(X, Y);
		const double Speed = FMath::DegreesToRadians(Width(Now.view)), Up = Choices.bInvert ? -1 : 1;
		Yaw += Speed * (X * Choices.Mouse + 150 * DeltaTime * Soft(Stick(EKeys::Gamepad_RightX)));
		Pitch += Speed * Up * (Y * Choices.Mouse + 100 * DeltaTime * Soft(Stick(EKeys::Gamepad_RightY)));
		const double Highest = FMath::DegreesToRadians(HighestLook);
		Pitch = FMath::Clamp(Pitch, -Highest, Highest);

		const bool bTrain = Now.words.ride == "train", bWheels = !bTrain && !Now.words.ride.empty(), bList = !Now.words.cast.empty() && Now.words.answers.empty() && Now.words.page.empty(), bCross = Now.words.answers.empty() && Now.words.page.empty() && !bList;      // otherwise the screen needs the cross itself
		const double Side = Stick(EKeys::Gamepad_LeftX), Ahead = Stick(EKeys::Gamepad_LeftY);
		// the stick alone steers, gas and brake are the triggers: a thumb that is not quite level shall not drive off
		H.ahead = FMath::Clamp(FMath::Clamp(Way(EKeys::S, EKeys::W) + (bList ? 0. : Way(EKeys::Down, EKeys::Up)), -1., 1.) + (bTrain || bWheels ? 0 : Ahead), -1., 1.);
		H.side = FMath::Clamp(Way(EKeys::A, EKeys::D) + Way(EKeys::Left, EKeys::Right) + Side, -1., 1.);
		H.gas = FMath::Max(0., Stick(EKeys::Gamepad_RightTriggerAxis));
		H.brake = FMath::Max(0., Stick(EKeys::Gamepad_LeftTriggerAxis));
		H.steer = Side;

		if (Hit(EKeys::Gamepad_LeftThumbstick)) bRuns = true;
		if (Side * Side + Ahead * Ahead < .04) bRuns = false;
		const bool bLeft = Down(EKeys::Gamepad_LeftShoulder), bRight = Down(EKeys::Gamepad_RightShoulder), bSpace = Down(EKeys::SpaceBar);
		H.run = Down(EKeys::LeftShift) || Down(EKeys::RightShift) || bRuns;
		H.jump = bSpace || bRight;
		H.crouch = Down(EKeys::C) || Down(EKeys::LeftControl) || bLeft;
		H.hand_brake = bSpace || Down(EKeys::G) || (!bTrain && bRight) || (bCross && Down(EKeys::Gamepad_DPad_Down));

		const bool bOkay = Down(EKeys::E) || Down(EKeys::Gamepad_FaceButton_Bottom);
		H.use = bOkay;
		H.next = bOkay || Down(EKeys::Enter) || Down(EKeys::LeftMouseButton);
		H.back = Down(EKeys::Q) || Down(EKeys::Gamepad_FaceButton_Right);
		H.lamps = Down(EKeys::F) || Down(EKeys::Gamepad_FaceButton_Left);
		H.camera = Down(EKeys::V) || Down(EKeys::Gamepad_FaceButton_Top);
		H.horn = Down(EKeys::H) || (bCross && Down(EKeys::Gamepad_DPad_Up));

		H.lever = FMath::Clamp(Way(EKeys::Subtract, EKeys::Add) + Way(EKeys::Hyphen, EKeys::Equals) + (bTrain ? (bRight ? 1. : 0.) - (bLeft ? 1. : 0.) : 0.), -1., 1.);
		H.change = Down(EKeys::R) || (bCross && Down(EKeys::Gamepad_DPad_Right));
		H.sand = Down(EKeys::X) || (bCross && Down(EKeys::Gamepad_DPad_Left));
		H.emergency = Down(EKeys::B) || (bLeft && bRight);
		// comma lets the air brake go, full stop puts it on, as the lever stands in a real cab: down is on
		H.air = FMath::Clamp(Way(EKeys::Comma, EKeys::Period) - (bTrain && FMath::Abs(Ahead) > .4 && FMath::Abs(Ahead) > FMath::Abs(Side) ? Ahead : 0.), -1., 1.);
		// the list of who one can be, and signs to the others (core/gl_cast.h, core/gl_sign.h)
		H.pick = bList ? static_cast<int>(FMath::Clamp(Way(EKeys::Up, EKeys::Down) + Way(EKeys::Gamepad_DPad_Up, EKeys::Gamepad_DPad_Down), -1., 1.)) : 0;
		H.sign = Down(EKeys::T) || (Now.words.ride.empty() && Now.words.answers.empty() && Now.words.page.empty() && Down(EKeys::Gamepad_DPad_Right));
		H.behind = Down(EKeys::MiddleMouseButton) || Down(EKeys::Gamepad_RightThumbstick);

		static const FKey Numbers[] = {EKeys::One, EKeys::Two, EKeys::Three, EKeys::Four, EKeys::Five, EKeys::Six, EKeys::Seven, EKeys::Eight, EKeys::Nine, EKeys::NumPadOne, EKeys::NumPadTwo, EKeys::NumPadThree, EKeys::NumPadFour, EKeys::NumPadFive, EKeys::NumPadSix, EKeys::NumPadSeven, EKeys::NumPadEight, EKeys::NumPadNine};
		H.answer = GlHud::Answer();
		if (!Now.words.answers.empty() || !Now.words.signs.empty()) for (int32 I = 0; I < static_cast<int32>(UE_ARRAY_COUNT(Numbers)); ++I) if (Down(Numbers[I])) H.answer = I % 9 + 1;
	}
	H.yaw = Yaw;
	H.pitch = Pitch;
	Play.Hands(H);
}

void AGlPlayerController::Rumble(double Low, double High)
{
	const auto Run = [](auto* Me, uint64& Handle, double Much, bool bLarge)
	{
		if constexpr (requires { static_cast<uint64>(Me->PlayDynamicForceFeedback(1.f, 1.f, true, false, true, false, EDynamicForceFeedbackAction::Start, 0)); })
		{
			// a new short one in every picture: when the game stands still for a moment the motor stops by itself
			if (Handle) Me->PlayDynamicForceFeedback(0.f, 0.f, bLarge, !bLarge, bLarge, !bLarge, EDynamicForceFeedbackAction::Stop, Handle);
			Handle = 0;
			if (Much > .01) Handle = static_cast<uint64>(Me->PlayDynamicForceFeedback(static_cast<float>(FMath::Min(Much, 1.)), .25f, bLarge, !bLarge, bLarge, !bLarge, EDynamicForceFeedbackAction::Start, 0));
		}
	};
	Run(this, Heavy, Low, true);
	Run(this, Light, High, false);
}

void AGlPlayerController::FollowMouse(bool bWants)
{
	const int32 Wants = bWants ? 1 : 0;
	if (Mouse == Wants) return;
	Mouse = Wants;
	SetShowMouseCursor(bWants);
	if (bWants)
	{
		// never "UI only": with that the engine keeps every key away from here
		FInputModeGameAndUI Free;
		Free.SetLockMouseToViewportBehavior(EMouseLockMode::DoNotLock);
		Free.SetHideCursorDuringCapture(false);
		SetInputMode(Free);
	}
	else SetInputMode(FInputModeGameOnly());
}

void AGlPlayerController::CalcCamera(float DeltaTime, FMinimalViewInfo& OutResult)
{
	const UGlPlay* Play = UGlPlay::Get(this);
	if (!Play) { Super::CalcCamera(DeltaTime, OutResult); return; }
	int32 X = 0, Y = 0;
	GetViewportSize(X, Y);
	SeeAs(Play->Now(), X > 0 && Y > 0 ? FMath::Clamp(X * 9. / (Y * 16.), 1., 3.) : 1., OutResult);
	// The engine keeps the angle up and down and reckons it out of FOV, which goes across, and AspectRatio. Unless it is told the shape of the window it takes 4 to 3, and the view gets a third too wide
	OutResult.AspectRatio = X > 0 && Y > 0 ? static_cast<float>(X) / static_cast<float>(Y) : 16.f / 9.f;
	// The engine makes a fine picture out of several old ones. After a jump these show another place and have to go. Nobody travels faster than 60 m/s
	if (FVector::Dist(Eye, OutResult.Location) > 300 + 6000 * DeltaTime && PlayerCameraManager) PlayerCameraManager->SetGameCameraCutThisFrame();
	Eye = OutResult.Location;
}

// ================================================================== the line to the other computer
void AGlPlayerController::Send(const uint8* Bytes, int32 Size, bool bSafe)
{
	if (Size <= 0 || !Bytes) return;
	if (Size > FGlPieces::MostParcel) { UE_LOG(LogGlacierLine, Error, TEXT("network: a parcel of %d bytes is too big and is not sent"), Size); return; }
	// too long for one call that may get lost: then it has to go the safe way
	if (bSafe || Size > FGlPieces::MostPiece) FGlPieces::Cut(Bytes, Size, Going);
	else { const TArray<uint8> Piece(Bytes, Size); if (HasAuthority()) ClientQuick(Piece); else ServerQuick(Piece); }
}

void AGlPlayerController::Pump()
{
	const int32 Count = FMath::Min(Going.Num(), AtOnce);
	for (int32 I = 0; I < Count; ++I) if (HasAuthority()) ClientSafe(Going[I]); else ServerSafe(Going[I]);
	if (Count > 0) Going.RemoveAt(0, Count);
}

void AGlPlayerController::ServerSafe_Implementation(const TArray<uint8>& Piece) { Take(Piece, true); }
void AGlPlayerController::ServerQuick_Implementation(const TArray<uint8>& Piece) { Take(Piece, false); }
void AGlPlayerController::ClientSafe_Implementation(const TArray<uint8>& Piece) { Take(Piece, true); }
void AGlPlayerController::ClientQuick_Implementation(const TArray<uint8>& Piece) { Take(Piece, false); }

void AGlPlayerController::Take(const TArray<uint8>& Piece, bool bSafe)
{
	UGlPlay* Play = UGlPlay::Get(this);
	const bool bHost = HasAuthority();
	if (!Play || (bHost && Number == 0)) return;
	const int32 Whole = bSafe ? Coming.Join(Piece) : Piece.Num() > 0 && Piece.Num() <= FGlPieces::MostPiece ? 1 : -1;
	if (Whole > 0) Play->Arrived(bHost ? Number : 0, bSafe ? Coming.Joined : Piece);
	else if (Whole < 0) { UE_LOG(LogGlacierLine, Warning, TEXT("network: the other computer sends nonsense, the connection ends")); Drop(); }
}

void AGlPlayerController::Drop()
{
	Going.Reset();
	if (!HasAuthority()) { if (UGlPlay* Play = UGlPlay::Get(this)) Play->GiveUp(TEXT("The connection was broken: the host sends something that this game does not understand.")); }
	else Destroy();                                    // the engine does not delete the player of a guest, it ends his connection (the way of AGameSession::KickPlayer)
}

// ================================================================== the pawn
AGlPawn::AGlPawn()
{
	PrimaryActorTick.bCanEverTick = false;
	RootComponent = CreateDefaultSubobject<USceneComponent>(TEXT("Place"));
	// it stands at the start of the map for ever, and only its own player needs it
	SetReplicateMovement(false);
	bOnlyRelevantToOwner = true;
	SetCanBeDamaged(false);
}

void AGlPawn::CalcCamera(float DeltaTime, FMinimalViewInfo& OutResult)
{
	if (AController* Own = GetController()) Own->CalcCamera(DeltaTime, OutResult); else Super::CalcCamera(DeltaTime, OutResult);
}

// ================================================================== who may come in
AGlGameMode::AGlGameMode()
{
	PlayerControllerClass = AGlPlayerController::StaticClass();
	DefaultPawnClass = AGlPawn::StaticClass();
}

int32 AGlGameMode::FreeNumber(const TArray<int32>& Used)
{
	for (int32 N = 1; N <= MostGuests; ++N) if (!Used.Contains(N)) return N;
	return 0;
}

int32 AGlGameMode::FreeNumber() const
{
	TArray<int32> Used;
	for (FConstPlayerControllerIterator It = GetWorld()->GetPlayerControllerIterator(); It; ++It) if (const AGlPlayerController* C = Cast<AGlPlayerController>(It->Get())) Used.Add(C->Number);
	return FreeNumber(Used);
}

void AGlGameMode::PreLogin(const FString& Options, const FString& Address, const FUniqueNetIdRepl& UniqueId, FString& ErrorMessage)
{
	Super::PreLogin(Options, Address, UniqueId, ErrorMessage);
	if (FreeNumber() == 0) ErrorMessage = Full;       // instead of the words of the engine: the guest reads it
}

void AGlGameMode::PostLogin(APlayerController* NewPlayer)
{
	Super::PostLogin(NewPlayer);
	AGlPlayerController* Guest = Cast<AGlPlayerController>(NewPlayer);
	if (!Guest || Guest->IsLocalController()) return;
	Guest->Number = FreeNumber();
	if (Guest->Number == 0) { Guest->Drop(); return; }   // two came through the door at the same moment
	UE_LOG(LogGlacierLine, Display, TEXT("play: guest %d has come"), Guest->Number);
	if (UGlPlay* Play = UGlPlay::Get(this)) Play->Came(Guest->Number);
}

void AGlGameMode::Logout(AController* Exiting)
{
	if (AGlPlayerController* Guest = Cast<AGlPlayerController>(Exiting); Guest && Guest->Number > 0)
	{
		UE_LOG(LogGlacierLine, Display, TEXT("play: guest %d has gone"), Guest->Number);
		if (UGlPlay* Play = UGlPlay::Get(this)) Play->Gone(Guest->Number);
		Guest->Number = 0;
	}
	Super::Logout(Exiting);
}
