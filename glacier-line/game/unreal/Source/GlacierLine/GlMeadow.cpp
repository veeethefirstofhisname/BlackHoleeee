#include "GlMeadow.h"

#include "GlacierLine.h"
#include "Components/InstancedStaticMeshComponent.h"
#include "Components/SceneComponent.h"
#include "Engine/CollisionProfile.h"
#include "Engine/StaticMesh.h"
#include "HAL/PlatformTime.h"
#include "Tasks/Task.h"
#include "UObject/UObjectGlobals.h"
#include "UObject/UnrealType.h"

#include "GlCore.h"

namespace
{
	constexpr int32 MaxTasks = 12;                    // cells that grow at the same time
	constexpr double FrameTime = .0015, FirstTime = .008;      // seconds for new parts in one frame; more before the meadow is complete for the first time, because then the loading picture is still there

	/// rules (metres, right handed) to Unreal (centimetres, left handed)
	FVector Flip(const gl::V3& V) { return FVector(V.x, -V.y, V.z); }

	/// a cell on its way: filled by a worker thread, then only touched by the game thread
	struct FCrop
	{
		TArray<TArray<FTransform>> Place;             // for every kind of the layer, seen from Origin
		TArray<TArray<float>> Own;
		FVector Origin = FVector::ZeroVector;
	};

	void Grow(const gl::Meadow& Rules, const gl::MeadowCell Cell, FCrop& Out)
	{
		const auto Plants = Rules.grow(Cell);
		const double Size = Rules.size(Cell);
		double Z = 0;
		for (const auto& Kind : Plants) if (!Kind.empty()) { Z = Kind.front().at.z; break; }
		Out.Origin = Flip(gl::V3((Cell.i + .5) * Size, (Cell.j + .5) * Size, Z)) * 100.;
		Out.Place.SetNum(static_cast<int32>(Plants.size()));
		Out.Own.SetNum(static_cast<int32>(Plants.size()));
		for (int32 K = 0; K < Out.Place.Num(); ++K)
		{
			const auto& From = Plants[static_cast<std::size_t>(K)];
			Out.Place[K].Reserve(static_cast<int32>(From.size()));
			Out.Own[K].Reserve(static_cast<int32>(From.size()));
			for (const gl::Plant& P : From)
			{
				// the turning part is D R D with D = diag(1, -1, 1): the second axis changes its sign as a whole, and then every y
				const FMatrix Turn(Flip(P.x), -Flip(P.y), Flip(P.z), FVector::ZeroVector);
				Out.Place[K].Emplace(FQuat(Turn), Flip(P.at) * 100. - Out.Origin, FVector(P.size));
				Out.Own[K].Add(P.own);
			}
		}
	}

	/// shadows of the low and thin plants cost much and are not seen; the far grass has none either
	bool HasShadow(const std::string& Layer)
	{
		for (const char* Name : {"grass_1", "ledge", "fern_wood", "fern_open", "berry", "tall", "stones", "lawn", "lawn_clover", "lawn_daisy", "litter"}) if (Layer == Name) return true;
		return false;
	}
}

struct AGlMeadow::FBed
{
	struct FPiece
	{
		TSharedPtr<FCrop> Crop;                       // until it is on the screen
		UE::Tasks::FTask Task;
		TArray<UInstancedStaticMeshComponent*> Parts; // owned by Used
		int32 Count = 0;
	};
	const gl::Cover& Cover;
	gl::Meadow Rules;
	gl::Meadow::Work Work;
	std::map<gl::MeadowCell, FPiece> Pieces;          // all cells that stand or grow
	std::vector<gl::MeadowCell> Order;                // those that are not on the screen yet, in the order in which they were asked for
	TArray<UE::Tasks::FTask> Left;                    // tasks of cells that have been given up; the rules must live until they end
	TArray<TArray<int32>> Mesh;                       // layer, kind: number in Meshes, or -1
	int32 Count = 0;
	bool bComplete = false;                           // once everything stood

	FBed(const gl::Hull* H, const gl::Cover* C, const gl::Masks* M) : Cover(*C), Rules(*C, *M, H) {}
};

AGlMeadow::AGlMeadow()
{
	PrimaryActorTick.bCanEverTick = false;            // Follow() is called by the one who knows the camera
	RootComponent = CreateDefaultSubobject<USceneComponent>(TEXT("Root"));
	RootComponent->SetMobility(EComponentMobility::Movable);
}

void AGlMeadow::Start(const gl::Hull* Hull, const gl::Cover* Cover, const gl::Masks* Masks)
{
	Stop();
	if (!Cover || !Masks || Cover->layers.empty() || Masks->squares() == 0) { UE_LOG(LogGlacierLine, Error, TEXT("meadow: no rules (cover.txt) or no masks (masks.bin), so nothing grows")); return; }
	const double T = FPlatformTime::Seconds();
	Bed = MakeShared<FBed>(Hull, Cover, Masks);
	const double Trees = FPlatformTime::Seconds() - T;
	if (Trees > .2) UE_LOG(LogGlacierLine, Warning, TEXT("meadow: the trees of the solid world were made on the game thread, %.1f s. Make them where the valley is read"), Trees);
	Meshes.Reset();
	TMap<FString, int32> Known;
	int32 Missing = 0;
	for (const gl::Cover::Layer& Layer : Cover->layers)
	{
		TArray<int32>& Row = Bed->Mesh.AddDefaulted_GetRef();
		for (const std::string& Kind : Layer.kinds)
		{
			const FString Name = UTF8_TO_TCHAR(Kind.c_str());       // the names in cover.txt have only letters, digits and _, so they need no cleaning
			if (const int32* Old = Known.Find(Name)) { Row.Add(*Old); continue; }
			const FString Path = FString::Printf(TEXT("/Game/World/Models/one/SM_%s.SM_%s"), *Name, *Name);
			UStaticMesh* Found = LoadObject<UStaticMesh>(nullptr, *Path);
			if (!Found) { UE_LOG(LogGlacierLine, Error, TEXT("meadow: no mesh %s"), *Path); ++Missing; }
			const int32 Number = Found ? Meshes.Add(Found) : -1;
			Known.Add(Name, Number);
			Row.Add(Number);
		}
	}
	UE_LOG(LogGlacierLine, Display, TEXT("meadow: %d layers, %d kinds, %d of them without a mesh, %d squares of ground"), static_cast<int32>(Cover->layers.size()), Known.Num(), Missing, static_cast<int32>(Masks->squares()));
}

UInstancedStaticMeshComponent* AGlMeadow::Take()
{
	UInstancedStaticMeshComponent* Part = nullptr;
	if (Spare.Num() > 0) { Part = Spare.Last(); Spare.RemoveAt(Spare.Num() - 1); }
	else
	{
		Part = NewObject<UInstancedStaticMeshComponent>(this, NAME_None, RF_Transient);
		Part->SetMobility(EComponentMobility::Movable);
		Part->SetupAttachment(RootComponent);
		Part->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		Part->SetCollisionProfileName(UCollisionProfile::NoCollision_ProfileName);
		Part->SetGenerateOverlapEvents(false);
		Part->SetCanEverAffectNavigation(false);
		Part->SetVisibleInRayTracing(false);
		Part->SetReceivesDecals(false);
		Part->SetAffectDistanceFieldLighting(false);
		Part->SetAffectDynamicIndirectLighting(false);        // as in GlWorld.cpp: no pictures of their sides for Lumen
		// as in GlWorld.cpp: the wind must not draw all shadows around the player again in every picture
		static const FProperty* ShadowCache = FindFProperty<FProperty>(UPrimitiveComponent::StaticClass(), TEXT("ShadowCacheInvalidationBehavior"));
		if (ShadowCache) ShadowCache->ImportText_InContainer(TEXT("Rigid"), Part, Part, PPF_None);
		Part->SetNumCustomDataFloats(1);
	}
	Used.Add(Part);
	return Part;
}

void AGlMeadow::Give(UInstancedStaticMeshComponent* Part)
{
	if (!IsValid(Part)) return;
	if (Part->IsRegistered()) Part->UnregisterComponent();      // first off the screen, then empty: so the instances are not changed one by one for the renderer
	Part->ClearInstances();
	Used.RemoveSingleSwap(Part);
	Spare.Add(Part);
}

void AGlMeadow::Follow(const FVector& Eye)
{
	if (!Bed) return;
	FBed& B = *Bed;
	B.Left.RemoveAllSwap([](const UE::Tasks::FTask& T) { return T.IsCompleted(); });

	// what is left behind, and what has to be grown
	const int32 Free = FMath::Max(0, MaxTasks - static_cast<int32>(B.Order.size()) - B.Left.Num());
	B.Rules.follow(gl::V3(Eye.X * .01, -Eye.Y * .01, Eye.Z * .01), static_cast<std::size_t>(Free), B.Work);
	for (const gl::MeadowCell& Cell : B.Work.drop)
	{
		const auto It = B.Pieces.find(Cell);
		if (It == B.Pieces.end()) continue;
		if (It->second.Crop) { if (!It->second.Task.IsCompleted()) B.Left.Add(It->second.Task); B.Order.erase(std::remove(B.Order.begin(), B.Order.end(), Cell), B.Order.end()); }
		for (UInstancedStaticMeshComponent* Part : It->second.Parts) Give(Part);
		B.Count -= It->second.Count;
		B.Pieces.erase(It);
	}
	for (const gl::MeadowCell& Cell : B.Work.grow)
	{
		FBed::FPiece& Piece = B.Pieces[Cell];
		TSharedPtr<FCrop> Crop = MakeShared<FCrop>();
		Piece.Crop = Crop;
		const gl::Meadow* Rules = &B.Rules;           // lives until Stop() has waited for all tasks
		Piece.Task = UE::Tasks::Launch(UE_SOURCE_LOCATION, [Rules, Cell, Crop] { Grow(*Rules, Cell, *Crop); }, UE::Tasks::ETaskPriority::BackgroundNormal);
		B.Order.push_back(Cell);
	}

	// what has grown comes on the screen, cell by cell, as long as there is time in this frame. At least one, so it always goes on
	const double End = FPlatformTime::Seconds() + (B.bComplete ? FrameTime : FirstTime);
	for (std::size_t N = 0; N < B.Order.size();)
	{
		const gl::MeadowCell Cell = B.Order[N];
		FBed::FPiece& Piece = B.Pieces[Cell];
		if (!Piece.Task.IsCompleted()) { ++N; continue; }
		const TSharedPtr<FCrop> Crop = Piece.Crop;
		const gl::Cover::Layer& Layer = B.Cover.layers[Cell.layer];
		const TArray<int32>& Row = B.Mesh[Cell.layer];
		for (int32 K = 0; K < Crop->Place.Num(); ++K)
		{
			const int32 Count = Crop->Place[K].Num();
			if (Count == 0 || Row[K] < 0) continue;
			double From = 0, To = 0;
			gl::Meadow::ring(Layer, static_cast<std::size_t>(K), From, To);
			UInstancedStaticMeshComponent* Part = Take();
			Part->SetStaticMesh(Meshes[Row[K]]);
			Part->SetRelativeLocation(Crop->Origin);
			Part->SetCastShadow(HasShadow(Layer.name));
			// every instance is seen between these two distances, so the border of a layer is a soft circle around the eye and never the edge of a cell
			Part->InstanceMinDrawDistance = static_cast<int32>(From * 100);
			Part->SetCullDistances(static_cast<int32>(To * 92), static_cast<int32>(To * 100));
			Part->SetCustomPrimitiveDataFloat(0, static_cast<float>(From));        // the same for a material that wants to let the plants shrink there (metres)
			Part->SetCustomPrimitiveDataFloat(1, static_cast<float>(To));
			Part->SetWorldPositionOffsetDisableDistance(7000);                       // nobody sees wind in the grass beyond 70 m
			Part->AddInstances(Crop->Place[K], false);
			for (int32 I = 0; I < Count; ++I) Part->SetCustomDataValue(I, 0, Crop->Own[K][I], false);
			Part->RegisterComponent();
			Piece.Parts.Add(Part);
			Piece.Count += Count;
		}
		B.Count += Piece.Count;
		Piece.Crop.Reset();
		Piece.Task = UE::Tasks::FTask();
		B.Order.erase(B.Order.begin() + static_cast<std::ptrdiff_t>(N));
		if (FPlatformTime::Seconds() > End) break;
	}
	if (!B.bComplete && IsReady())
	{
		B.bComplete = true;
		UE_LOG(LogGlacierLine, Display, TEXT("meadow: complete, %d plants in %d parts"), B.Count, Used.Num());
	}
}

bool AGlMeadow::IsReady() const { return Bed && Bed->Rules.ready() && Bed->Order.empty(); }

int32 AGlMeadow::Plants() const { return Bed ? Bed->Count : 0; }

void AGlMeadow::Stop()
{
	if (Bed)
	{
		for (auto& Piece : Bed->Pieces) if (Piece.second.Crop) Piece.second.Task.Wait();
		for (UE::Tasks::FTask& Task : Bed->Left) Task.Wait();
		Bed.Reset();
	}
	while (Used.Num() > 0)
	{
		UInstancedStaticMeshComponent* Part = Used.Last();
		if (IsValid(Part)) Give(Part); else Used.RemoveAt(Used.Num() - 1);
	}
}

void AGlMeadow::EndPlay(const EEndPlayReason::Type Reason)
{
	Stop();
	Super::EndPlay(Reason);
}

void AGlMeadow::BeginDestroy()
{
	// normally EndPlay has done everything. If not: no thread may read the rules any more
	if (Bed)
	{
		for (auto& Piece : Bed->Pieces) if (Piece.second.Crop) Piece.second.Task.Wait();
		for (UE::Tasks::FTask& Task : Bed->Left) Task.Wait();
		Bed.Reset();
	}
	Super::BeginDestroy();
}
