#include "GlWorld.h"

#include "Components/InstancedStaticMeshComponent.h"
#include "Components/PointLightComponent.h"
#include "Components/SceneComponent.h"
#include "Components/SpotLightComponent.h"
#include "Components/StaticMeshComponent.h"
#include "CoreGlobals.h"
#include "Engine/CollisionProfile.h"
#include "Engine/EngineTypes.h"
#include "Engine/Scene.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "GlacierLine.h"
#include "HAL/FileManager.h"
#include "HAL/IConsoleManager.h"
#include "HAL/PlatformTime.h"
#include "Misc/App.h"
#include "Misc/CoreMisc.h"
#include "Misc/Paths.h"
#include "SceneTypes.h"
#include "Tasks/Task.h"
#include "UObject/Package.h"
#include "UObject/UObjectGlobals.h"
#include "UObject/UnrealType.h"
#include "GlCore.h"

#include <atomic>

namespace
{
	// ------------------------------------------------------------------ what may have to be changed on the PC
	/// Trees in the world of the rays (light that bounces, reflections, shadows of lamps). Without them a wood is as bright inside as a meadow, with them every ray costs more
	TAutoConsoleVariable<int32> TreeWind(TEXT("gl.World.TreeWind"), 1, TEXT("Trees and bushes move in the wind: 1 yes, 0 no. Read when the valley is built"));
	TAutoConsoleVariable<int32> TreeRays(TEXT("gl.World.TreeRays"), 1, TEXT("Trees and young birches are met by rays: 1 yes, 0 no. Read when the valley is built"));

	const gl::V3 Start(-172, 2746, 5);                        // here the open valley begins (metres): what is near comes first
	constexpr double GameTime = .03, EditorTime = .004;       // seconds for new parts in one picture, only while the valley is built. In the game nothing but the loading picture is on the screen then, so 25 pictures a second are enough; the editor has to go on moving
	constexpr int32 MostOnTheWay = 64;                        // models that are asked for at the same time. More only makes it slower to stop
	constexpr double NearBy = 100000;                         // centimetres from the start: these models are loaded before everything else that the engine wants
	constexpr double Everywhere = 50000;                      // metres: a longer way than from one end of the valley to the other. A limit beyond that is none

	constexpr int32 MostLamps = 60;                           // burn at the same time
	constexpr double LampTime = .8;                           // seconds from off to on
	constexpr double LampRim = .2;                            // the last part of the way to the first lamp that stays dark: there they get weaker, so none of them jumps

	/// Edge of the squares (metres) into which the copies of a model are cut. Reasons for small ones: the renderer keeps places as single numbers seen from the part, rays leave out whole parts that are far away,
	/// glass is sorted by the middle of its part. Reason for big ones: every part costs a little in every picture. The engine looks at each copy on its own anyway
	double SquareOf(gl::What What, std::uint8_t Kind)
	{
		if (Kind != 0) return 64;
		switch (What)
		{
		case gl::What::FarWood: return 4096;
		case gl::What::Wood: return 2048;
		default: return 512;
		}
	}

	/// Which parts do rays meet? What is big and near the player: ground, rock, roads, walls, bridges, tunnels, houses, trees. Not: far mountains and pieces of forest (no way of the player comes near them),
	/// ballast, stones and bushes (tens of thousands of small things on a ground that is met anyway), glass (would be a wall), water (its waves are made by the material, the rays would see a flat board)
	enum class ERays : uint8 { No, Yes, Tree };
	ERays RaysOf(const gl::WorldModel& M)
	{
		if (M.kind != 0) return ERays::No;
		switch (M.what)
		{
		case gl::What::FarLand: case gl::What::Wood: case gl::What::FarWood: case gl::What::Stone: return ERays::No;
		case gl::What::Tree: return ERays::Tree;
		case gl::What::Bush: return M.name.rfind("plants_br", 0) == 0 ? ERays::Tree : ERays::No;      // young birches, up to 11 m high
		case gl::What::Track: return M.name.rfind("ballast", 0) == 0 ? ERays::No : ERays::Yes;
		default: return ERays::Yes;
		}
	}

	/// how much the lamps of the evening burn. They are fully on where the rules call it dark (gl::Weather::dark)
	double DarkOf(const gl::Air& Air) { return FMath::Max(gl::soft(.75, .35, gl::Weather::daylight(Air.clock)), gl::soft(.45, .6, Air.storm)); }

	bool CanShow() { return FApp::CanEverRender() && !IsRunningCommandlet(); }
}

/// everything a worker thread can do beforehand: which mesh, where, how
struct AGlWorld::FPlan
{
	struct FPart
	{
		int32 Mesh = 0;
		gl::What What = gl::What::Land;
		std::uint8_t Kind = 0;
		ERays Rays = ERays::No;
		bool bShadow = true;
		double Far = 0, Radius = 0, Spread = 0;               // centimetres. Radius: of the biggest copy; Spread: from Middle to the farthest copy
		double Distance = 0;                                  // from the start to the nearest edge
		FVector Middle = FVector::ZeroVector;
		TArray<FTransform> Place;                             // seen from Middle. One copy: its place in the world
	};
	struct FMesh
	{
		FString Package, Name;
		int32 Copies = 0;
		double Distance = 1e30;
		bool bFile = true;                                    // in the editor: its file exists
		TArray<int32> Parts;                                  // near ones first
	};
	TArray<FPart> Parts;
	TArray<FMesh> Meshes;
	TArray<int32> Order;                                      // of the meshes, near ones first
	std::vector<gl::WorldLamp> Lamps;
	int32 Copies = 0;
	FString Error;
	double Seconds = 0;
	std::atomic<bool> bStop{ false };

	void Add(const gl::WorldModel& Model, int32 Mesh, const gl::WorldGroup& Group, const std::vector<std::uint32_t>& Which);
	void Make(const FString& Content);
};

void AGlWorld::FPlan::Add(const gl::WorldModel& Model, int32 Mesh, const gl::WorldGroup& Group, const std::vector<std::uint32_t>& Which)
{
	FPart& P = Parts.AddDefaulted_GetRef();
	P.Mesh = Mesh; P.What = Model.what; P.Kind = Model.kind; P.Rays = RaysOf(Model); P.bShadow = Model.shadow; P.Far = Model.far < Everywhere ? Model.far * 100. : 0.;
	P.Place.Reserve(static_cast<int32>(Which.size()));
	double Size = 0, Nearest = 1e30; FBox Box(ForceInit); const FVector From = GlCore::Place(Start);
	for (const std::uint32_t I : Which)
	{
		const FTransform& T = P.Place.Emplace_GetRef(GlCore::Matrix(Group.m.data() + static_cast<std::size_t>(I) * 12, Model.at));
		const double S = T.GetScale3D().GetAbsMax(); const FVector At = T.GetTranslation();
		Box += At; Size = FMath::Max(Size, S); Nearest = FMath::Min(Nearest, FVector::Dist(At, From) - S * Model.radius * 100.);
	}
	P.Radius = Size * Model.radius * 100.; P.Distance = FMath::Max(0., Nearest);
	if (P.Place.Num() > 1)
	{
		// whole metres: then the part itself stands exactly where it should
		const FVector C = Box.GetCenter(); P.Middle = FVector(FMath::RoundToDouble(C.X / 100.) * 100., FMath::RoundToDouble(C.Y / 100.) * 100., FMath::RoundToDouble(C.Z / 100.) * 100.);
		for (FTransform& T : P.Place) { const FVector Off = T.GetTranslation() - P.Middle; T.SetTranslation(Off); P.Spread = FMath::Max(P.Spread, Off.Size()); }
	}
	FMesh& M = Meshes[Mesh]; M.Parts.Add(Parts.Num() - 1); M.Copies += P.Place.Num(); M.Distance = FMath::Min(M.Distance, P.Distance); Copies += P.Place.Num();
}

void AGlWorld::FPlan::Make(const FString& Content)
{
	const double T = FPlatformTime::Seconds();
	gl::WorldList List;
	{
		std::vector<std::uint8_t> Bytes;
		if (!GlCore::Read("world.bin", Bytes)) { Error = TEXT("there is no file world.bin"); return; }
		if (bStop) return;
		if (!List.read(Bytes)) { Error = TEXT("the file world.bin is broken"); return; }
	}
	std::unordered_map<std::string, int32> Known; std::vector<int32> MeshOf;      // the same mesh can belong to two models of the list (forest near and far)
	for (const gl::WorldModel& M : List.models)
	{
		const auto New = Known.emplace(M.name, Meshes.Num()); MeshOf.push_back(New.first->second); if (!New.second) continue;
		FMesh& Mesh = Meshes.AddDefaulted_GetRef(); const FString Path = GlCore::Model(M.name); int32 Dot = INDEX_NONE;
		Mesh.Package = Path.FindLastChar(TEXT('.'), Dot) ? Path.Left(Dot) : Path; Mesh.Name = Path.Mid(Dot + 1);
#if WITH_EDITOR
		// before the models have been imported the loader would write a warning for every single one
		Mesh.bFile = IFileManager::Get().FileExists(*(Content + Mesh.Package.RightChop(6) + TEXT(".uasset")));      // 6: length of "/Game/"
#else
		(void)Content;
#endif
	}
	for (gl::WorldGroup& Group : List.groups)
	{
		if (bStop) return;
		const gl::WorldModel& Model = List.models[Group.model]; const double Edge = SquareOf(Model.what, Model.kind);
		std::map<std::pair<int, int>, std::vector<std::uint32_t>> Square;
		for (std::uint32_t I = 0; I < Group.count; ++I) { const float* M = Group.m.data() + static_cast<std::size_t>(I) * 12; Square[{ static_cast<int>(std::floor(M[3] / Edge)), static_cast<int>(std::floor(M[7] / Edge)) }].push_back(I); }
		for (const auto& S : Square) Add(Model, MeshOf[Group.model], Group, S.second);
		Group.m = std::vector<float>();
	}
	for (FMesh& M : Meshes) M.Parts.Sort([this](int32 A, int32 B) { return Parts[A].Distance < Parts[B].Distance; });
	for (int32 I = 0; I < Meshes.Num(); ++I) if (Meshes[I].Parts.Num() > 0) Order.Add(I);
	Order.Sort([this](int32 A, int32 B) { return Meshes[A].Distance < Meshes[B].Distance; });
	Lamps = std::move(List.lamps);
	Seconds = FPlatformTime::Seconds() - T;
}

struct AGlWorld::FBuild
{
	enum class EStep : uint8 { Reading, Building, Ready };
	EStep Step = EStep::Reading;
	TSharedPtr<FPlan> Plan;
	UE::Tasks::FTask Task;
	double Begun = 0;

	int32 Asked = 0;                                          // meshes: place in FPlan::Order
	int32 OnTheWay = 0, Came = 0;
	int32 Quiet = 0;                                          // pictures in which something is on the way but the engine loads nothing
	TArray<int32> Queue;                                      // parts whose mesh is there
	int32 Next = 0, Made = 0;                                 // Next: place in the queue

	struct FLamp { FVector At = FVector::ZeroVector; double Lumen = 0, Burn = 0, Shown = 0, Way = 0; bool bDark = false; };
	TArray<FLamp> Lamp;                                       // beside AGlWorld::Lamps
	TArray<double> Ways;
	FVector Eye = FVector::ZeroVector;
	bool bSeen = false;

	TArray<int32> Missing;                                    // meshes
};

AGlWorld::AGlWorld()
{
	PrimaryActorTick.bCanEverTick = true; PrimaryActorTick.bTickEvenWhenPaused = true;
	RootComponent = CreateDefaultSubobject<USceneComponent>(TEXT("Root"));
	RootComponent->SetMobility(EComponentMobility::Static);
}

// ---------------------------------------------------------------------- start and end
void AGlWorld::Begin()
{
	Clear();
	Build = MakeShared<FBuild>(); Build->Begun = FPlatformTime::Seconds();
	TSharedPtr<FPlan> Plan = MakeShared<FPlan>(); Build->Plan = Plan;
	const FString Content = FPaths::ProjectContentDir();
	Build->Task = UE::Tasks::Launch(UE_SOURCE_LOCATION, [Plan, Content] { Plan->Make(Content); }, UE::Tasks::ETaskPriority::BackgroundHigh);
	SetActorTickEnabled(true);
}

/// nothing of a UObject is touched here, so this also works while the actor is being destroyed
void AGlWorld::Stop()
{
	++Number;
	if (!Build) return;
	Build->Plan->bStop = true;
	Build->Task.Wait();                                       // at most the time for unpacking the list, about a second. Then no thread is left that could outlive the program
	Build.Reset();
}

void AGlWorld::Clear()
{
	Stop();
	for (UStaticMeshComponent* Part : Parts) if (IsValid(Part)) Part->DestroyComponent();
	for (UPointLightComponent* Lamp : Lamps) if (IsValid(Lamp)) Lamp->DestroyComponent();
	Parts.Empty(); Lamps.Empty(); Meshes.Empty();
}

void AGlWorld::BuildAgain() { if (CanShow()) Begin(); }

void AGlWorld::BeginPlay()
{
	Super::BeginPlay();
	if (CanShow()) Begin();
}

void AGlWorld::EndPlay(const EEndPlayReason::Type Reason)
{
	Stop();                                                   // the parts go together with the actor
	Super::EndPlay(Reason);
}

void AGlWorld::Destroyed()
{
	Stop();
	Super::Destroyed();
}

void AGlWorld::BeginDestroy()
{
	Stop();                                                   // the world of the editor has no EndPlay
	Super::BeginDestroy();
}

bool AGlWorld::ShouldTickIfViewportsOnly() const { return true; }

bool AGlWorld::IsReady() const { return Build ? Build->Step == FBuild::EStep::Ready : !CanShow(); }

double AGlWorld::Progress() const
{
	if (!Build) return CanShow() ? 0. : 1.;
	if (Build->Step == FBuild::EStep::Ready) return 1.;
	if (Build->Step == FBuild::EStep::Reading) return 0.;
	const double All = FMath::Max(1, Build->Plan->Order.Num()), Pieces = FMath::Max(1, Build->Plan->Parts.Num());
	return FMath::Min(.999, .06 + .94 * (.6 * Build->Came / All + .4 * Build->Made / Pieces));
}

FString AGlWorld::Trouble() const
{
	if (!Build || Build->Step != FBuild::EStep::Ready) return FString();
	if (!Build->Plan->Error.IsEmpty()) return TEXT("The list of the valley is missing or broken. Please install the game again.");
	if (Parts.Num() == 0) return TEXT("The models of the valley are missing. Please install the game again.");
	return FString();
}

// ---------------------------------------------------------------------- building, some milliseconds in every picture
void AGlWorld::Tick(float Seconds)
{
	Super::Tick(Seconds);
#if WITH_EDITOR
	const UWorld* World = GetWorld();
	if (World && !World->IsGameWorld())
	{
		if (World->WorldType != EWorldType::Editor || !CanShow()) return;
		if (!bPreview) { if (Build) Clear(); return; }
		if (!Build) Begin();
		// nobody calls Follow() here
		if (Build->Lamp.Num() > 0 && World->ViewLocationsRenderedLastFrame.Num() > 0) LampsFollow(World->ViewLocationsRenderedLastFrame[0], bLampsOfTheNight ? 1. : 0., Seconds);
	}
#endif
	if (!Build) return;
	if (Build->Step != FBuild::EStep::Ready) Go();
	else if (GetWorld() && GetWorld()->IsGameWorld()) SetActorTickEnabled(false);
}

void AGlWorld::Go()
{
	FBuild& B = *Build;
	if (B.Step == FBuild::EStep::Reading)
	{
		if (!B.Task.IsCompleted()) return;
		if (!B.Plan->Error.IsEmpty())
		{
			UE_LOG(LogGlacierLine, Error, TEXT("valley: %s, so nothing can be shown"), *B.Plan->Error);
			B.Step = FBuild::EStep::Ready; return;
		}
		Meshes.SetNum(B.Plan->Meshes.Num()); Parts.Reserve(B.Plan->Parts.Num()); B.Queue.Reserve(B.Plan->Parts.Num());
		B.Step = FBuild::EStep::Building;
	}
	Load();

	const double End = FPlatformTime::Seconds() + (GetWorld()->IsGameWorld() ? GameTime : EditorTime);
	int32 Waiting = 0;                                        // parts in a row whose mesh the editor is still working on
	while (true)
	{
		if (B.Lamp.Num() < static_cast<int32>(B.Plan->Lamps.size())) MakeLamp(B.Lamp.Num());
		else if (B.Next < B.Queue.Num() && Waiting < B.Queue.Num() - B.Next)
		{
			const int32 Part = B.Queue[B.Next++];
#if WITH_EDITOR
			// the first time the editor may build a mesh once more in the background. To ask for its size now would stop everything until it is done
			const UStaticMesh* Mesh = Meshes[B.Plan->Parts[Part].Mesh];
			if (Mesh && Mesh->IsCompiling()) { B.Queue.Add(Part); ++Waiting; continue; }
			Waiting = 0;
#endif
			MakePart(Part); ++B.Made;
		}
		else break;
		if (FPlatformTime::Seconds() > End) break;
	}
	if (B.Asked >= B.Plan->Order.Num() && B.OnTheWay == 0 && B.Next >= B.Queue.Num() && B.Lamp.Num() >= static_cast<int32>(B.Plan->Lamps.size()))
	{
		B.Step = FBuild::EStep::Ready; Report();
		B.Queue.Empty(); B.Plan->Parts.Empty(); B.Plan->Lamps = std::vector<gl::WorldLamp>();
	}
}

/// Asks for models, near ones first, a limited number at a time. LoadPackageAsync and not the streamable manager: that one has only the same function inside, but in 5.8 it breaks memory when some of a
/// bundle are there already, and it does not say which ones are missing
void AGlWorld::Load()
{
	FBuild& B = *Build; const FPlan& Plan = *B.Plan;
	while (B.Asked < Plan.Order.Num() && B.OnTheWay < MostOnTheWay)
	{
		const int32 Mesh = Plan.Order[B.Asked++]; const FPlan::FMesh& M = Plan.Meshes[Mesh];
		++B.OnTheWay;
		if (!M.bFile) { Loaded(Mesh, nullptr); continue; }
		const int32 Mine = Number;
		LoadPackageAsync(M.Package, FLoadPackageAsyncDelegate::CreateWeakLambda(this, [this, Mine, Mesh](const FName&, UPackage* Package, EAsyncLoadingResult::Type) { if (Mine == Number && Build) Loaded(Mesh, Package); }), M.Distance < NearBy ? 100 : 0);
	}
	// an answer that never comes must not hold the loading picture for ever
	B.Quiet = B.OnTheWay > 0 && !IsAsyncLoading() ? B.Quiet + 1 : 0;
	if (B.Quiet > 600)
	{
		UE_LOG(LogGlacierLine, Warning, TEXT("valley: the engine has forgotten %d models, the valley goes on without them"), B.OnTheWay);
		B.Came += B.OnTheWay; B.OnTheWay = 0; B.Quiet = 0; ++Number;
	}
}

/// an answer of the loader: the mesh is there, or it never will be
void AGlWorld::Loaded(int32 Mesh, UPackage* Package)
{
	FBuild& B = *Build; const FPlan::FMesh& M = B.Plan->Meshes[Mesh];
	--B.OnTheWay; ++B.Came;
	UStaticMesh* Found = Package ? FindObject<UStaticMesh>(Package, *M.Name) : nullptr;
	Meshes[Mesh] = Found;                                     // from now on nobody throws it away
	if (Found) B.Queue.Append(M.Parts); else { B.Missing.Add(Mesh); B.Made += M.Parts.Num(); }
}

/// Mobility Static: with r.AllowStaticLighting off that asks for no baked light, and the renderer never looks whether the part has moved: no speeds for the smoothing of the edges, shadows that are kept.
/// Everything is said before the part is registered, a static one would not listen afterwards. The parts hang on nothing: their places are places in the world
void AGlWorld::MakePart(int32 Index)
{
	FPlan::FPart& P = Build->Plan->Parts[Index]; UStaticMesh* Mesh = Meshes[P.Mesh];
	if (!Mesh) return;
	const EObjectFlags Flags = RF_Transient | RF_DuplicateTransient | RF_TextExportTransient;      // never saved, never copied into the game that starts in the editor
	const bool bMany = P.Place.Num() > 1;
	UInstancedStaticMeshComponent* Many = bMany ? NewObject<UInstancedStaticMeshComponent>(this, NAME_None, Flags) : nullptr;
	UStaticMeshComponent* Part = bMany ? Many : NewObject<UStaticMeshComponent>(this, NAME_None, Flags);
	Part->SetMobility(EComponentMobility::Static);
	Part->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	Part->SetCollisionProfileName(UCollisionProfile::NoCollision_ProfileName);
	Part->SetGenerateOverlapEvents(false);
	Part->SetCanEverAffectNavigation(false);
	Part->SetReceivesDecals(false);
	Part->SetCastShadow(P.bShadow);
	const bool bRays = P.Rays == ERays::Yes || (P.Rays == ERays::Tree && TreeRays.GetValueOnGameThread() != 0);
	Part->SetVisibleInRayTracing(bRays);
	Part->SetAffectDynamicIndirectLighting(bRays);            // otherwise Lumen would keep pictures of the sides of 270,000 pieces of far forest
	Part->SetAffectDistanceFieldLighting(false);
	// the wind in the bushes must not draw the shadows of a whole hillside again in every picture. By name, because the member is protected
	static const FProperty* ShadowCache = FindFProperty<FProperty>(UPrimitiveComponent::StaticClass(), TEXT("ShadowCacheInvalidationBehavior"));
	if (ShadowCache) ShadowCache->ImportText_InContainer(TEXT("Rigid"), Part, Part, PPF_None);
	// trees and bushes move in the wind up to 120 m around the eye (tool/looks.py, BOUGH), the small plants up to 66 m. Further away nobody sees it, and it would cost time
	if (P.What == gl::What::Tree || P.What == gl::What::Bush)
	{
		if (TreeWind.GetValueOnGameThread() == 0) Part->SetEvaluateWorldPositionOffset(false);
		else Part->SetWorldPositionOffsetDisableDistance(13500);
	}
	Part->SetStaticMesh(Mesh);
#if WITH_EDITOR
	// a click into the valley should not choose the whole valley. By name, because the property is not made for others
	static const FProperty* Selectable = FindFProperty<FProperty>(UPrimitiveComponent::StaticClass(), TEXT("bSelectable"));
	if (Selectable) Selectable->ImportText_InContainer(TEXT("False"), Part, Part, PPF_None);
#endif
	if (P.Far > 0)
	{
		if (Many) Many->SetCullDistances(static_cast<int32>(P.Far * .95), static_cast<int32>(P.Far));      // every copy by its own distance
		Part->SetCullDistance(static_cast<float>(P.Far + P.Spread + P.Radius));                       // and all together as soon as the nearest one is too far away
	}
	if (Many) { Many->SetRelativeLocation(P.Middle); Many->AddInstances(P.Place, false); }
	else Part->SetRelativeTransform(P.Place[0]);
	Part->RegisterComponent();
	Parts.Add(Part);
	P.Place.Empty();
}

void AGlWorld::Report() const
{
	const FBuild& B = *Build; int32 Copies = 0; FString Names;
	for (const int32 M : B.Missing) Copies += B.Plan->Meshes[M].Copies;
	for (int32 I = 0; I < FMath::Min(8, B.Missing.Num()); ++I) Names += (I ? TEXT(", ") : TEXT("")) + B.Plan->Meshes[B.Missing[I]].Package.RightChop(19);      // 19: length of "/Game/World/Models/"
	UE_LOG(LogGlacierLine, Display, TEXT("valley: %d copies of %d models in %d parts, %d lamps. %.1f s, %.1f s of them for the list"), B.Plan->Copies - Copies, B.Plan->Order.Num() - B.Missing.Num(), Parts.Num(), Lamps.Num(), FPlatformTime::Seconds() - B.Begun, B.Plan->Seconds);
	if (B.Missing.Num() > 0) UE_LOG(LogGlacierLine, Warning, TEXT("valley: %d models are not in the project, %d copies are missing: %s%s. Content/Python/gl_setup.py brings them in"), B.Missing.Num(), Copies, *Names, B.Missing.Num() > 8 ? TEXT(" and others") : TEXT(""));
}

// ---------------------------------------------------------------------- lamps
void AGlWorld::MakeLamp(int32 Index)
{
	const gl::WorldLamp& L = Build->Plan->Lamps[static_cast<std::size_t>(Index)];
	const EObjectFlags Flags = RF_Transient | RF_DuplicateTransient | RF_TextExportTransient;
	USpotLightComponent* Spot = L.outer > 0 ? NewObject<USpotLightComponent>(this, NAME_None, Flags) : nullptr;
	UPointLightComponent* Light = Spot ? Spot : NewObject<UPointLightComponent>(this, NAME_None, Flags);
	Light->SetMobility(EComponentMobility::Movable);          // its strength changes
	Light->SetRelativeLocationAndRotation(GlCore::Place(L.at), GlCore::Way(L.to).Rotation());
	Light->SetIntensityUnits(ELightUnits::Lumens);
	Light->SetIntensity(L.lumen);
	Light->SetLightColor(FLinearColor(L.r, L.g, L.b));
	Light->SetAttenuationRadius(L.reach * 100.f);
	Light->SetSourceRadius(L.size * 100.f);
	if (Spot) { Spot->SetInnerConeAngle(FMath::RadiansToDegrees(L.inner)); Spot->SetOuterConeAngle(FMath::RadiansToDegrees(L.outer)); }
	Light->SetCastShadows(true);
	Light->SetVisibility(false);                              // LampsFollow() turns it on
	Light->RegisterComponent();
	Lamps.Add(Light);
	FBuild::FLamp& Own = Build->Lamp.AddDefaulted_GetRef(); Own.At = GlCore::Place(L.at); Own.Lumen = L.lumen; Own.bDark = L.dark_only;
}

void AGlWorld::Follow(const gl::Show& Now, float Seconds)
{
	if (Build && Build->Lamp.Num() > 0) LampsFollow(GlCore::Place(Now.view.at), DarkOf(Now.air), Seconds);
}

/// The nearest lamps burn, and those near the border burn weaker: whichever lamp comes or goes there is dark at that moment
void AGlWorld::LampsFollow(const FVector& Eye, double Dark, float Seconds)
{
	FBuild& B = *Build;
	const bool bJump = !B.bSeen || FVector::DistSquared(Eye, B.Eye) > FMath::Square(5000.);      // a new place, not a movement: nobody has seen the lamps before
	B.Eye = Eye; B.bSeen = true;
	B.Ways.Reset();
	for (FBuild::FLamp& L : B.Lamp) { L.Way = FVector::Dist(Eye, L.At); if (!L.bDark || Dark > 0) B.Ways.Add(L.Way); }
	double Border = 1e30;
	if (B.Ways.Num() > MostLamps) { std::nth_element(B.Ways.GetData(), B.Ways.GetData() + MostLamps, B.Ways.GetData() + B.Ways.Num()); Border = B.Ways[MostLamps]; }
	const double Step = bJump ? 1. : Seconds / LampTime;
	for (int32 I = 0; I < B.Lamp.Num(); ++I)
	{
		FBuild::FLamp& L = B.Lamp[I];
		const double Goal = (L.bDark ? Dark : 1.) * FMath::Clamp((Border - L.Way) / (LampRim * Border), 0., 1.);
		L.Burn = L.Burn < Goal ? FMath::Min(L.Burn + Step, Goal) : FMath::Max(L.Burn - Step, Goal);
		if (L.Burn == L.Shown || (FMath::Abs(L.Burn - L.Shown) < .01 && L.Burn != Goal)) continue;      // too little to see
		UPointLightComponent* Light = Lamps[I];
		if (IsValid(Light))
		{
			if (L.Burn > 0) Light->SetIntensity(static_cast<float>(L.Lumen * L.Burn));
			if ((L.Burn > 0) != (L.Shown > 0)) Light->SetVisibility(L.Burn > 0);
		}
		L.Shown = L.Burn;
	}
}
