#include "GlPerson.h"

#include "GlacierLine.h"
#include "Components/PoseableMeshComponent.h"
#include "Engine/SkinnedAsset.h"
#include "ReferenceSkeleton.h"
#include "GlCore.h"

// The people of the rules are only needed here, so they do not stand in GlCore.h; the same care with the macros as there. (If GlCore.h brings gl_body.h one day, this block may go)
THIRD_PARTY_INCLUDES_START
#pragma push_macro("IN")
#pragma push_macro("OUT")
#pragma push_macro("PI")
#pragma push_macro("TEXT")
#pragma push_macro("check")
#pragma push_macro("interface")
#pragma push_macro("max")
#pragma push_macro("min")
#pragma push_macro("verify")
#undef IN
#undef OUT
#undef PI
#undef TEXT
#undef check
#undef interface
#undef max
#undef min
#undef verify
#if defined(_MSC_VER)
#pragma warning(push)
#pragma warning(disable : 4018 4100 4127 4146 4189 4244 4245 4267 4305 4334 4389 4456 4457 4458 4459 4505 4701 4702 4703 4706 4800 4804 4805 4806 4996)
#endif
#include "gl_body.h"
#include "gl_hands.h"
#if defined(_MSC_VER)
#pragma warning(pop)
#endif
#pragma pop_macro("IN")
#pragma pop_macro("OUT")
#pragma pop_macro("PI")
#pragma pop_macro("TEXT")
#pragma pop_macro("check")
#pragma pop_macro("interface")
#pragma pop_macro("max")
#pragma pop_macro("min")
#pragma pop_macro("verify")
THIRD_PARTY_INCLUDES_END
#if defined(_MSC_VER)
#pragma warning(disable : 4702)
#endif

// How the bones get their places.
// 1: all at once into BoneSpaceTransforms, the public list of UPoseableMeshComponent, then RefreshBoneTransforms(), so this very picture shows them.
// 0: one after the other with SetBoneTransformByName(), the function that blueprints use. It is certain to exist, but reckons the chain of parents again for every bone: about .3 ms for one person instead of .02.
// The third way, if a UPoseableMeshComponent does not do what it should (TROUBLE.md, section 5): a USkeletalMeshComponent with an anim instance of our own, whose proxy writes FPart::Now into the pose.
#ifndef GL_BONES_AT_ONCE
#define GL_BONES_AT_ONCE 1
#endif

namespace
{
	constexpr double Close = 40, Middle = 90, Distant = 300;      // metres. Nearer than Close: every picture; than Middle: 30 times a second; than Distant: 15 times; beyond, where a person is six pixels tall: twice
	constexpr double Reach = .6;                      // metres above and below the feet in which the ground is looked for; the evaluator does not take more
	constexpr int32 Sky = 7;                          // number of the primitive that tells the materials of people that no roof is over them (gl_people.py, "Outside"). 1 to 6 are the lamps of the vehicles

	/// a turn of the evaluator (x right, y ahead, z up) in the axes of Unreal: y is mirrored, so the axis of the turn is mirrored and the sense of it changes
	FQuat Turn(const gl::Quat& Q) { return FQuat(-Q.x, Q.y, -Q.z, Q.w); }

	/// People come and go all the time: what is wrong with a figure is said once
	bool First(const FString& What)
	{
		static TSet<FString> Said;
		if (Said.Contains(What)) return false;
		Said.Add(What);
		return true;
	}

	/// one mesh whose bones are written. One for our figures; a figure whose face is a mesh of its own would have two of them for the same person
	struct FPart
	{
		UPoseableMeshComponent* Mesh = nullptr;
		UPoseableMeshComponent* Twin = nullptr;       // the same figure without its head, or null
		int32 Neck = INDEX_NONE;                      // the bone from which on the twin has nothing
		TArray<int32> Up, Bone;                       // for every bone of the mesh: its parent, and its number in the evaluator or INDEX_NONE
		TArray<FName> Names;
		TArray<FTransform> Own, Rest, Now;            // rest pose seen from the parent, rest pose seen from the part, and what it is in this picture, seen from the part
		int32 Known = 0;
		bool bShown = false;                          // the very first picture is not left to the tick

		void Read(UPoseableMeshComponent& Part)
		{
			Mesh = &Part;
			const USkinnedAsset* Asset = Part.GetSkinnedAsset();
			if (!Asset) return;
			const FReferenceSkeleton& Skeleton = Asset->GetRefSkeleton();
			const TArray<FTransform>& Pose = Skeleton.GetRefBonePose();
			const int32 Count = FMath::Min(Skeleton.GetNum(), Pose.Num());
			for (int32 I = 0; I < Count; ++I)
			{
				const FName Name = Skeleton.GetBoneName(I);
				const int32 Over = Skeleton.GetParentIndex(I);      // parents always come first
				Names.Add(Name);
				Up.Add(Over);
				// small letters: in the finished game a name is written as whoever used it first in the program wrote it ("Root", "Head")
				Bone.Add(gl::body::bone_number(GlCore::Text(Name.ToString().ToLower())));
				Own.Add(Pose[I]);
				Rest.Add(Over < 0 ? Pose[I] : Pose[I] * Rest[Over]);
				if (Bone[I] >= 0) ++Known;
			}
			Now = Rest;
		}

		int32 Find(int32 Which) const { return Bone.IndexOfByKey(Which); }

		/// Figures with bones look along +Y (the right hand is on -X), as everybody in Unreal expects it of people. The rules and all our other models look along -Y: half a turn. The hands tell which way
		/// round it is, so a figure that was written like our models is right as well
		void Face()
		{
			const int32 Left = Find(gl::body::b_hand), Right = Find(gl::body::b_hand + gl::body::kSide);
			if (Left < 0 || Right < 0 || Rest[Right].GetLocation().X >= Rest[Left].GetLocation().X) return;
			const FTransform Half(FQuat(0, 0, 1, 0), FVector::ZeroVector);
			for (FTransform& T : Rest) T = T * Half;
			Now = Rest;
		}

		/// The places in people.json say how the figure stands. If the importer has turned or scaled it (its options change from version to version), that is taken back here, so people never lie on the ground or stand there as
		/// tall as an ant; the log says it, because the borders of the mesh and its shadow are better when the import itself is right
		void Straighten(const gl::body::Rig& R, const FString& Who)
		{
			const int32 Hips = Find(gl::body::b_pelvis), Head = Find(gl::body::b_head), Left = Find(gl::body::b_hand), Right = Find(gl::body::b_hand + gl::body::kSide);
			if (Hips < 0 || Head < 0 || Left < 0 || Right < 0) return;
			const auto There = [&R](int32 Which) { return GlCore::Place(R.at[static_cast<std::size_t>(Which)]); };
			const auto Frame = [](const FVector& H, const FVector& T, const FVector& A, const FVector& B) { return FRotationMatrix::MakeFromZX(T - H, B - A).ToQuat(); };
			const FVector A = Rest[Hips].GetLocation(), B = There(gl::body::b_pelvis);
			const double Long = FVector::Dist(Rest[Head].GetLocation(), A), Wanted = FVector::Dist(There(gl::body::b_head), B);
			if (Long < 1.e-4 || Wanted < 1) return;
			const FQuat Turned = Frame(B, There(gl::body::b_head), There(gl::body::b_hand), There(gl::body::b_hand + gl::body::kSide)) * Frame(A, Rest[Head].GetLocation(), Rest[Left].GetLocation(), Rest[Right].GetLocation()).Inverse();
			const double Size = Wanted / Long;
			const FTransform Back(Turned, B - Turned.RotateVector(A * Size), FVector(Size));
			const auto Off = [&](const FTransform& By, int32& Worst)
			{
				double Most = 0;
				for (int32 I = 0; I < Bone.Num(); ++I)
				{
					if (Bone[I] < 0) continue;
					const double D = FVector::Dist(By.TransformPosition(Rest[I].GetLocation()), There(Bone[I]));
					if (D > Most) { Most = D; Worst = I; }
				}
				return Most;
			};
			int32 Which = 0;
			const double As = Off(FTransform::Identity, Which);
			if (As < 1) return;                       // a centimetre: the same figure, a little newer or older than people.json. The rest pose of the mesh counts
			const double Then = Off(Back, Which);
			if (Then < 1 || Then < .2 * As)
			{
				for (FTransform& T : Rest) T = T * Back;
				Now = Rest;
				Mesh->SetBoundsScale(static_cast<float>(FMath::Clamp(3 * Size, 3., 300.)));
				if (First(Who + TEXT(" turned"))) { UE_LOG(LogGlacierLine, Warning, TEXT("theatre: SK_%s was imported turned by %.0f degrees and %.4g times as large as it should be. It is put right while the game runs; better are other options in gl_people.py, old_importer()"), *Who, FMath::RadiansToDegrees(Turned.GetAngle()), 1 / Size); }
			}
			if (Then >= 1 && First(Who + TEXT(" apart"))) UE_LOG(LogGlacierLine, Warning, TEXT("theatre: SK_%s and people.json do not belong together: the bone %s is %.1f cm beside its place"), *Who, *Names[Which].ToString(), FMath::Min(As, Then));
		}

		/// Shift: centimetres seen from the part, by which the whole body stands beside its place
		void Write(const gl::body::Bones& Pose, const FVector& Shift)
		{
			for (int32 I = 0; I < Now.Num(); ++I)
			{
				if (Bone[I] >= 0)
				{
					const std::size_t B = static_cast<std::size_t>(Bone[I]);
					FQuat Q = Turn(Pose.turn[B]) * Rest[I].GetRotation();
					Q.Normalize();
					Now[I] = FTransform(Q, GlCore::Place(Pose.at[B]) + Shift, Rest[I].GetScale3D());
				}
				else if (Up[I] >= 0) Now[I] = Own[I] * Now[Up[I]];
				if (Now[I].ContainsNaN()) return;     // never into the picture: a triangle without a place can stop the graphics card
			}
#if GL_BONES_AT_ONCE
			TArray<FTransform>& Into = Mesh->BoneSpaceTransforms;
			if (Into.Num() != Now.Num()) return;      // the mesh is still being made ready (editor): in a later picture
			for (int32 I = 0; I < Now.Num(); ++I) Into[I] = Up[I] < 0 ? Now[I] : Now[I].GetRelativeTransform(Now[Up[I]]);
			// The part does not notice that its list was written, and its tick may only finish the bones when it knows of something new. This function tells it. The root (always the first) gets once more what it has already
			Mesh->SetBoneTransformByName(Names[0], Now[0], EBoneSpaces::ComponentSpace);
#else
			for (int32 I = 0; I < Now.Num(); ++I) if (Bone[I] >= 0) Mesh->SetBoneTransformByName(Names[I], Now[I], EBoneSpaces::ComponentSpace);
#endif
			// The tick of the part does the rest in the same picture, because it comes late (FGlPerson::FGlPerson). Only the first time it is asked directly, as a USkinnedMeshComponent, where that is public for certain.
			// Never in every picture: finished twice between two pictures, the bones look to the renderer as if they had stood still, and arms and legs that swing leave smears
			if (!bShown) { bShown = true; static_cast<USkinnedMeshComponent*>(Mesh)->RefreshBoneTransforms(nullptr); }
			if (!Twin || !Twin->IsVisible()) return;
#if GL_BONES_AT_ONCE
			if (Twin->BoneSpaceTransforms.Num() != Now.Num()) return;
			Twin->BoneSpaceTransforms = Into;
			if (Neck >= 0) Twin->BoneSpaceTransforms[Neck].SetScale3D(FVector(.001));      // all bones of the head hang on this one
			Twin->SetBoneTransformByName(Names[0], Now[0], EBoneSpaces::ComponentSpace);      // as above: tells its tick that there is something new
#else
			for (int32 I = 0; I < Now.Num(); ++I) if (Bone[I] >= 0) Twin->SetBoneTransformByName(Names[I], Now[I], EBoneSpaces::ComponentSpace);
			for (int32 I = 0; I < Now.Num(); ++I) if (Below(I, Neck)) Twin->SetBoneTransformByName(Names[I], FTransform(Now[Neck].GetRotation(), Now[Neck].GetLocation(), FVector(.001)), EBoneSpaces::ComponentSpace);
#endif
		}

		bool Below(int32 I, int32 Over) const { while (I >= 0 && I != Over) I = Up[I]; return I >= 0; }
	};

	/// who this is. The places at rest come from the mesh itself, because its skin is bound to those
	gl::body::Rig Rig(const gl::Json& People, const FString& Who, FPart& Part)
	{
		const std::string Name = GlCore::Text(Who);
		const bool bListed = People.has(Name);
		gl::body::Rig R = bListed ? gl::body::Rig::from(People[Name]) : gl::body::Rig::make();
		Part.Face();
		if (bListed) Part.Straighten(R, Who);
		else
		{
			const int32 Head = Part.Find(gl::body::b_head);
			const double High = Head < 0 ? 0 : Part.Rest[Head].GetLocation().Z / 100 / R.at[gl::body::b_head].z;
			if (High > .4 && High < 1.4) R = gl::body::Rig::make(R.height * High);
			if (First(Who)) UE_LOG(LogGlacierLine, Warning, TEXT("theatre: %s does not stand in people.json: %.2f m tall by the bones, no age known"), *Who, R.height);
		}
		for (int32 I = 0; I < Part.Bone.Num(); ++I) if (Part.Bone[I] >= 0) R.at[static_cast<std::size_t>(Part.Bone[I])] = GlCore::Metres(Part.Rest[I].GetLocation());
		R.prepare();
		return R;
	}
}

// ------------------------------------------------------------------ what all share
struct FGlCrowd::FBook
{
	gl::body::Moves Moves;
	gl::Json People;
};

FGlCrowd::FGlCrowd() : Book(MakeUnique<FBook>()) {}
FGlCrowd::~FGlCrowd() = default;

void FGlCrowd::Read()
{
	std::vector<std::uint8_t> File;
	std::string Trouble;
	if (!GlCore::Read("moves.bin", File) || !Book->Moves.read(File)) UE_LOG(LogGlacierLine, Error, TEXT("theatre: no moves.bin, or it is broken: people move by formula, not as real ones do"));
	if (!GlCore::Read("people.json", File)) { UE_LOG(LogGlacierLine, Display, TEXT("theatre: no people.json")); }
	else if (!gl::Json::parse(File, Book->People, Trouble)) UE_LOG(LogGlacierLine, Error, TEXT("theatre: people.json: %s"), *GlCore::Text(Trouble));
}

// ------------------------------------------------------------------ one of them
struct FGlPerson::FBody
{
	const FGlCrowd::FBook& Book;
	FPart Part;
	gl::body::Person Person;
	double Phase = 0, Due = 0;                        // so that not all of them are stepped in the same picture; seconds since the last step
	double Back[3] = {0, 0, 0};                       // how far the own body stands beside its place, metres to the right, ahead and up
	double Look = 0; float Open = -1, Told = -1;      // seconds until the next look for a roof; 1: open sky over the head; what the materials know
	bool bBegun = false;

	FBody(const FGlCrowd::FBook& All, const FString& Who, UPoseableMeshComponent& Mesh, uint64 Key)
		: Book(All), Part(Start(Mesh)), Person(Rig(All.People, Who, Part), static_cast<std::uint32_t>(Key ^ (Key >> 32)))
	{
		Phase = static_cast<double>((Key * 2654435761u) % 997u) / 997;
		if (Part.Known < 20) UE_LOG(LogGlacierLine, Error, TEXT("theatre: SK_%s has %d bones, but only %d with names of our people (PEOPLE.md, section 2), so it stands still"), *Who, Part.Bone.Num(), Part.Known);
	}

	static FPart Start(UPoseableMeshComponent& Mesh) { FPart P; P.Read(Mesh); return P; }

	/// rain falls on whoever has no roof over his head: slowly wet, slowly dry again
	void Weather(bool bCarried, const gl::V3& At, const gl::Valley* Ground, double Seconds)
	{
		const bool bFirst = Open < 0;
		Look -= Seconds;
		if (bFirst || Look <= 0)
		{
			Look = .7 + .6 * Phase;
			Open = bCarried || (Ground && Ground->world.ray(At + gl::V3(0, 0, Person.rig().height + .3), gl::V3(0, 0, 1), 30).ok) ? 0.f : 1.f;
		}
		const float Is = bFirst ? Open : Told + (Open - Told) * static_cast<float>(1 - std::exp(-Seconds / (Open > Told ? 15 : 60)));
		if (!bFirst && FMath::Abs(Is - Told) < .01f && FMath::Abs(Open - Told) > .01f) return;      // too small a step to tell: the next one will be larger, since Told stays
		if (Is == Told) return;
		Told = FMath::Abs(Open - Is) < .01f ? Open : Is;
		Part.Mesh->SetCustomPrimitiveDataFloat(Sky, Told);
		if (Part.Twin) Part.Twin->SetCustomPrimitiveDataFloat(Sky, Told);
	}
};

FGlPerson::FGlPerson(const FGlCrowd& Crowd, const FString& Who, UPoseableMeshComponent& Part, uint64 Key) : Body(MakeUnique<FBody>(*Crowd.Book, Who, Part, Key))
{
	// how often the bones move is decided below. Without this the engine keeps back what it believes nobody sees: the own body, or somebody of whom only the shadow or the mirror image is seen
	Part.VisibilityBasedAnimTickOption = EVisibilityBasedAnimTickOption::AlwaysTickPoseAndRefreshBones;
	Part.SetTickGroup(TG_PostUpdateWork);         // after UGlPlay::Tick has written the bones, in the same picture
	// the borders of the mesh are those of the rest pose; an arm that points or a hand on a wheel is outside. gl_people.py makes them larger, this is for a mesh that came in another way
	const FVector Wide = Part.GetSkinnedAsset() ? Part.GetSkinnedAsset()->GetBounds().BoxExtent : FVector(100);
	const double Narrow = FMath::Min(Wide.X, Wide.Y);
	if (Narrow > 5 && Narrow < 60) Part.SetBoundsScale(static_cast<float>(FMath::Max(static_cast<double>(Part.BoundsScale), FMath::Min(75 / Narrow, 3.))));
}

FGlPerson::~FGlPerson() = default;

bool FGlPerson::IsAlive() const { return Body->Part.Known >= 20; }

void FGlPerson::Mirror(UPoseableMeshComponent* Headless)
{
	FPart& P = Body->Part;
	P.Twin = Headless;
	if (!Headless) return;
	P.Neck = P.Find(gl::body::b_neck_02);
	if (P.Neck < 0) P.Neck = P.Find(gl::body::b_head);
	Headless->VisibilityBasedAnimTickOption = EVisibilityBasedAnimTickOption::AlwaysTickPoseAndRefreshBones;
	Headless->SetTickGroup(TG_PostUpdateWork);
	Headless->SetBoundsScale(FMath::Max(2.f, P.Mesh->BoundsScale));
	if (Body->Told >= 0) Headless->SetCustomPrimitiveDataFloat(Sky, Body->Told);
}

gl::Pose FGlPerson::Held(const gl::Drawn& Thing, const gl::Drawn& Me) const
{
	return Body->bBegun ? gl::hands::place(Thing, Me, Body->Person.pose) : Thing.at;
}

void FGlPerson::Show(const gl::Drawn& Now, const gl::View& Eye, const gl::Valley* Ground, double Seconds)
{
	FBody& B = *Body;
	if (!IsAlive()) return;
	if (B.Part.Twin && !Now.own) B.Part.Twin->SetVisibility(false);
	const gl::Life& L = Now.life;
	const double Size = Now.size > 0 ? Now.size : 1;

	// ---------------- how often: as large as it is seen, so field glasses bring people nearer
	const gl::V3 Here = GlCore::Metres(B.Part.Mesh->GetComponentLocation()), To = Here - Eye.at;
	const double Way = gl::length(To), Seen = Way * std::tan(FMath::DegreesToRadians(FMath::Clamp(Eye.fov, 5., 150.)) / 2) / .81;
	double Every = Now.own || Seen < Close ? 0 : Seen < Middle ? 1. / 30 : Seen < Distant ? 1. / 15 : .5;
	if (Every < 1. / 15 && !Now.own && Way > 15 && FVector::DotProduct(GlCore::Look(Eye.yaw, Eye.pitch, 0).Vector(), GlCore::Way(To)) < 0) Every = 1. / 15;
	if (Way < 2 * Close || !B.bBegun) B.Weather(Now.on != 0, Here, Ground, Seconds);
	B.Due += Seconds;
	if (B.bBegun && (Seconds <= 0 || B.Due < Every - 1.e-3)) return;
	const double Step = B.Due;
	B.Due = B.bBegun ? 0 : B.Phase * Every;

	// ---------------- what the rules say, in the words of the evaluator. All of it in the frame of Now.at: the valley, or the model of what carries the person
	gl::body::Ask A;
	const gl::Pose& At = Now.at;
	A.at = At.at / Size;
	A.yaw = std::atan2(At.forward.x, At.forward.y);
	const gl::V3 Ahead(std::sin(A.yaw), std::cos(A.yaw), 0), Right(Ahead.y, -Ahead.x, 0);
	const bool bUpright = At.up.z > .99999;
	const auto Way3 = [&](const gl::V3& D) { return bUpright ? D : Ahead * gl::dot(D, At.forward) - Right * gl::dot(D, At.left) + gl::V3(0, 0, gl::dot(D, At.up)); };      // the evaluator stands upright; somebody on a leaning floor is leant by the part
	const auto Point = [&](const gl::V3& P) { return A.at + Way3(P - At.at) / Size; };
	A.act = gl::body::act_named(Now.act);
	A.doing = L.doing.c_str();
	A.looks = L.looks; A.look = Point(L.look);
	A.says = L.says.c_str(); A.said_for = L.said_for; A.say_takes = L.say_takes; A.sounds = L.sounds.c_str();
	A.listens = L.listens;
	A.mood = static_cast<gl::body::Mood>(FMath::Clamp(L.mood, 0, 6));
	for (std::size_t S = 0; S < 2; ++S)
	{
		const gl::Grip& G = L.hold[S];
		A.hold[S] = gl::hands::hold(G, Now, B.Person.pose);      // a place at the ear, at the mouth or under the arm rides on the head or the chest
	}
	if (L.wheel) gl::body::hold_wheel(A, Point(L.hub), Way3(L.axis), L.rim / Size, L.turned);
	A.seat = L.seat / Size;
	A.feet_from = L.feet_from / Size;
	A.feet_to = L.feet_to / Size;
	A.feet_side = L.feet_side / Size;
	A.push = L.push;
	A.beat = L.beat;
	A.free = L.free;

	// ---------------- the ground under each foot
	if (L.uneven && Now.on == 0 && Ground && Seen < Close)
	{
		gl::V3 Slope;
		for (std::size_t S = 0; S < 2; ++S)
		{
			gl::V3 P = B.Person.probe[S] * Size;
			if (!B.bBegun || std::abs(P.x - At.at.x) + std::abs(P.y - At.at.y) > 1.5) P = At.at;
			const gl::Touch T = Ground->world.down(gl::V3(P.x, P.y, At.at.z + Reach), 2 * Reach);
			const bool bFirm = T.ok && T.n.z > .6;
			A.floor[S] = (bFirm ? At.at.z + Reach - T.t : At.at.z) / Size;
			Slope = Slope + (bFirm ? T.n : gl::V3(0, 0, 1));
		}
		A.floor_up = gl::unit(Slope);
		A.uneven = true;
	}

	B.Person.step(B.Book.Moves, A, Step);
	B.bBegun = true;

	// ---------------- the own body: the camera stands over the middle of the feet, but the eyes of somebody who stands are a hand's breadth ahead of that. So the body goes back until both are one, or one would look down into
	// one's own collar. Who sits has the hips on the seat and the hands on the wheel: nothing is moved
	FVector Shift = FVector::ZeroVector;
	if (B.Part.Twin && Now.own)
	{
		const gl::V3 Eyes = (B.Person.pose.at[gl::body::b_eye] + B.Person.pose.at[gl::body::b_eye + gl::body::kSide]) / 2;
		const bool bSits = Now.act.compare(0, 3, "sit") == 0 || Now.act.compare(0, 5, "drive") == 0;
		const double High = GlCore::Metres(B.Part.Mesh->GetComponentTransform().InverseTransformPosition(GlCore::Place(Eye.at))).z - Eyes.z;      // the rules crouch lower than the figure does
		const double Want[3] = {bSits ? 0 : FMath::Clamp(-Eyes.x, -.15, .15), bSits ? 0 : FMath::Clamp(-Eyes.y, -.4, .1), bSits ? 0 : FMath::Clamp(High, -.35, .1)};
		for (int32 K = 0; K < 3; ++K) B.Back[K] += (Want[K] - B.Back[K]) * (B.Part.Twin->IsVisible() ? 1 - std::exp(-Step / .15) : 1);
		Shift = GlCore::Place(gl::V3(B.Back[0], B.Back[1], B.Back[2]));
		const FVector Mine = B.Part.Mesh->GetComponentTransform().TransformPosition(GlCore::Place(Eyes) + Shift);
		B.Part.Twin->SetVisibility(FVector::Dist(Mine, GlCore::Place(Eye.at)) < 45);
	}
	B.Part.Write(B.Person.pose, Shift);
}
