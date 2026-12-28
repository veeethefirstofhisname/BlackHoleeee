// Worker threads read and unpack the files and fill mesh descriptions. The game thread makes the assets, lets the engine build many at once, saves them and gives the memory back before the next group.
#include "GlImport.h"

#include "AssetCompilingManager.h"
#include "AssetRegistry/AssetData.h"
#include "AssetRegistry/AssetRegistryModule.h"
#include "AssetRegistry/IAssetRegistry.h"
#include "Async/ParallelFor.h"
#include "Containers/ArrayView.h"
#include "Engine/CollisionProfile.h"
#include "Engine/EngineTypes.h"
#include "Engine/StaticMesh.h"
#include "Engine/StaticMeshSourceData.h"
#include "HAL/FileManager.h"
#include "HAL/PlatformMemory.h"
#include "HAL/PlatformTime.h"
#include "MaterialDomain.h"
#include "Materials/Material.h"
#include "Materials/MaterialExpression.h"
#include "MeshDescription.h"
#include "Misc/EngineVersionComparison.h"
#include "Misc/FileHelper.h"
#include "Misc/PackageName.h"
#include "Misc/Paths.h"
#include "Modules/ModuleManager.h"
#include "PhysicsEngine/BodySetup.h"
#include "SceneTypes.h"
#include "Serialization/Archive.h"
#include "StaticMeshAttributes.h"
#include "Templates/UniquePtr.h"
#include "UObject/GarbageCollection.h"
#include "UObject/MetaData.h"
#include "UObject/Package.h"
#include "UObject/SavePackage.h"
#include "UObject/SoftObjectPath.h"
#include "UObject/StrongObjectPtr.h"
#include "UObject/UnrealType.h"
#include "UObject/WeakObjectPtrTemplates.h"

// only for the headers of the rules (gl_model.h): this file knows how to get them past the macros of Windows. Nothing of the module of the game is linked
#include "../GlacierLine/GlCore.h"

DEFINE_LOG_CATEGORY_STATIC(LogGlImport, Log, All);

namespace
{
	// ------------------------------------------------------------------ what may have to be changed on the PC
	/// part of the stamp in every mesh. Raise it when this file makes something else out of the same model, then every mesh counts as old
	constexpr int32 Version = 1;

	/// Does the order of the corners have to be turned round, because y changes its sign? No. Thought through in two ways:
	/// 1. In the file the corners a, b, c run counter clockwise seen from outside, right handed: cross(b - a, c - a) looks outwards. The mirror M of y changes the sign of every cross product: cross(M u, M v) = -M cross(u, v).
	///    The engine itself takes cross(c - a, b - a) as the outside of a triangle (FStaticMeshOperations: "left-handed coordinate system, but a counter-clockwise winding order"). For the mirrored corners in the
	///    same order that is M cross(b - a, c - a): exactly the mirrored outside of the file.
	/// 2. The FBX importer of the engine reads right handed files with the same order of the corners. It changes the sign of y and leaves the order alone.
	/// If on the PC everything shows its inner side: true here, and a higher Version
	constexpr bool bTurnCorners = false;

	/// Rays (light that bounces, reflections, shadows of lamps) do not meet the fine Nanite mesh but a simple copy of it. The shares below times this: a smaller number saves memory of the graphics card
	constexpr float FallbackScale = 1.f;

	/// Share of the triangles that the simple copy keeps, by the beginning of the name. It leaves an error of about 40 steps of the file: 1 cm at the train, 2 cm at bridge and houses, 10 cm at land and rock.
	/// Measured with another simplifier on two models of every family, not in Unreal. Left to itself the engine would allow 90 cm on a tile of land, and rays that start below such a copy find no light
	struct FFamily { const TCHAR* Begin; float Share; };
	constexpr FFamily Families[] = {
		{ TEXT("land/"), .4f }, { TEXT("crag/"), .5f }, { TEXT("far/"), .05f }, { TEXT("rock_"), .4f }, { TEXT("trees_"), .6f }, { TEXT("plants_"), .6f }, { TEXT("broad_"), .3f }, { TEXT("coach"), .1f } };
	constexpr float OtherShare = .25f;                        // everything else: locomotive, bridge, houses, cars, things
	constexpr int32 FewTriangles = 2000;                      // a small model costs nothing: its copy keeps at least so many

	/// the moving water has no Nanite, so it gets three simpler copies for the distance: share of the triangles and the size on the screen (1 = as high as the screen) below which each one takes over
	constexpr float WaterShare[] = { 1.f, .35f, .1f, .03f }, WaterScreen[] = { 1.f, .5f, .2f, .07f };
	constexpr int32 WaterFew = 10000;                         // below that the water stays as it is

	/// Material moves points: how far the box of a mesh has to reach beyond them (centimetres), otherwise it vanishes at the edge of the screen. Waves of the lake 66 cm, spray that rises and spreads 5 m
	const TCHAR* const WaterRoom = TEXT("(X=0.0,Y=0.0,Z=100.0)");
	const TCHAR* const SprayRoom = TEXT("(X=600.0,Y=600.0,Z=600.0)");

	/// One group of models: memory for one triangle on its way (description, build, copies), share of the free memory, limits. The biggest model has 1.6 million triangles
	constexpr double BytesPerTriangle = 600, MemoryShare = .25, LeastTriangles = 2e6, MostTriangles = 12e6;
	constexpr int32 MostModels = 400;

	// ------------------------------------------------------------------ names (DESIGN, section 3)
	const TCHAR* const ModelFolder = TEXT("/Game/World/Models");
	const TCHAR* const LookFolder = TEXT("/Game/World/Looks");
	const TCHAR* const StampKey = TEXT("GlStamp");            // stands also in Config/DefaultGame.ini, so that the asset registry knows it without loading the mesh

	bool bMakeAll = false;
	TArray<FString> FailedNames;

	FString CleanName(const FString& Text)
	{
		FString Out; Out.Reserve(Text.Len());
		for (const TCHAR C : Text)
		{
			const bool bGood = (C >= TEXT('0') && C <= TEXT('9')) || (C >= TEXT('A') && C <= TEXT('Z')) || (C >= TEXT('a') && C <= TEXT('z')) || C == TEXT('_');
			Out.AppendChar(bGood ? C : C == TEXT('-') ? TEXT('m') : TEXT('_'));
		}
		return Out;
	}

	/// land/3_-2 -> /Game/World/Models/land/SM_land_3_m2, loco -> /Game/World/Models/one/SM_loco
	FString PackageOf(const FString& Name)
	{
		int32 Slash = INDEX_NONE; const bool bFolder = Name.FindLastChar(TEXT('/'), Slash);
		return FString(ModelFolder) + TEXT("/") + (bFolder ? Name.Left(Slash) : FString(TEXT("one"))) + TEXT("/SM_") + CleanName(Name);
	}

	/// houses, wood_dark -> MI_houses__wood_dark; houses, paint#aabbcc -> MI_houses__paint__aabbcc
	FString LookOf(const FString& Lib, const FString& Slot) { return TEXT("MI_") + CleanName(Lib) + TEXT("__") + CleanName(Slot.Replace(TEXT("#"), TEXT("__"))); }

	FString ObjectOf(const FString& Package) { return Package + TEXT(".") + FPackageName::GetShortName(Package); }

	FString Plain(const std::string& Text) { return FString(UTF8_TO_TCHAR(Text.c_str())); }

	/// their leaves are single thin triangles: when such a mesh gets coarser in the distance, what is left has to grow, or the trees become bare
	bool IsFoliage(const FString& Name) { return Name.StartsWith(TEXT("trees_")) || Name.StartsWith(TEXT("broad_")) || Name.StartsWith(TEXT("plants_")) || Name.StartsWith(TEXT("woods/")); }

	/// Rays never meet pieces of forest, ballast, grass, herbs and small stones, but they do meet the young birches (GlWorld.cpp: RaysOf, GlMeadow.cpp: Take). What they do not meet needs no memory for them
	bool RaysMeet(const FString& Name)
	{
		if (Name.StartsWith(TEXT("plants_"))) return Name.StartsWith(TEXT("plants_br"));
		return !Name.StartsWith(TEXT("woods/")) && !Name.StartsWith(TEXT("ballast_"));
	}

	// ------------------------------------------------------------------ places where the versions of the engine differ
	/// Sets a property by its name and the text of its value, as in a settings file. For names that are not the same in every version: a wrong one is then a line in the log and not the end of the build
	bool SetText(const UStruct* Kind, void* Where, const TCHAR* Name, const TCHAR* Value, UObject* Owner = nullptr)
	{
		const FProperty* Property = FindFProperty<FProperty>(Kind, Name);
		return Property && Property->ImportText_InContainer(Value, Where, Owner, PPF_None);
	}

	void Miss(const TCHAR* Name)
	{
		static TSet<FString> Told; bool bOld = false; Told.Add(Name, &bOld);
		if (!bOld) UE_LOG(LogGlImport, Warning, TEXT("this version of the engine has no property %s of a mesh. GlImport.cpp needs its new name"), Name);
	}

	void SetText(UStaticMesh& Mesh, const TCHAR* Name, const TCHAR* Value) { if (!SetText(UStaticMesh::StaticClass(), &Mesh, Name, Value, &Mesh)) Miss(Name); }

	/// Newer versions hide the members behind functions. The compiler takes what is there. These two have to stay templates: only then is the way that is not taken left alone
	template <class T> void PutNanite(T& Mesh, const FMeshNaniteSettings& Settings)
	{
		if constexpr (requires { Mesh.SetNaniteSettings(Settings); }) Mesh.SetNaniteSettings(Settings);
		else Mesh.NaniteSettings = Settings;
	}
	template <class T> void PutOwnScreenSizes(T& Mesh)
	{
		if constexpr (requires { Mesh.SetAutoComputeLODScreenSize(false); }) Mesh.SetAutoComputeLODScreenSize(false);
		else Mesh.bAutoComputeLODScreenSize = false;
	}
	void SetNanite(UStaticMesh& Mesh, const FMeshNaniteSettings& Settings) { PutNanite(Mesh, Settings); }
	void SetOwnScreenSizes(UStaticMesh& Mesh) { PutOwnScreenSizes(Mesh); }

	// ------------------------------------------------------------------ stamps: from what a mesh was made
	IAssetRegistry& Registry() { return FModuleManager::LoadModuleChecked<FAssetRegistryModule>(TEXT("AssetRegistry")).Get(); }

	FString StampOfFile(const FString& File)
	{
		const FFileStatData S = IFileManager::Get().GetStatData(*File);
		return S.bIsValid && !S.bIsDirectory ? FString::Printf(TEXT("%d|%lld|%lld"), Version, S.FileSize, S.ModificationTime.ToUnixTimestamp()) : FString();
	}

	FString StampOfMesh(const FString& Package)
	{
		if (!FPackageName::DoesPackageExist(Package)) return FString();
		static bool bScanned = false;                         // without a window nobody has looked yet which assets exist
		if (!bScanned) { bScanned = true; Registry().ScanPathsSynchronous({ FString(ModelFolder) }); }
		FString Stamp; const FAssetData Asset = Registry().GetAssetByObjectPath(FSoftObjectPath(ObjectOf(Package)));
		if (Asset.IsValid() && Asset.GetTagValue(FName(StampKey), Stamp)) return Stamp;
		// the registry knows the stamp only while MetaDataTagsForAssetRegistry in DefaultGame.ini names it. The mesh itself always knows it
		UStaticMesh* Mesh = LoadObject<UStaticMesh>(nullptr, *ObjectOf(Package)); if (!Mesh) return FString();
		Stamp = Mesh->GetPackage()->GetMetaData().GetValue(Mesh, StampKey);
		static bool bTold = false;
		if (!Stamp.IsEmpty() && !bTold) { bTold = true; UE_LOG(LogGlImport, Warning, TEXT("the asset registry does not carry %s, so every mesh has to be loaded to see whether it is up to date. That is right but slow"), StampKey); }
		return Stamp;
	}

	/// A stamp may end with ? and the materials that were missing: the mesh is old as soon as one of them is there
	bool IsUpToDate(const FString& Has, const FString& Wants)
	{
		FString Made = Has, Missing; Has.Split(TEXT("?"), &Made, &Missing);
		if (Wants.IsEmpty() || Made != Wants) return false;
		TArray<FString> Looks; Missing.ParseIntoArray(Looks, TEXT(","));
		for (const FString& Look : Looks) if (FPackageName::DoesPackageExist(FString(LookFolder) + TEXT("/") + Look)) return false;
		return true;
	}

	// ------------------------------------------------------------------ from the file to a mesh description
	/// one model on its way from the file to the asset
	struct FModelJob
	{
		FString Name, File, Package, Stamp, Error, Lib;
		TArray<FString> Slots;                                // in the order of the polygon groups
		TUniquePtr<FMeshDescription> Shape;
		double Step = 0;                                      // metres between two places that the file can tell apart
		int32 Triangles = 0, Sets = 1;                        // sets of picture coordinates
		bool bNanite = true, bWater = false, bSpray = false;
		bool bNew = false;                                    // the asset did not exist in memory
		bool bNormals = true, bPictures = false, bNumbers = false;      // bPictures: the first set is there; bNumbers: the second set carries whole numbers (which stone)
		UStaticMesh* Mesh = nullptr;
	};

	/// only the beginning of the file: how many triangles will come
	bool ReadHead(FModelJob& J)
	{
		TArray<uint8> Begin; const TUniquePtr<FArchive> In(IFileManager::Get().CreateFileReader(*J.File));
		if (In) { Begin.SetNumUninitialized(static_cast<int32>(FMath::Min<int64>(In->TotalSize(), 1 << 16))); In->Serialize(Begin.GetData(), Begin.Num()); }
		gl::Model M; std::string Why;
		if (!gl::read_model(Begin.GetData(), static_cast<std::size_t>(Begin.Num()), M, Why, true)) { J.Error = Plain(Why); return false; }
		J.Triangles = static_cast<int32>(M.nt); return true;
	}

	/// Unreal has centimetres and is left handed (DESIGN, section 2)
	FVector3f Place(const float* P) { return FVector3f(P[0] * 100.f, P[1] * -100.f, P[2] * 100.f); }
	FVector3f Direction(const float* N) { return FVector3f(N[0], -N[1], N[2]); }

	/// every point of the file becomes one vertex with one instance: the file has already cut its points where normals or picture coordinates jump
	void Fill(const gl::Model& M, FModelJob& J)
	{
		J.Shape = MakeUnique<FMeshDescription>(); FMeshDescription& D = *J.Shape; FStaticMeshAttributes A(D); A.Register();
		TVertexAttributesRef<FVector3f> Position = A.GetVertexPositions();
		TVertexInstanceAttributesRef<FVector3f> Normal = A.GetVertexInstanceNormals();
		TVertexInstanceAttributesRef<FVector3f> Tangent = A.GetVertexInstanceTangents();
		TVertexInstanceAttributesRef<float> Side = A.GetVertexInstanceBinormalSigns();
		TVertexInstanceAttributesRef<FVector2f> UV = A.GetVertexInstanceUVs();
		TPolygonGroupAttributesRef<FName> SlotName = A.GetPolygonGroupMaterialSlotNames();
		const int32 Points = static_cast<int32>(M.nv), Triangles = static_cast<int32>(M.nt), Channels = M.channels;
		UV.SetNumChannels(J.Sets);
		D.ReserveNewVertices(Points); D.ReserveNewVertexInstances(Points); D.ReserveNewPolygons(Triangles); D.ReserveNewEdges(Triangles + Triangles / 2 + Points / 2); D.ReserveNewPolygonGroups(static_cast<int32>(M.parts.size()));

		TArray<FVertexInstanceID> Corner; Corner.Reserve(Points);
		for (int32 I = 0; I < Points; ++I)
		{
			const std::size_t At = static_cast<std::size_t>(I);
			const FVertexID Vertex = D.CreateVertex(); Position[Vertex] = Place(&M.point[At * 3]);
			const FVertexInstanceID Instance = D.CreateVertexInstance(Vertex); Corner.Add(Instance);
			if (J.bNormals)
			{
				const FVector3f N = Direction(&M.normal[At * 3]); Normal[Instance] = N;
				if (!J.bPictures)                             // no picture has a direction here. Any tangent will do, and the engine need not look for one
				{
					Tangent[Instance] = FVector3f::CrossProduct(FMath::Abs(N.Z) < .9f ? FVector3f(0.f, 0.f, 1.f) : FVector3f(1.f, 0.f, 0.f), N).GetSafeNormal(); Side[Instance] = 1.f;
				}
			}
			for (int32 K = 0; K * 2 < Channels; ++K)          // set K = channels 2K and 2K + 1. Only the first one is a place in a picture as Blender counts it: there v grows upwards
			{
				const float* C = &M.channel[At * static_cast<std::size_t>(Channels) + static_cast<std::size_t>(K) * 2]; const float V = K * 2 + 1 < Channels ? C[1] : 0.f;
				UV.Set(Instance, K, FVector2f(C[0], K ? V : 1.f - V));
			}
		}

		TArray<FPolygonGroupID> Groups;                       // beside J.Slots. The same slot may come several times in a file, here it is one group
		for (const gl::ModelPart& Part : M.parts)
		{
			const FString Slot = Plain(Part.slot); int32 Group = J.Slots.IndexOfByKey(Slot);
			for (std::uint32_t T = Part.first; T < Part.first + Part.count; ++T)
			{
				const std::uint32_t* C = &M.corner[static_cast<std::size_t>(T) * 3];
				if (C[0] == C[1] || C[1] == C[2] || C[2] == C[0]) continue;
				if (Group == INDEX_NONE)                      // only now: a group without triangles would shift the numbers of the sections
				{
					Group = J.Slots.Add(Slot); Groups.Add(D.CreatePolygonGroup()); SlotName[Groups[Group]] = FName(*Slot);
				}
				const FVertexInstanceID Three[] = { Corner[static_cast<int32>(C[0])], Corner[static_cast<int32>(C[bTurnCorners ? 2 : 1])], Corner[static_cast<int32>(C[bTurnCorners ? 1 : 2])] };
				D.CreateTriangle(Groups[Group], Three);
			}
		}
	}

	/// on a worker thread
	void Read(FModelJob& J)
	{
		TArray<uint8> Bytes; gl::Model M; std::string Why;
		if (!FFileHelper::LoadFileToArray(Bytes, *J.File)) { J.Error = TEXT("the file cannot be read"); return; }
		if (!gl::read_model(Bytes.GetData(), static_cast<std::size_t>(Bytes.Num()), M, Why)) { J.Error = Plain(Why); return; }
		Bytes.Empty();
		J.Lib = Plain(M.lib); J.Step = M.step; J.Sets = FMath::Max(1, (M.channels + 1) / 2);
		J.bNanite = M.kind == "solid"; J.bWater = M.kind == "water"; J.bSpray = M.kind == "spray";
		J.bNormals = !M.normal.empty(); J.bPictures = M.channels >= 2; J.bNumbers = M.channels > 3 && M.channel_step[3] == 1.;
		if (!J.bNanite && !J.bWater && !J.bSpray && M.kind != "glass") { J.Error = TEXT("nobody knows the kind ") + Plain(M.kind); return; }
		Fill(M, J);
		if (J.Slots.IsEmpty()) { J.Error = TEXT("it has no triangles"); J.Shape.Reset(); }
	}

	// ------------------------------------------------------------------ settings
	FMeshBuildSettings BuildSettings(const FModelJob& J)
	{
		FMeshBuildSettings S;
		S.bRecomputeNormals = !J.bNormals;
		S.bRecomputeTangents = J.bPictures || !J.bNormals;
		S.bUseMikkTSpace = true;
		S.bRemoveDegenerates = true;
		S.bGenerateLightmapUVs = false;
		S.bBuildReversedIndexBuffer = false;                  // a second list of corners for mirrored copies would only save a switch of the graphics card
		S.bUseFullPrecisionUVs = true;                        // metres along a road and numbers of stones do not fit into half numbers
		S.bUseHighPrecisionTangentBasis = !J.bNanite;         // reflections in glass and water; Nanite keeps its own normals, see below
		const bool bRooms = J.Lib == TEXT("coach") || J.Lib == TEXT("loco") || J.Lib == TEXT("cars") || J.Lib == TEXT("houses") || J.Lib == TEXT("village");
		S.MaxLumenMeshCards = J.bSpray ? 0 : bRooms ? 32 : 12;      // Lumen lights a mesh through small pictures of its sides: rooms, seats and balconies need more of them than a stone
		return S;                                             // distance fields: off for the whole project (DefaultEngine.ini)
	}

	/// share of the triangles in the simple copy of a Nanite mesh
	float FallbackShare(const FModelJob& J)
	{
		float Share = OtherShare;
		for (const FFamily& F : Families) if (J.Name.StartsWith(F.Begin)) { Share = F.Share; break; }
		return FMath::Clamp(FMath::Max(Share * FallbackScale, static_cast<float>(FewTriangles) / static_cast<float>(FMath::Max(J.Triangles, 1))), 0.f, 1.f);
	}

	FMeshNaniteSettings NaniteSettings(const FModelJob& J)
	{
		FMeshNaniteSettings N; N.bEnabled = J.bNanite; if (!J.bNanite) return N;
		const bool bLeaves = IsFoliage(J.Name);
		int32 Digits = -6; while (Digits < 16 && std::ldexp(1., -Digits) > J.Step * 100. * 1.000001) ++Digits;      // the smallest n with 2^-n cm <= step of the file
		N.PositionPrecision = Digits;
		N.NormalPrecision = bLeaves ? -1 : J.Step < .00025 ? 14 : 12;      // bits. The usual 8 show as steps in the reflections of varnish; -1: the engine decides
		N.bExplicitTangents = false;
		N.bLerpUVs = !J.bNumbers;                             // half way between stone 7 and stone 9 there is no stone 8
		N.KeepPercentTriangles = 1.f; N.TrimRelativeError = 0.f;
		N.FallbackTarget = ENaniteFallbackTarget::PercentTriangles; N.FallbackPercentTriangles = FallbackShare(J);
		UStruct* Kind = FMeshNaniteSettings::StaticStruct();
		if (!SetText(Kind, &N, TEXT("GenerateFallback"), TEXT("Enabled"))) Miss(TEXT("GenerateFallback"));      // whatever the project says: without the simple copy the rays meet nothing
		if (bLeaves && !SetText(Kind, &N, TEXT("ShapePreservation"), TEXT("PreserveArea")) && !SetText(Kind, &N, TEXT("bPreserveArea"), TEXT("True"))) Miss(TEXT("bPreserveArea"));      // 5.7 made a choice of three out of the switch
		return N;
	}

	// ------------------------------------------------------------------ from the mesh description to the asset
	/// the materials of one call, each looked for once
	struct FLookStore
	{
		TMap<FString, TStrongObjectPtr<UMaterialInterface>> Known;

		UMaterialInterface* Find(const FString& Name)
		{
			if (const TStrongObjectPtr<UMaterialInterface>* Old = Known.Find(Name)) return Old->Get();
			const FString Package = FString(LookFolder) + TEXT("/") + Name;
			UMaterialInterface* Look = FPackageName::DoesPackageExist(Package) ? LoadObject<UMaterialInterface>(nullptr, *ObjectOf(Package)) : nullptr;
			static TSet<FString> Told; bool bOld = false;
			if (!Look) { Told.Add(Name, &bOld); if (!bOld) UE_LOG(LogGlImport, Warning, TEXT("the material %s is missing, the plain grey one of the engine takes its place"), *Name); }
			Known.Add(Name, TStrongObjectPtr<UMaterialInterface>(Look)); return Look;
		}
	};

	void Make(FModelJob& J, FLookStore& Looks)
	{
		const FName Short(*FPackageName::GetShortName(J.Package)); UPackage* Package = CreatePackage(*J.Package);
		Package->MarkAsFullyLoaded();                         // an old file is written over, nobody has to read it before
		UStaticMesh* Mesh = J.Mesh = FindObject<UStaticMesh>(Package, *Short.ToString());
		if (!Mesh) { Mesh = J.Mesh = NewObject<UStaticMesh>(Package, Short, RF_Public | RF_Standalone); J.bNew = true; }
		else                                                  // in memory, perhaps on the screen: the same object gets a new inside
		{
			Mesh->SetFlags(RF_Public | RF_Standalone); Mesh->SetNumSourceModels(0); Mesh->GetStaticMaterials().Reset(); Mesh->GetSectionInfoMap().Clear(); Mesh->GetOriginalSectionInfoMap().Clear();
		}

		const int32 Lods = J.bWater && J.Triangles >= WaterFew ? static_cast<int32>(UE_ARRAY_COUNT(WaterShare)) : 1;
		Mesh->SetNumSourceModels(Lods); SetOwnScreenSizes(*Mesh);
		for (int32 L = 0; L < Lods; ++L)
		{
			FStaticMeshSourceModel& Model = Mesh->GetSourceModel(L); Model.BuildSettings = BuildSettings(J); Model.ScreenSize.Default = WaterScreen[L]; Model.ReductionSettings.PercentTriangles = WaterShare[L];
		}
		SetNanite(*Mesh, NaniteSettings(J));

		FString Missing;
		for (const FString& Slot : J.Slots)
		{
			const FString Name = LookOf(J.Lib, Slot); UMaterialInterface* Look = Looks.Find(Name); if (!Look) { Missing += Missing.IsEmpty() ? TEXT("?") : TEXT(","); Missing += Name; }
			FStaticMaterial Entry; Entry.MaterialInterface = Look ? Look : UMaterial::GetDefaultMaterial(MD_Surface); Entry.MaterialSlotName = FName(*Slot); Entry.ImportedMaterialSlotName = Entry.MaterialSlotName;
			Mesh->GetStaticMaterials().Add(Entry);
		}
		// Section S shows polygon group S with material S. Every section is written down: since 5.8 the pictures for Lumen leave out sections that nobody has entered
		FMeshSectionInfoMap Sections;
		for (int32 L = 0; L < Lods; ++L) for (int32 S = 0; S < J.Slots.Num(); ++S) { FMeshSectionInfo Info; Info.MaterialIndex = S; Info.bEnableCollision = false; Sections.Set(L, S, Info); }
		Mesh->GetSectionInfoMap().CopyFrom(Sections); Mesh->GetOriginalSectionInfoMap().CopyFrom(Sections);

		// nothing can be touched, the rules know all walls themselves: no simple shape, no triangles in place of one, nothing to cook
		Mesh->CreateBodySetup();
		if (UBodySetup* Body = Mesh->GetBodySetup())
		{
			Body->CollisionTraceFlag = CTF_UseSimpleAsComplex; Body->DefaultInstance.SetCollisionProfileName(UCollisionProfile::NoCollision_ProfileName);
		}
		SetText(*Mesh, TEXT("bHasNavigationData"), TEXT("False"));
		SetText(*Mesh, TEXT("bSupportRayTracing"), !J.bSpray && !J.bWater && RaysMeet(J.Name) ? TEXT("True") : TEXT("False"));      // rays would take every drop for a wall and moving water for a flat board
		if (J.bWater || J.bSpray) for (const TCHAR* Room : { TEXT("PositiveBoundsExtension"), TEXT("NegativeBoundsExtension") }) SetText(*Mesh, Room, J.bSpray ? SprayRoom : WaterRoom);
		// a separate mesh for the rays is off for the whole project (DefaultEngine.ini). If somebody turns it on, it is as good as the simple copy
		if (J.bNanite) SetText(*Mesh, TEXT("RayTracingProxySettings"), *FString::Printf(TEXT("(FallbackTarget=PercentTriangles,FallbackPercentTriangles=%f)"), FallbackShare(J)));

		*Mesh->CreateMeshDescription(0) = MoveTemp(*J.Shape); J.Shape.Reset(); Mesh->CommitMeshDescription(0);
		Package->GetMetaData().SetValue(Mesh, StampKey, *(J.Stamp + Missing));
	}

	/// empty: saved. Otherwise what went wrong
	FString Save(const FModelJob& J, TArray<FString>& Files)
	{
		if (!J.Mesh->GetRenderData() || J.Mesh->GetNumTriangles(0) <= 0) return TEXT("the engine built nothing out of it. Without a window it needs -AllowCommandletRendering");
		if (J.bNanite && !J.Mesh->HasValidNaniteData()) UE_LOG(LogGlImport, Warning, TEXT("%s has no Nanite data, only its simple copy will be seen"), *J.Name);
		UPackage* Package = J.Mesh->GetPackage(); if (J.bNew) FAssetRegistryModule::AssetCreated(J.Mesh); Package->MarkPackageDirty();
		const FString File = FPaths::ConvertRelativePathToFull(FPackageName::LongPackageNameToFilename(J.Package, FPackageName::GetAssetPackageExtension()));
		IFileManager::Get().MakeDirectory(*FPaths::GetPath(File), true);
		FSavePackageArgs Args; Args.TopLevelFlags = RF_Public | RF_Standalone; Args.SaveFlags = SAVE_NoError;
		if (!UPackage::SavePackage(Package, J.Mesh, *File, Args)) return TEXT("it could not be saved: ") + File;
		Files.Add(File); return FString();
	}

	void ReportFailure(const FModelJob& J) { UE_LOG(LogGlImport, Error, TEXT("model %s: %s (%s)"), *J.Name, *J.Error, *J.File); FailedNames.Add(J.Name); }

	/// from the files to the saved assets; returns how many
	int32 MakeGroup(TArrayView<FModelJob> Jobs, FLookStore& Looks)
	{
		const double Start = FPlatformTime::Seconds();
		ParallelFor(Jobs.Num(), [&Jobs](int32 I) { Read(Jobs[I]); }, EParallelForFlags::Unbalanced);
		const double Filled = FPlatformTime::Seconds();
		TArray<UStaticMesh*> Meshes; TArray<FText> Errors;
		for (FModelJob& J : Jobs) if (J.Error.IsEmpty()) { Make(J, Looks); Meshes.Add(J.Mesh); }
		if (!Meshes.IsEmpty()) UStaticMesh::BatchBuild(Meshes, true, nullptr, &Errors);
		FAssetCompilingManager::Get().FinishAllCompilation();      // the build may go on behind our back, and the pictures for Lumen do so always: thrown away now, they would be made when the valley is opened for the first time
		for (const FText& E : Errors) UE_LOG(LogGlImport, Warning, TEXT("%s"), *E.ToString());
		const double Built = FPlatformTime::Seconds();

		TArray<FString> Files; double Triangles = 0;
		for (FModelJob& J : Jobs)
		{
			if (J.Mesh) J.Error = Save(J, Files);
			if (J.Error.IsEmpty()) Triangles += J.Triangles; else ReportFailure(J);
		}
		if (!Files.IsEmpty()) Registry().ScanModifiedAssetFiles(Files);

		// give back the memory. What is still used somewhere (an open level) stays and becomes an ordinary asset again
		TArray<TWeakObjectPtr<UStaticMesh>> Used;
		for (FModelJob& J : Jobs) if (J.Mesh) { J.Mesh->GetPackage()->SetDirtyFlag(false); J.Mesh->ClearFlags(RF_Standalone); Used.Add(J.Mesh); J.Mesh = nullptr; }
		Meshes.Empty(); CollectGarbage(GIsEditor ? RF_Standalone : RF_NoFlags);
		for (const TWeakObjectPtr<UStaticMesh>& U : Used) if (UStaticMesh* Mesh = U.Get()) Mesh->SetFlags(RF_Standalone);
		UE_LOG(LogGlImport, Display, TEXT("%d models with %.2f million triangles: read in %.1f s, built in %.1f s, saved in %.1f s"), Files.Num(), Triangles / 1e6, Filled - Start, Built - Filled, FPlatformTime::Seconds() - Built);
		return Files.Num();
	}
}

int32 UGlImport::ImportModels(const TArray<FString>& Files, const TArray<FString>& Names)
{
	FailedNames.Reset(); int32 Good = 0; TArray<FModelJob> Jobs; TSet<FString> Seen;
	if (Files.Num() != Names.Num()) { UE_LOG(LogGlImport, Error, TEXT("import_models: %d files, but %d names"), Files.Num(), Names.Num()); return 0; }
	FAssetCompilingManager::Get().FinishAllCompilation();      // no mesh may be changed while it is being built
	for (int32 I = 0; I < Files.Num(); ++I)
	{
		FModelJob J; J.Name = Names[I]; J.File = Files[I]; J.Package = PackageOf(J.Name); J.Stamp = StampOfFile(J.File); bool bTwice = false; Seen.Add(J.Package, &bTwice);
		if (bTwice) continue;
		if (J.Stamp.IsEmpty()) J.Error = TEXT("there is no such file");
		else if (!FPackageName::IsValidLongPackageName(J.Package)) J.Error = TEXT("this cannot be the name of an asset: ") + J.Package;
		else if (!bMakeAll && IsUpToDate(StampOfMesh(J.Package), J.Stamp)) { ++Good; continue; }
		if (J.Error.IsEmpty() && ReadHead(J)) Jobs.Add(MoveTemp(J)); else ReportFailure(J);
	}
	FLookStore Looks;
	for (int32 From = 0; From < Jobs.Num();)
	{
		const double Most = FMath::Clamp(static_cast<double>(FPlatformMemory::GetStats().AvailablePhysical) * MemoryShare / BytesPerTriangle, LeastTriangles, MostTriangles);
		int32 To = From; double Sum = 0; while (To < Jobs.Num() && To - From < MostModels && (To == From || Sum + Jobs[To].Triangles <= Most)) Sum += Jobs[To++].Triangles;
		Good += MakeGroup(TArrayView<FModelJob>(Jobs.GetData() + From, To - From), Looks); From = To;
	}
	return Good;
}

TArray<FString> UGlImport::FailedModels() { return FailedNames; }

bool UGlImport::ModelIsNew(const FString& Name, const FString& Stamp) { return !IsUpToDate(StampOfMesh(PackageOf(Name)), Stamp.EndsWith(TEXT(".glm")) ? StampOfFile(Stamp) : Stamp); }

FString UGlImport::StampOf(const FString& File) { return StampOfFile(File); }

void UGlImport::MakeAll(bool bAll) { bMakeAll = bAll; }

FString UGlImport::Clean(const FString& Text) { return CleanName(Text); }

bool UGlImport::ConnectMaterialInput(UMaterialExpression* Node, const FString& Output, UMaterial* Material, const FString& Pin)
{
	if (!Node || !Material) return false;
	const EMaterialProperty Property = Pin == TEXT("ClearCoat") ? MP_CustomData0 : Pin == TEXT("ClearCoatRoughness") ? MP_CustomData1 : MP_MAX;      // the engine calls them so: two numbers that every shading model uses in its own way
	FExpressionInput* Input = Property == MP_MAX ? nullptr : Material->GetExpressionInputForProperty(Property);
	const FName Wanted(*Output); const int32 Number = Output.IsEmpty() ? 0 : Node->GetOutputs().IndexOfByPredicate([&Wanted](const FExpressionOutput& O) { return O.OutputName == Wanted; });
	if (!Input || Number == INDEX_NONE) { UE_LOG(LogGlImport, Warning, TEXT("%s: output %s of a node could not be connected with %s"), *Material->GetName(), *Output, *Pin); return false; }
	Input->Connect(Number, Node); return true;
}
