#include "GlTheatre.h"

#include "GlacierLine.h"
#include "GlPerson.h"
#include "GlPlay.h"
#include "Components/AudioComponent.h"
#include "Components/PointLightComponent.h"
#include "Components/PoseableMeshComponent.h"
#include "Components/SceneComponent.h"
#include "Components/SpotLightComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/CollisionProfile.h"
#include "Engine/Scene.h"
#include "Engine/SkeletalMesh.h"
#include "Engine/StaticMesh.h"
#include "HAL/IConsoleManager.h"
#include "HAL/PlatformTime.h"
#include "Kismet/GameplayStatics.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Materials/MaterialInterface.h"
#include "Misc/PackageName.h"
#include "Sound/ReverbEffect.h"
#include "Sound/SoundAttenuation.h"
#include "Sound/SoundWave.h"
#include "UObject/UObjectGlobals.h"
#include "GlCore.h"

namespace
{
	constexpr double Linger = 20;                     // seconds a part is kept, hidden, after its key has left the list
	constexpr double Jump = 800;                      // centimetres in one picture: farther than this nothing drives, it was put somewhere else
	constexpr int32 MaxVoices = 40;                   // sounds at the same time, without those that are just fading away
	constexpr double FadeIn = .1, FadeOut = .25, Follow = .06;      // seconds
	constexpr double Silent = .0008;                  // as loud as this (62 dB below full) nobody hears it any more
	constexpr double SpeedOfSound = 340;

	TAutoConsoleVariable<int32> Living(TEXT("gl.People"), 1, TEXT("People with bones (SK_...) live: 1 yes, 0 no, then the standing figures are drawn. Read when somebody is seen for the first time"));

	TAutoConsoleVariable<int32> OwnBody(TEXT("gl.Body"), 1, TEXT("What one sees of oneself in the first person view: 1 the own body with its hands, without its head; 0 nothing, only the shadow"));

	/// glass that glows while a lamp burns: the material, which bits of gl::Drawn::lamps light it, its parameter, and what that is worth switched off, burning and with the brake lamps on.
	/// Own: what stands in the material itself, so a lamp that has this value anyway needs no material of its own
	struct FLamp { const TCHAR* Look; uint32 Bits; const TCHAR* Number; float Own, Off, On, Brake; };
	const FLamp Lamps[] = {
		{TEXT("MI_cars__lamp_v"), 1, TEXT("Glow"), 1000.f, 0.f, 1000.f, 1000.f},
		{TEXT("MI_cars__tail_v"), 2 | 4, TEXT("p6_Strength"), .6f, .6f, 900.f, 6000.f},
		{TEXT("MI_cars__Tailight"), 2 | 4, TEXT("Glow"), 0.f, 0.f, 900.f, 6000.f},
		{TEXT("MI_cars__amber_v"), 16 | 32, TEXT("p6_Strength"), .25f, .25f, 5000.f, 5000.f},
		{TEXT("MI_loco__bulb"), 1, TEXT("Glow"), 1000.f, 0.f, 1000.f, 1000.f},
		{TEXT("MI_loco__bulb_back"), 0, TEXT("Glow"), 1000.f, 0.f, 0.f, 0.f},          // the headlamps of the end that does not lead
		{TEXT("MI_loco__bulb_desk"), 1, TEXT("Glow"), 1000.f, 0.f, 150.f, 150.f},
		{TEXT("MI_loco__cab_lamp"), 8, TEXT("Glow"), 1000.f, 0.f, 600.f, 600.f},
		{TEXT("MI_loco__tail_lamp_back"), 2, TEXT("Glow"), 0.f, 0.f, 900.f, 900.f},
		{TEXT("MI_coach__led"), 8, TEXT("Glow"), 1000.f, 0.f, 1000.f, 1000.f},
	};

	/// what is drawn for a model of the rules
	struct FBody
	{
		UStaticMesh* Solid = nullptr; UStaticMesh* Glass = nullptr;
		USkeletalMesh* Skin = nullptr;                // somebody with bones: GlPerson moves them, for every movement the same mesh
		float Far = 0;                                // centimetres. Small things are not drawn beyond, 0: always
		TArray<TPair<int32, int32>> Glows;            // number of the material, line in Lamps
	};

	enum class EFace : uint8 { Gone, Seen, Shadow };  // Shadow: only its shadow is seen (the own body in the first person view)

	struct FThing
	{
		std::string Model, Act;
		const FBody* Body = nullptr;
		UMeshComponent* Main = nullptr; UStaticMeshComponent* Glass = nullptr;
		TUniquePtr<FGlPerson> Person;                 // what lives in Main, if Body->Skin
		UPoseableMeshComponent* Twin = nullptr;       // the own body without its head. It hangs on Main; GlPerson says when it is seen
		USceneComponent* Carrier = nullptr;           // the part it hangs on now
		gl::Pose At; double Size = 0;                 // where Main was put last; Size 0: nowhere yet
		uint32 Lit = 0; bool bLit = false;            // lamps that were set last
		TArray<UMaterialInstanceDynamic*> Glow;       // beside Body->Glows; the parts keep them alive
		EFace Face = EFace::Gone;
		uint64 Seen = 0, Stood = 0;                  // the last picture in which it was in the list, and in which it had a place
		double Left = 0;
	};

	struct FGlowing { UPointLightComponent* Part = nullptr; gl::Shining Last; bool bCone = false, bOn = false; uint64 Seen = 0; double Left = 0; };

	struct FNote { USoundWave* Wave = nullptr; double Gain = 1, Length = 0; bool bLoop = false; };

	struct FVoice
	{
		std::string Name; const FNote* Note = nullptr;
		UAudioComponent* Part = nullptr;              // null: not played, because it is too quiet or over
		gl::V3 At; double Way = 0, Slide = 0;         // distance to the ear (m), and how fast it grows (m/s)
		double Want = 0, WantPitch = 1, WantCut = 20000, Volume = 0, Pitch = 1, Cut = 20000, Level = 0, Ends = 0, Look = 0;
		float ToldVolume = -1, ToldPitch = -1, ToldCut = -1;      // what the part knows
		bool bLoop = true, bHead = false, bChosen = false, bNew = true;
		bool bSpeech = false, bWaits = false;         // somebody speaks: ends when the rules no longer name it, and waits while their clock stands still
		bool bMusic = false;                          // music that nobody in the valley plays: it has its own slider, begins at the bar the rules name, and water does not muffle it
		double From = 0;                              // seconds of it that are over already
		uint64 Seen = 0;
	};

	bool Same(const gl::V3& A, const gl::V3& B) { return A.x == B.x && A.y == B.y && A.z == B.z; }
	bool Same(const gl::Pose& A, const gl::Pose& B) { return Same(A.at, B.at) && Same(A.forward, B.forward) && Same(A.left, B.left) && Same(A.up, B.up); }
	bool IsPerson(const std::string& Model) { return Model.compare(0, 7, "people/") == 0; }
	FString Who(const std::string& Model) { return GlCore::Clean(Model.substr(7)); }
	double Soft(double Seconds, double Time) { return 1 - std::exp(-Seconds / Time); }

	/// How loud a sound still is: full inside Near, nothing outside Far. Out of doors the pressure falls with the distance; here a little slower, because no loudspeaker has the range between a horn beside the ear and a
	/// brook on the other side of the valley
	double Fall(double Way, double Near, double Far)
	{
		if (Way <= Near) return 1;
		if (Way >= Far) return 0;
		const double T = (Way - Near) / (Far - Near);
		return std::pow(Near / Way, .8) * (1 - T * T * T * T);
	}

	/// null and no complaint of the engine if the asset is missing. Only while something is dressed for the first time, never in every picture
	template <class T> T* Find(const FString& Path)
	{
		return FPackageName::DoesPackageExist(FPackageName::ObjectPathToPackageName(Path)) ? LoadObject<T>(nullptr, *Path) : nullptr;
	}
}

struct AGlTheatre::FStage
{
	AGlTheatre& Me;
	std::unordered_map<std::string, FBody> Bodies;    // model|movement. The lines never move, so the things may point to them
	std::unordered_map<std::string, FNote> Notes;
	FGlCrowd Crowd;
	std::unordered_map<std::uint64_t, FThing> Things;
	std::unordered_map<std::uint64_t, FGlowing> Lights;
	std::unordered_map<std::uint64_t, FVoice> Voices;
	std::vector<FVoice> Leaving;                      // voices without a key: they fade away
	std::vector<std::pair<double, FVoice*>> Order;    // kept only to save the memory from picture to picture
	std::vector<std::pair<FThing*, const gl::Drawn*>> Late;      // the same; the things of an unordered_map never move
	TArray<UAudioComponent*> Spare;
	gl::View Eye; std::shared_ptr<const gl::Valley> Ground;      // of this picture, for the people
	uint64 Picture = 0;
	int32 RoomKind = -1; float RoomWet = 0; bool bOther = false;      // the reverberation that the engine has been told, and which of its two objects
	double Clock = 0, Time = -1, Stands = 0, Open = 1;      // real seconds; clock of the rules; for how long that has been standing still; 0 the loops are closed, 1 open
	bool bWarm = false;

	explicit FStage(AGlTheatre& Actor) : Me(Actor) {}

	// ------------------------------------------------------------------ what is loaded
	template <class T> T* Keep(T* Asset) { if (Asset) Me.Assets.AddUnique(Asset); return Asset; }

	/// the first one that exists (DESIGN, end of section 8). bQuiet: only looks whether there is something to load beforehand
	const FBody* Body(const std::string& Model, const std::string& Act, bool bQuiet = false)
	{
		const bool bPerson = IsPerson(Model);
		if (bPerson) { const auto Somebody = Bodies.find(Model); if (Somebody != Bodies.end()) return &Somebody->second; }      // has bones: one body for all movements
		const std::string Name = bPerson ? Model + "|" + Act : Model;
		const auto Old = Bodies.find(Name);
		if (Old != Bodies.end()) return &Old->second;
		FBody B;
		if (bPerson)
		{
			if (Living.GetValueOnGameThread() != 0) B.Skin = Keep(Find<USkeletalMesh>(FString::Printf(TEXT("/Game/World/People/SK_%s.SK_%s"), *Who(Model), *Who(Model))));
			if (B.Skin) return &Bodies.emplace(Model, B).first->second;
			B.Solid = Keep(Find<UStaticMesh>(GlCore::Model(Model + "_" + Act)));
		}
		if (!B.Solid) B.Solid = Keep(Find<UStaticMesh>(GlCore::Model(Model)));
		if (!B.Solid)
		{
			if (bQuiet) return nullptr;
			UE_LOG(LogGlacierLine, Warning, TEXT("theatre: no model %s, so nothing is drawn for it"), *GlCore::Text(Name));
		}
		if (B.Solid)
		{
			if (!bPerson) B.Glass = Keep(Find<UStaticMesh>(GlCore::Model(Model + "_glass")));
			// a thing as small as a pixel is not worth the work: a cup is gone after 80 m, a wheel after 500 m, a vehicle never
			const double Radius = B.Solid->GetBounds().SphereRadius;
			if (Radius > 0 && Radius < 130) B.Far = static_cast<float>(Radius * 1500);
			const int32 Count = B.Solid->GetStaticMaterials().Num();
			for (int32 I = 0; I < Count; ++I)
			{
				const UMaterialInterface* Look = B.Solid->GetMaterial(I);
				if (!Look) continue;
				const FString LookName = Look->GetName();
				for (int32 K = 0; K < static_cast<int32>(UE_ARRAY_COUNT(Lamps)); ++K) if (LookName == Lamps[K].Look) B.Glows.Emplace(I, K);
			}
		}
		return &Bodies.emplace(Name, MoveTemp(B)).first->second;
	}

	const FNote* Note(const std::string& Name)
	{
		const auto Old = Notes.find(Name);
		if (Old != Notes.end()) return &Old->second;
		UE_LOG(LogGlacierLine, Error, TEXT("theatre: the sound %s does not stand in sounds.json"), *GlCore::Text(Name));
		FNote N;
		N.Wave = Keep(Find<USoundWave>(GlCore::Sound(Name)));
		if (N.Wave) N.Length = N.Wave->Duration;
		return &Notes.emplace(Name, N).first->second;
	}

	/// loads what is sure to come, so the game does not stop for it later
	void Warm()
	{
		bWarm = true;
		const double T = FPlatformTime::Seconds();
		std::vector<std::uint8_t> File;
		std::string Trouble;
		Crowd.Read();
		int32 Missing = 0;
		gl::Json List;
		if (!GlCore::Read("sounds.json", File)) { UE_LOG(LogGlacierLine, Error, TEXT("theatre: no sounds.json, so the game is silent")); }
		else if (!gl::Json::parse(File, List, Trouble)) { UE_LOG(LogGlacierLine, Error, TEXT("theatre: sounds.json: %s"), *GlCore::Text(Trouble)); }
		for (const gl::Json& One : List["sounds"])
		{
			const std::string Name = One["name"].text();
			FNote N;
			N.Gain = One["gain"].number(1);
			N.bLoop = One["loop"].truth();
			N.Wave = Keep(Find<USoundWave>(GlCore::Sound(Name)));
			if (!N.Wave) { ++Missing; UE_LOG(LogGlacierLine, Error, TEXT("theatre: no sound %s"), *GlCore::Text(Name)); }
			else
			{
				N.Length = N.Wave->Duration;
				N.Wave->bLooping = N.bLoop;
				// a loop that is silent for a while goes on where it is, instead of ending for good
				N.Wave->VirtualizationMode = N.bLoop || Name.compare(0, 6, "voice_") == 0 ? EVirtualizationMode::PlayWhenSilent : EVirtualizationMode::Disabled;
			}
			Notes.emplace(Name, N);
		}
		for (int32 R = 0; R < static_cast<int32>(gl::Play::rides()); ++R)
		{
			const gl::RideSheet& Sheet = gl::Play::sheet(R);
			Body(Sheet.model, "", true);
			if (!Sheet.wheel.empty()) Body(Sheet.wheel, "", true);
		}
		for (const gl::Figure& F : gl::figures()) Body(std::string("people/") + F.who, F.act, true);
		for (const char* Act : {"stand", "walk", "run", "crouch", "sit", "drive"}) Body(gl::player_model(0), Act, true);
		UE_LOG(LogGlacierLine, Display, TEXT("theatre: %d models and %d sounds loaded, %d sounds missing, %.1f s"), static_cast<int32>(Bodies.size()), static_cast<int32>(Notes.size()) - Missing, Missing, FPlatformTime::Seconds() - T);
	}

	// ------------------------------------------------------------------ parts
	void Destroy(UActorComponent* Part)
	{
		if (!Part) return;
		Me.Parts.RemoveSingleSwap(Part);
		if (IsValid(Part)) Part->DestroyComponent();
	}

	/// a new part, hidden and at the place where it will be seen first
	template <class T> T* Make(USceneComponent* On, const FTransform& At)
	{
		T* Part = NewObject<T>(&Me, NAME_None, RF_Transient);
		Me.Parts.Add(Part);
		Part->SetMobility(EComponentMobility::Movable);
		Part->SetupAttachment(On);
		Part->SetRelativeTransform(At);
		return Part;
	}

	template <class T> T* MakeMesh(USceneComponent* On, const FTransform& At)
	{
		T* Part = Make<T>(On, At);
		Part->SetVisibility(false);
		Part->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		Part->SetCollisionProfileName(UCollisionProfile::NoCollision_ProfileName);
		Part->SetGenerateOverlapEvents(false);
		Part->SetCanEverAffectNavigation(false);
		Part->SetReceivesDecals(false);
		return Part;
	}

	/// takes the parts of a thing away. What hangs on it looks for its carrier again
	void Undress(FThing& T)
	{
		if (T.Main) for (auto& Other : Things) if (Other.second.Carrier == T.Main) Other.second.Carrier = nullptr;
		T.Person.Reset();
		Destroy(T.Glass);
		Destroy(T.Twin);
		Destroy(T.Main);
		T.Main = nullptr; T.Glass = nullptr; T.Twin = nullptr; T.Carrier = nullptr;
		T.Glow.Reset();
		T.Size = 0; T.Face = EFace::Gone; T.bLit = false;
	}

	void Dress(FThing& T, const gl::Drawn& D)
	{
		T.Model = D.model;
		T.Act = D.act;
		const FBody* New = Body(D.model, D.act);
		if (New == T.Body && T.Main) return;
		const FBody* Old = T.Body;
		T.Body = New;
		if (T.Main && (!Old || Old->Skin || New->Skin || !New->Solid)) Undress(T);
		if (!New->Skin && !New->Solid) return;
		const FTransform At = GlCore::Transform(D.at, D.size);
		if (New->Skin)
		{
			UPoseableMeshComponent* Part = MakeMesh<UPoseableMeshComponent>(Me.RootComponent, At);
			Part->SetSkinnedAssetAndUpdate(New->Skin);
			Part->RegisterComponent();
			T.Main = Part;
			T.Person = MakeUnique<FGlPerson>(Crowd, Who(D.model), *Part, D.key);
			return;
		}
		UStaticMeshComponent* Part = static_cast<UStaticMeshComponent*>(T.Main);
		if (Part)
		{
			if (T.Glow.Num() > 0) { for (const TPair<int32, int32>& G : Old->Glows) Part->SetMaterial(G.Key, nullptr); T.Glow.Reset(); }
			Part->SetStaticMesh(New->Solid);
		}
		else
		{
			Part = MakeMesh<UStaticMeshComponent>(Me.RootComponent, At);
			Part->SetEvaluateWorldPositionOffset(false);      // no wind in here
			Part->SetStaticMesh(New->Solid);
			T.Main = Part;
		}
		Part->SetCullDistance(New->Far);
		if (!Part->IsRegistered()) Part->RegisterComponent();
		T.bLit = false;
		if (T.Glass && !New->Glass) { Destroy(T.Glass); T.Glass = nullptr; }
		if (!New->Glass) return;
		if (!T.Glass)
		{
			T.Glass = MakeMesh<UStaticMeshComponent>(T.Main, FTransform::Identity);
			T.Glass->SetEvaluateWorldPositionOffset(false);
			T.Glass->SetVisibility(T.Face == EFace::Seen);
		}
		T.Glass->SetStaticMesh(New->Glass);
		T.Glass->SetCullDistance(New->Far);
		if (!T.Glass->IsRegistered()) T.Glass->RegisterComponent();
	}

	void Face(FThing& T, EFace Now)
	{
		if (T.Face == Now || !T.Main) return;
		T.Face = Now;
		if (T.Twin && Now != EFace::Shadow) T.Twin->SetVisibility(false);
		for (UPrimitiveComponent* Part : {static_cast<UPrimitiveComponent*>(T.Main), static_cast<UPrimitiveComponent*>(T.Glass)})
		{
			if (!Part) continue;
			Part->SetCastHiddenShadow(Now == EFace::Shadow);
			Part->SetAffectIndirectLightingWhileHidden(Now == EFace::Shadow);      // a window pane or the lake shows the whole person, with the head
			Part->SetVisibility(Now == EFace::Seen);
		}
		// Nanite is not sure to draw the shadow of something hidden, the usual way with the simple copy of the mesh is
		if (T.Body && T.Body->Solid) static_cast<UStaticMeshComponent*>(T.Main)->SetForceDisableNanite(Now == EFace::Shadow);
	}

	/// stands or moves freely
	void Place(FThing& T, const gl::Drawn& D)
	{
		const bool bWas = T.Carrier != nullptr, bNew = T.Size == 0 || T.Face == EFace::Gone;
		if (bWas)
		{
			T.Main->AttachToComponent(Me.RootComponent, FAttachmentTransformRules::KeepWorldTransform);
			T.Carrier = nullptr;
		}
		if (!bWas && !bNew && T.Size == D.size && Same(T.At, D.at)) return;
		const FTransform At = GlCore::Transform(D.at, D.size);
		const bool bJump = bNew || FVector::DistSquared(T.Main->GetComponentLocation(), At.GetLocation()) > Jump * Jump;
		T.Main->SetWorldTransform(At, false, nullptr, bJump ? ETeleportType::TeleportPhysics : ETeleportType::None);
		T.At = D.at;
		T.Size = D.size;
	}

	/// hangs on another thing. False: that is not there yet
	bool Hang(FThing& T, const gl::Drawn& D)
	{
		const auto It = Things.find(D.on);
		USceneComponent* On = It != Things.end() && It->second.Stood == Picture && &It->second != &T ? It->second.Main : nullptr;
		if (!On) return false;
		if (T.Carrier == On && T.Size == D.size && Same(T.At, D.at)) return true;
		if (T.Carrier != On) T.Main->AttachToComponent(On, FAttachmentTransformRules::KeepRelativeTransform);
		T.Main->SetRelativeTransform(GlCore::Transform(D.at, D.size), false, nullptr, ETeleportType::TeleportPhysics);
		T.Carrier = On;
		T.At = D.at;
		T.Size = D.size;
		return true;
	}

	void Light(FThing& T, uint32 Bits)
	{
		if (T.bLit && T.Lit == Bits) return;
		const bool bEver = Bits != 0 || T.Lit != 0;
		T.bLit = true;
		T.Lit = Bits;
		// for every material that wants to know: numbers 1 to 6 are front, rear, brake, inside, left, right, each 0 or 1
		if (bEver) for (int32 I = 0; I < 6; ++I) T.Main->SetCustomPrimitiveDataFloat(I + 1, (Bits >> I) & 1 ? 1.f : 0.f);
		const TArray<TPair<int32, int32>>& Glows = T.Body->Glows;
		if (T.Glow.Num() != Glows.Num()) T.Glow.Init(nullptr, Glows.Num());
		for (int32 I = 0; I < Glows.Num(); ++I)
		{
			const FLamp& L = Lamps[Glows[I].Value];
			const float Worth = !(Bits & L.Bits) ? L.Off : Bits & L.Bits & 4 ? L.Brake : L.On;
			if (!T.Glow[I] && Worth == L.Own) continue;
			if (!T.Glow[I]) T.Glow[I] = T.Main->CreateDynamicMaterialInstance(Glows[I].Key);
			if (T.Glow[I]) T.Glow[I]->SetScalarParameterValue(FName(L.Number), Worth);
		}
	}

	void Finish(FThing& T, const gl::Drawn& D, double Seconds)
	{
		T.Stood = Picture;
		Light(T, D.lamps);
		if (T.Person && D.own && !T.Twin && OwnBody.GetValueOnGameThread() != 0)
		{
			// its shadow, and what is seen of it in glass and water, is that of Main, which stands at the same place unseen
			T.Twin = MakeMesh<UPoseableMeshComponent>(T.Main, FTransform::Identity);
			T.Twin->SetCastShadow(false);
			T.Twin->SetVisibleInRayTracing(false);
			T.Twin->SetSkinnedAssetAndUpdate(T.Body->Skin);
			T.Twin->RegisterComponent();
			T.Person->Mirror(T.Twin);
		}
		else if (T.Twin && OwnBody.GetValueOnGameThread() == 0)
		{
			T.Person->Mirror(nullptr);
			Destroy(T.Twin);
			T.Twin = nullptr;
		}
		if (T.Person) T.Person->Show(D, Eye, Ground.get(), Stands > .1 ? 0 : Seconds);      // the clock of the rules stands still: a lone player reads the menu, and nobody breathes
		Face(T, D.own && IsPerson(D.model) ? EFace::Shadow : EFace::Seen);
	}

	void Move(const std::vector<gl::Drawn>& List, double Seconds)
	{
		std::vector<const gl::Drawn*> Riding;          // a telephone at the ear, a cup at the mouth, the ball under the arm: placed again when the bones have moved
		for (const gl::Drawn& D : List) if (D.whose != 0) Riding.push_back(&D);
		// first all that moves by itself, then what hangs on it: a carrier may stand behind its load in the list
		for (const bool bHanging : {false, true}) for (const gl::Drawn& D : List)
		{
			if ((D.on != 0) != bHanging || D.model.empty()) continue;
			FThing& T = Things[D.key];
			if (T.Seen == Picture) continue;          // the same key twice: the first one counts
			T.Seen = Picture;
			T.Left = 0;
			if (!T.Body || T.Model != D.model || T.Act != D.act) Dress(T, D);
			if (!T.Main) continue;
			if (!bHanging) Place(T, D);
			else if (!Hang(T, D)) { Late.emplace_back(&T, &D); continue; }
			Finish(T, D, Seconds);
		}
		// what hangs on something that hangs itself and came later in the list
		for (std::size_t Before = Late.size() + 1; !Late.empty() && Late.size() < Before;)
		{
			Before = Late.size();
			for (std::size_t I = 0; I < Late.size();)
			{
				FThing& T = *Late[I].first;
				const gl::Drawn& D = *Late[I].second;
				if (!Hang(T, D)) { ++I; continue; }
				Finish(T, D, Seconds);
				Late.erase(Late.begin() + static_cast<std::ptrdiff_t>(I));
			}
		}
		for (const gl::Drawn* D : Riding)
		{
			const auto Item = Things.find(D->key), Who = Things.find(D->whose);
			if (Item == Things.end() || Who == Things.end() || !Item->second.Main || !Who->second.Person || Item->second.Stood != Picture || Who->second.Stood != Picture) continue;
			const auto Holder = std::find_if(List.begin(), List.end(), [&](const gl::Drawn& P) { return P.key == D->whose; });
			if (Holder == List.end()) continue;
			gl::Drawn Moved = *D;
			Moved.at = Who->second.Person->Held(*D, *Holder);
			if (D->on == 0) Place(Item->second, Moved); else Hang(Item->second, Moved);
		}
		for (auto& One : Late) Face(*One.first, EFace::Gone);      // no carrier: tried again in the next picture
		Late.clear();
		for (auto It = Things.begin(); It != Things.end();)
		{
			FThing& T = It->second;
			if (T.Seen == Picture) { ++It; continue; }
			Face(T, EFace::Gone);
			T.Left += Seconds;
			if (T.Left < Linger) { ++It; continue; }
			Undress(T);
			It = Things.erase(It);
		}
	}

	// ------------------------------------------------------------------ lamps
	void Shine(const std::vector<gl::Shining>& List, double Seconds)
	{
		for (const gl::Shining& L : List)
		{
			FGlowing& G = Lights[L.key];
			if (G.Seen == Picture) continue;
			const bool bCone = L.outer > 0;
			if (G.Part && G.bCone != bCone) { Destroy(G.Part); G = FGlowing(); }
			G.Seen = Picture;
			G.Left = 0;
			const FVector At = GlCore::Place(L.at);
			const FRotator To = bCone ? GlCore::Way(L.to).Rotation() : FRotator::ZeroRotator;
			const bool bNew = G.Part == nullptr;
			if (bNew)
			{
				G.bCone = bCone;
				if (bCone) G.Part = Make<USpotLightComponent>(Me.RootComponent, FTransform(To, At)); else G.Part = Make<UPointLightComponent>(Me.RootComponent, FTransform(To, At));
				G.Part->SetIntensityUnits(ELightUnits::Lumens);
			}
			const gl::Shining& O = G.Last;
			if (bNew || O.lumen != L.lumen) G.Part->SetIntensity(static_cast<float>(L.lumen));
			if (bNew || O.r != L.r || O.g != L.g || O.b != L.b) G.Part->SetLightColor(FLinearColor(static_cast<float>(L.r), static_cast<float>(L.g), static_cast<float>(L.b)));
			if (bNew || O.reach != L.reach)
			{
				G.Part->SetAttenuationRadius(static_cast<float>(100 * L.reach));
				G.Part->SetVolumetricScatteringIntensity(L.reach > 15 ? 1.f : 0.f);      // a lamp in a room or a coach: there is no fog in there
			}
			if (bNew || O.size != L.size) G.Part->SetSourceRadius(static_cast<float>(100 * L.size));
			if (bNew || O.shadow != L.shadow) G.Part->SetCastShadows(L.shadow);
			if (bCone && (bNew || O.inner != L.inner || O.outer != L.outer))
			{
				USpotLightComponent* Spot = static_cast<USpotLightComponent*>(G.Part);
				const float Outer = static_cast<float>(FMath::Clamp(FMath::RadiansToDegrees(L.outer), 1., 85.));
				Spot->SetOuterConeAngle(Outer);
				Spot->SetInnerConeAngle(FMath::Min(static_cast<float>(FMath::RadiansToDegrees(L.inner)), Outer));
			}
			if (bNew) G.Part->RegisterComponent();
			else if (!Same(O.at, L.at) || !Same(O.to, L.to)) G.Part->SetWorldLocationAndRotation(At, To);
			if (!G.bOn) { G.Part->SetVisibility(true); G.bOn = true; }
			G.Last = L;
		}
		for (auto It = Lights.begin(); It != Lights.end();)
		{
			FGlowing& G = It->second;
			if (G.Seen == Picture) { ++It; continue; }
			if (G.bOn) { G.Part->SetVisibility(false); G.bOn = false; }
			G.Left += Seconds;
			if (G.Left < Linger) { ++It; continue; }
			Destroy(G.Part);
			It = Lights.erase(It);
		}
	}

	// ------------------------------------------------------------------ sounds
	UAudioComponent* Take(bool bHead, const gl::V3& At)
	{
		UAudioComponent* Part;
		if (Spare.Num() > 0) { Part = Spare.Last(); Spare.RemoveAt(Spare.Num() - 1); }
		else
		{
			Part = Make<UAudioComponent>(Me.RootComponent, FTransform::Identity);
			Part->bAutoActivate = false;
			Part->bAutoDestroy = false;
			Part->bStopWhenOwnerDestroyed = true;
			Part->SetLowPassFilterEnabled(true);
			Part->RegisterComponent();
		}
		Part->bAllowSpatialization = !bHead;
		Part->AttenuationSettings = bHead ? nullptr : Me.Hearing.Get();
		Part->SetWorldLocation(bHead ? FVector::ZeroVector : GlCore::Place(At));
		return Part;
	}

	void Give(UAudioComponent* Part)
	{
		if (!Part) return;
		Part->SetPaused(false);                       // a voice may have been waiting
		Part->Stop();
		Spare.Add(Part);
	}

	/// where a loop begins: somewhere, so two brooks or two cars do not sound like one, but music at its bar
	static float Begins(const FVoice& V)
	{
		const double Length = V.Note->Length;
		if (Length <= .5) return 0.f;
		return static_cast<float>(V.bMusic ? FMath::Fmod(FMath::Max(V.From, 0.), Length) : FMath::FRandRange(0., Length - .2));
	}

	/// volume, pitch and colour, if somebody could hear the difference
	void Tell(FVoice& V, double Loud)
	{
		const float Volume = static_cast<float>(V.Volume * V.Level * Loud), Pitch = static_cast<float>(FMath::Clamp(V.Pitch, .1, 4.)), Cut = static_cast<float>(V.Cut);
		if (FMath::Abs(Volume - V.ToldVolume) > .004f * V.ToldVolume + 1.e-5f || V.ToldVolume < 0) { V.Part->SetVolumeMultiplier(Volume); V.ToldVolume = Volume; }
		if (FMath::Abs(Pitch - V.ToldPitch) > .001f) { V.Part->SetPitchMultiplier(Pitch); V.ToldPitch = Pitch; }
		if (FMath::Abs(Cut - V.ToldCut) > .02f * V.ToldCut) { V.Part->SetLowPassFilterFrequency(Cut); V.ToldCut = Cut; }
	}

	void Start(FVoice& V, double Loud)
	{
		V.Part = Take(V.bHead, V.At);
		V.Volume = V.Want; V.Pitch = V.WantPitch; V.Cut = V.WantCut;
		V.Level = V.bLoop ? .02 : 1;                  // not from 0: the engine may drop a sound that begins silently
		const double From = V.bSpeech ? FMath::Clamp(V.From, 0., FMath::Max(V.Note->Length - .05, 0.)) : 0;
		V.Ends = Clock + (V.Note->Length - From) / FMath::Max(V.Pitch, .1) + .3;
		V.Look = Clock + 1;
		V.ToldVolume = V.ToldPitch = V.ToldCut = -1;
		V.Part->SetSound(V.Note->Wave);
		Tell(V, Loud);
		V.Part->Play(V.bLoop ? Begins(V) : From < .12 ? 0.f : static_cast<float>(From));      // the first picture of a line comes a moment after its beginning: nothing of the first word may be lost
	}

	/// the voice loses its part, which fades away for itself
	void Release(FVoice& V)
	{
		if (!V.Part) return;
		Leaving.push_back(V);
		V.Part = nullptr;
	}

	/// the reverberation of the place: the rules say which of the rooms it is and how much of it is mixed in; the engine blends from one to the next within a second
	void Ring(const gl::Room& Room)
	{
		const auto& List = gl::rooms::echoes();
		if (Me.Echoes.Num() == 0)
			for (const gl::rooms::Echo& E : List)
				for (int32 Twice = 0; Twice < 2; ++Twice)
				{
					UReverbEffect* Effect = NewObject<UReverbEffect>(&Me, NAME_None, RF_Transient);
					Effect->Gain = static_cast<float>(E.gain);
					Effect->GainHF = static_cast<float>(E.hf);
					Effect->ReflectionsGain = static_cast<float>(E.reflect);
					Effect->ReflectionsDelay = static_cast<float>(E.reflect_delay);
					Effect->LateGain = static_cast<float>(E.late);
					Effect->LateDelay = static_cast<float>(E.late_delay);
					Effect->DecayTime = static_cast<float>(E.decay);
					Effect->DecayHFRatio = static_cast<float>(E.decay_hf);
					Effect->Density = static_cast<float>(E.density);
					Effect->Diffusion = static_cast<float>(E.diffusion);
					Me.Echoes.Add(Effect);
				}
		const int32 Kind = FMath::Clamp(static_cast<int32>(Room.kind), 0, static_cast<int32>(List.size()) - 1);
		const float Wet = Kind == 0 ? 0.f : static_cast<float>(FMath::Clamp(Room.wet, 0., 1.));
		if (Kind == RoomKind && FMath::Abs(Wet - RoomWet) < .1f) return;
		RoomKind = Kind; RoomWet = Wet; bOther = !bOther;
		UGameplayStatics::ActivateReverbEffect(&Me, Me.Echoes[Kind * 2 + (bOther ? 1 : 0)].Get(), TEXT("GlacierLineRoom"), 10.f, Wet, 1.f);
	}

	void Sing(const gl::Show& Now, double Seconds)
	{
		const UGlPlay* Play = UGlPlay::Get(&Me);
		const bool bStill = Stands > .25 || (Stands > 0 && Play && Play->IsPaused());
		Open = gl::towards(Open, bStill ? 0 : 1, Seconds / FadeOut);
		const double Volume = FMath::Clamp(FGlChoices::Get().Volume, 0., 2.), Music = FMath::Clamp(FGlChoices::Get().Music, 0., 1.), Loud = Volume * Open;
		const bool bWater = Now.view.under_water;

		Order.clear();
		for (const gl::Heard& H : Now.sounds)
		{
			FVoice& V = Voices[H.key];
			if (V.Seen == Picture) continue;
			const bool bFirst = V.bNew;
			V.Seen = Picture;
			V.bNew = false;
			V.bChosen = false;
			if (V.Name != H.sound || V.bHead != H.head)
			{
				Release(V);                           // the car has left the asphalt: another sound under the same key
				V.Name = H.sound; V.Note = Note(H.sound); V.bHead = H.head; V.bLoop = H.loop; V.bSpeech = H.stops;
				V.bMusic = H.head && H.sound.compare(0, 6, "music_") == 0;
			}
			const double Way = H.head ? 0 : gl::length(H.at - Now.view.at);
			if (!H.head)
			{
				if (V.Part && !Same(V.At, H.at)) V.Part->SetWorldLocation(GlCore::Place(H.at));
				V.At = H.at;
				// pitch of what comes nearer or goes away. A faster change than 70 m/s is a jump of the eye or of the thing
				const double Speed = bFirst || Seconds <= 0 ? 0 : (Way - V.Way) / Seconds;
				if (std::abs(Speed) < 70 && H.loop) V.Slide += (Speed - V.Slide) * Soft(Seconds, .12);
				V.Way = Way;
			}
			V.Want = V.Note->Gain * H.volume * (H.head ? 1 : Fall(Way, H.near, H.far)) * (V.bMusic ? Music : bWater ? .5 : 1);
			V.WantPitch = H.pitch * SpeedOfSound / (SpeedOfSound + V.Slide);
			// the air swallows the high notes first: 10 kHz are left at 180 m, 3 kHz at 1 km
			V.WantCut = V.bMusic ? 20000. : FMath::Min(H.head ? 20000. : 20000 / (1 + Way / 180), bWater ? 600. : 20000.);
			// behind a wall only the low notes are left (gl_room.h has already made it quieter)
			if (H.behind > 0 && !H.head) V.WantCut = FMath::Min(V.WantCut, 20000. * std::pow(.065, H.behind));
			if (!V.Note->Wave) continue;
			if (V.bLoop && V.bMusic) { V.From = H.from; if (V.Want > (V.Part ? .5 * Silent : Silent)) Order.emplace_back(1e3, &V); }
			else if (V.bLoop) { if (V.Want > (V.Part ? .5 * Silent : Silent)) Order.emplace_back(V.Part ? V.Want * 1.3 : V.Want, &V); }      // who sings already has a small advantage, otherwise two equal ones would take turns
			else if (V.Part) Order.emplace_back(1e3, &V);
			else if (V.bSpeech) { V.From = H.from; if (!bStill && V.Want > Silent && H.from < V.Note->Length - .1) Order.emplace_back(V.Want * 50, &V); }      // also when one comes near in the middle of a sentence
			else if (bFirst && V.Want > Silent) Order.emplace_back(V.Want * 1.5, &V);
		}
		if (Order.size() > static_cast<std::size_t>(MaxVoices))
		{
			std::nth_element(Order.begin(), Order.begin() + MaxVoices, Order.end(), [](const auto& A, const auto& B) { return A.first > B.first; });
			Order.resize(static_cast<std::size_t>(MaxVoices));
		}
		for (auto& One : Order) { One.second->bChosen = true; if (!One.second->Part) Start(*One.second, One.second->bLoop ? Loud : Volume); }

		for (auto It = Voices.begin(); It != Voices.end();)
		{
			FVoice& V = It->second;
			const bool bGone = V.Seen != Picture;
			if (V.bLoop ? bGone || !V.bChosen : V.bSpeech && bGone) Release(V);
			if (V.bSpeech && V.Part)
			{
				if (V.bWaits != bStill) { V.bWaits = bStill; V.Part->SetPaused(bStill); }
				if (bStill) V.Ends += Seconds;
			}
			if (!V.bLoop && V.Part && Clock > V.Ends) { Give(V.Part); V.Part = nullptr; }
			if (bGone && !V.Part) { It = Voices.erase(It); continue; }
			if (V.Part)
			{
				const double K = Soft(Seconds, Follow);
				V.Volume += (V.Want - V.Volume) * K;
				V.Pitch += (V.WantPitch - V.Pitch) * K;
				V.Cut += (V.WantCut - V.Cut) * K;
				V.Level = FMath::Min(V.Level + Seconds / FadeIn, 1.);
				Tell(V, V.bLoop ? Loud : Volume);
				// the engine may have taken the voice away because it needed it elsewhere
				if (V.bLoop && Clock > V.Look) { V.Look = Clock + 1; if (Loud > 0 && !V.Part->IsPlaying()) V.Part->Play(Begins(V)); }
			}
			++It;
		}
		for (std::size_t I = 0; I < Leaving.size();)
		{
			FVoice& V = Leaving[I];
			V.Level -= Seconds / FadeOut;
			if (V.Level > 0) { Tell(V, Loud); ++I; continue; }
			Give(V.Part);
			V = Leaving.back();
			Leaving.pop_back();
		}
	}
};

AGlTheatre::AGlTheatre()
{
	PrimaryActorTick.bCanEverTick = false;            // UGlPlay calls Show() when the rules have made their step
	RootComponent = CreateDefaultSubobject<USceneComponent>(TEXT("Root"));
	RootComponent->SetMobility(EComponentMobility::Movable);
}

void AGlTheatre::Show(const gl::Show& Now, float Seconds)
{
	if (!Stage) Stage = MakeShared<FStage>(*this);
	if (!Hearing)
	{
		// How loud a sound is at a distance is reckoned in Fall(), because the same number decides which voices are heard at all. So the engine only has to say where it comes from.
		// The large sphere is for the places where the engine leaves sounds out that seem too far away
		Hearing = NewObject<USoundAttenuation>(this, NAME_None, RF_Transient);
		FSoundAttenuationSettings& S = Hearing->Attenuation;
		S.bAttenuate = false;
		S.bSpatialize = true;
		S.bAttenuateWithLPF = false;
		S.AttenuationShapeExtents = FVector(2.e6, 0, 0);
		S.FalloffDistance = 2.e6f;
		// nearer than an arm a sound is all around: otherwise the own engine would jump from ear to ear with every turn of the head
		S.NonSpatializedRadiusStart = 250.f;
		S.NonSpatializedRadiusEnd = 60.f;
		// everything that has a place sounds back from the walls; music and what is in the head has no settings and stays dry. How much: Ring()
		S.bEnableReverbSend = true;
		S.ReverbSendMethod = EReverbSendMethod::Manual;
		S.ManualReverbSendLevel = 1.f;
	}
	FStage& S = *Stage;
	if (!S.bWarm) S.Warm();
	const double Step = FMath::Clamp(static_cast<double>(Seconds), 0., .5);
	++S.Picture;
	S.Clock += Step;
	// nobody touches the world while a lone player reads the menu: its clock stands still. With friends it goes on, and so do people and sounds
	S.Stands = Now.time != S.Time ? 0 : S.Stands + Step;
	S.Time = Now.time;
	const UGlPlay* Play = UGlPlay::Get(this);
	S.Eye = Now.view;
	S.Ground = Play ? Play->Valley() : nullptr;
	S.Move(Now.things, Step);
	S.Shine(Now.lights, Step);
	S.Sing(Now, Step);
	S.Ring(Now.room);
}

void AGlTheatre::Clear()
{
	if (Stage)
	{
		FStage& S = *Stage;
		for (auto& One : S.Voices) S.Give(One.second.Part);
		for (FVoice& One : S.Leaving) S.Give(One.Part);
		S.Voices.clear();
		S.Leaving.clear();
		S.Order.clear();
		S.Spare.Reset();
		S.Things.clear();
		S.Lights.clear();
		S.Time = -1; S.Stands = 0; S.Open = 1;
		if (S.RoomKind >= 0) UGameplayStatics::DeactivateReverbEffect(this, TEXT("GlacierLineRoom"));
		S.RoomKind = -1;
	}
	for (UActorComponent* Part : TArray<TObjectPtr<UActorComponent>>(Parts)) if (IsValid(Part)) Part->DestroyComponent();
	Parts.Reset();
}

void AGlTheatre::EndPlay(const EEndPlayReason::Type Reason)
{
	Clear();
	Stage.Reset();
	Assets.Reset();
	Super::EndPlay(Reason);
}
