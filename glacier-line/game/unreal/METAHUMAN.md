# The main characters with the heads of MetaHumans

Our people have their own bodies, clothes and movements. Their faces hold at two metres, not at fifty centimetres. This is the way to give eleven of them (jonas, mira, tomas, aylin, nelly, klara, grauholz, kobel, driver, ruedi, sepp) the head of a MetaHuman that has **the shape of our own head**, so everybody stays who he is.

**State: a draft.** Unreal has never run it. The names of the functions come from Epic's documentation as search results show it, so every one is asked for carefully, and the first command (`probe`) writes down what the engine really has. In section 5 stands what is certain and what is a guess. The game works without all of this.

## 1. The way, in four sentences

1. The body with its clothes, hands, hat and glasses stays ours; only head, neck and hair come from the MetaHuman. A whole MetaHuman would need new clothes for everybody, and our hats, ropes and hands on the wheel would no longer fit.
2. The script takes the skin of head and neck out of `people/<who>.fbx`, gives it to MetaHuman Creator as a target ("conform", since 5.8 for meshes of any structure), chooses skin, eyes, hair, asks Epic for the joints and the pictures, and assembles.
3. It also makes our figure once more (`SK_<who>_mh`), with the skin of the head in the slot `mouth`, so the game can hide our whole head by its slots.
4. In the game our own bones move neck and head of the MetaHuman, and 49 curves (`CTRL_expressions_...`), reckoned from what our face does, move lips, lids, eyes and brows.

## 2. What must be installed (by hand, once per PC)

1. Epic Games Launcher, signed in. Unreal Engine 5.9, arrow beside Launch, **Options**, tick **MetaHuman Creator Core Data**, Apply. About 6 GB to load; one report speaks of 16 GB and 35 GB of free disk. [1] [2] [3]
2. Switch the plugin on. For a try without changing the project: start the editor with `-EnablePlugins=MetaHumanCharacter`. For good (the finished game needs the last two as well) in `GlacierLine.uproject` under `Plugins`:

        { "Name": "MetaHumanCharacter", "Enabled": true, "Optional": true },
        { "Name": "RigLogic", "Enabled": true },
        { "Name": "HairStrands", "Enabled": true }

   If the engine says that it does not know one of the names: Edit, Plugins, search "MetaHuman Creator", tick, start again; `probe` prints the .uplugin files with the right names.
3. A computer with 32 GB of memory or more, 16 cores, a card with at least 8 GB: that is what Epic advises for making them [4]. With 32 GB let Windows have a page file of 64 GB. [5]
4. An account at Epic (free). **At the first request the editor opens a window for signing in. That is the only thing nobody can do for the owner**; it also is why making them does not work without a window. [6]

## 3. The steps on the PC, in this order

1. First everything of `README.md` up to `gl_setup.py people`: the script needs `SK_<who>`.
2. Open the editor. Box "Cmd" at the foot of the window: `py gl_metahuman.py probe`. Read `Saved/gl_metahuman_probe.txt`: all classes and functions, the presets, the whole wardrobe, and the text of Epic's own examples (`example_conform_head.py`, `example_add_grooms.py`, `example_add_clothing.py`, `example_conform_from_identity.py`). **Where the examples do something differently from `gl_metahuman.py`, the examples are right**: compare `shape`, `hair`, `colours` and `assemble` with them.
3. `py gl_metahuman.py make jonas local`: only shape, skin, eyes and hair, without Epic's servers. Open `/Game/World/MetaHuman/MH_jonas` and look. `Saved/MetaHuman/jonas_ours.png` is the picture in which it looked for eyes and lips. `Saved/gl_metahuman.json` says of every step whether it went and what was found.
4. Wishes into `Saved/gl_metahuman_wishes.json`, with names out of the wardrobe list: `{"jonas": {"hair": ["WI_Hair_S_Messy"], "page": 3, "u": 0.4, "v": 0.6}}`. `page` is the number of the skin; it decides about wrinkles and pores, so try it first for nelly, ruedi, sepp, grauholz.
5. `py gl_metahuman.py make jonas again`: the whole way. The window for signing in appears. Then `py gl_metahuman.py look jonas` and look at the two pictures from 40 cm.
6. **If the shape fails** (step "shape of our head" is not done; then nothing is sent to Epic): in the character's window the tool Conform, import from mesh, does the same by hand in some five minutes per person. `py gl_metahuman.py make jonas preset anyway` begins with one of Epic's faces instead: a good face, but not ours.
7. `py gl_metahuman.py make all`. Every assembly keeps 5 to 18 GB of memory until the editor is closed [7]. The script stops at 80 % and says how to go on after a new start. What is ready is left alone.
8. Apply the patch of section 7, build, play. In the console `gl.MetaHumans 0` before somebody is seen shows our own faces for comparison.

If something was assembled since the editor was started, it cannot be thrown away [7]: close it, open it, then `again`.

## 4. What comes out, and what it costs

- `/Game/World/MetaHuman/MH_<who>` (the character to work on), `BP_<who>` (assembled: face mesh, body mesh, hair, brows, lashes; only the face and what hangs on it is used), `<who>/...`, `Common/...`, `SK_<who>_mh`.
- Kind "UE Optimized", quality High; the word `cine` takes "UE Cine" with its largest pictures. Both have hair as strands and as cards; up to about 50 000 points of strands or 30 000 of cards for the nearest copy. [8]
- Money: nothing extra. MetaHumans fall under the licence of Unreal Engine: free below the threshold of revenue, games pay the usual 5 % above one million dollars per product. The numbers of 2026 (one report names 10 million for the free use by companies) must be read in the licence itself before selling. [9] [10] [11]
- They may be used in a game that is sold. The notice about Unreal that every Unreal game carries is needed; a mark of its own for MetaHumans was not found. [9]
- AI: older terms forbade to train AI with MetaHumans; since October 2026 Epic is said to leave it to the user [12]. It does not concern us: nothing is trained and nothing of AI runs in the game; our lips come from recorded voices and their text.
- Time, estimated: assembling about 2 minutes per person (one report [13]), joints and pictures by Epic some minutes, choosing hair and skin by eye the most: half a day at most for eleven, one to two hours if the shape works at once.
- Card, only from blogs, not measured [14]: a head with strands 2 to 6 ms of a picture, its pictures 200 to 400 MB. Six to ten heads near the camera with strands are too much even for a strong card at 60 pictures per second; three or four are right. The copies for the distance switch by themselves. If it is too slow: `r.HairStrands.Strands 0` shows cards instead.

## 5. Certain, likely, guess

**Certain as far as it can be from here** (named in Epic's documentation, read only as excerpts in search results): the subsystem `unreal.MetaHumanCharacterEditorSubsystem`; `try_add_object_to_edit`, `remove_object_from_edit`; `get_body_constraints` / `set_body_constraints` / `commit_body_state`; `commit_skin_settings`, `commit_eyes_settings`; `get_mesh_data_for_conforming(mesh)`, `track_face_landmarks_from_image(pixels, width, height)`, `conform_to_target_meshes(character, key, params)`; `ConformTargetParams` with mesh, curves, camera, size of the picture, `auto_solve`; `import_from_template` and `fit_state_to_target_vertices` only for meshes with the structure of a MetaHuman (ours has another); `request_auto_rigging` with `blocking`, `report_progress`, `rig_type`; `request_texture_sources`; `build_meta_human` with `pipeline_type`, `pipeline_quality`, `absolute_build_path`, `common_folder_path`, `name_override`; `character.internal_collection.try_add_item_from_wardrobe_item(slot, item)`, `default_instance.try_add_slot_selection`, `set_single_slot_selection`. [6] [15] [16] [17]
Both requests go to Epic's servers and need the account. [6]

**Likely** (reports of users, or known from older versions): the pictures of the skin fail until the request for the joints has signed in [13]; the finder of faces fails when the head is not at a natural height and size, and likes an evenly lit picture [18]; 258 raw controls with names `CTRL_expressions_<name>` [19]; the face mesh carries a blueprint `ABP_Face_PostProcess` that reads these curves and runs RigLogic [20]; a face that follows the body with SetLeaderPoseComponent hangs beside it or gets the wrong size [21], and its own animation is not reckoned then: therefore the patch does not use it; `FBlendedCurve::Set(FName, float)`.

**Guess** (to be compared with `probe`): the names inside `ConformTargetMesh` and `MetaHumanCharacterTargetMeshKey` (the script looks for "vert", "triang", "head" in them); the factory `MetaHumanCharacterFactoryNew`; `estimate_skin_tone` (if it is missing, the colour of the skin stays as it comes); the names of slots besides `Hair`; the words for the hair and the names of the presets; how the colour of the hair is reached (`get_instance_parameters`); hue and lightness of the irises; at which angle `eyeLook...` and `jawOpen` are 1 (0.70, 0.52, 0.60 and 0.42 radians in the patch); that the bib of the MetaHuman does not come through the shirt when it is made 6 % smaller there.

## 6. Why the face is driven like this

| way | what speaks for or against it |
|---|---|
| **small animation class in C++ (taken)** | bones of neck and head plus the curves go into the pose; the blueprint of the mesh does all the rest: joints, corrections, wrinkles. No blueprint of our own, nothing to click |
| SetLeaderPoseComponent | the face takes the bones of the body, but its own curves are no longer reckoned |
| morph targets (`SetMorphTarget`) | they are only the fine part of an expression; the joints would stand still |
| UPoseableMeshComponent as for our figures | the several hundred joints would have to be written by us, without RigLogic; kept as the way out if the first one fails: measure the joints once per curve in the editor and mix them |
| Control Rig, Live Link | made for the editor and for recordings; more parts that can fail |

The curves used: `jawOpen`; `mouthLipsTogether`, `mouthPress`, `mouthFunnel`, `mouthLipsPurse` with UL UR DL DR; `mouthCornerPull`, `mouthCornerDepress`, `mouthStretch`, `mouthLowerLipDepress`, `mouthUpperLipRaise`, `mouthLowerLipBite`, `eyeBlink`, `eyeCheekRaise`, `eyeLookLeft/Right/Up/Down`, `browRaiseIn`, `browRaiseOuter`, `browDown`, `browLateral` with L and R. Sounds: a = jaw; m b p = lips together and pressed; o u w = funnel and purse; e i s = stretch; f v = lower lip under the teeth. A wrong name does no harm, its part of the face only stays still: compare them with the list of curves of the skeleton of the face.

**Tests on the PC, in this order:** head on the neck without a step at the collar; lids shut fully when blinking (`eyeBlink`); both eyes look at the player from left and right (if they look away, exchange `eyeLookLeft` and `eyeLookRight`); lips meet at m, b, p; nobody has two heads or none from afar; the shirt is whole at the collar; the memory with six people in the café.

## 7. The patch

Two new files (`GlFace.h`, `GlFace.cpp`) and changes in `GlPerson` and `GlTheatre`. Not typed in. The whole project with this patch was compiled and linked here with g++ against the stand-ins of `unreal/test`, as editor and as game, without errors or warnings. Four small things were added to a copy of the stand-ins for it (`FAnimInstanceProxy`, `FPoseContext`, `GetNumLODs`, `ShowMaterialSection`; Unreal has them itself), so `test/build.sh` needs the same additions. That says nothing about whether Unreal has them in exactly this form: neither built nor seen there. No new module is needed in `GlacierLine.Build.cs`. Save the block as `mh.patch`, then either from the root of the repository `git apply --directory=glacier-line/game/unreal mh.patch`, or in the folder `unreal` `patch -p1 < mh.patch`. It fits the files as they stood on 28 December 2026; if they have changed since, the few places in `GlTheatre.cpp` are easily put in by hand.

```diff
--- a/Source/GlacierLine/GlFace.h
+++ b/Source/GlacierLine/GlFace.h
@@ -0,0 +1,23 @@
+// Gives a mesh the bones and the curves that somebody else has written into it. The face of a MetaHuman needs no more: the blueprint that belongs to its mesh (post process) reads the curves and moves the several hundred joints of the face
+#pragma once
+
+#include "CoreMinimal.h"
+#include "Animation/AnimInstance.h"
+#include "GlFace.generated.h"
+
+struct FAnimInstanceProxy;
+
+UCLASS(Transient, NotBlueprintable)
+class UGlFaceAnim : public UAnimInstance
+{
+	GENERATED_BODY()
+
+public:
+	TArray<FTransform> Local;                         // for every bone of the mesh its place seen from the parent
+	TArray<bool> Ours;                                // false: this bone keeps its rest pose
+	TArray<TPair<FName, float>> Curves;
+
+protected:
+	virtual FAnimInstanceProxy* CreateAnimInstanceProxy() override;
+	virtual void DestroyAnimInstanceProxy(FAnimInstanceProxy* Proxy) override;
+};
--- a/Source/GlacierLine/GlFace.cpp
+++ b/Source/GlacierLine/GlFace.cpp
@@ -0,0 +1,43 @@
+#include "GlFace.h"
+
+#include "Animation/AnimInstanceProxy.h"
+#include "Animation/AnimNodeBase.h"
+#include "BonePose.h"
+
+namespace
+{
+	/// the half of it that works beside the game thread: it has a copy of its own
+	struct FGlFaceProxy : public FAnimInstanceProxy
+	{
+		explicit FGlFaceProxy(UAnimInstance* Instance) : FAnimInstanceProxy(Instance) {}
+
+		virtual void PreUpdate(UAnimInstance* Instance, float Seconds) override
+		{
+			FAnimInstanceProxy::PreUpdate(Instance, Seconds);
+			const UGlFaceAnim* Face = static_cast<const UGlFaceAnim*>(Instance);
+			Local = Face->Local;
+			Ours = Face->Ours;
+			Curves = Face->Curves;
+		}
+
+		virtual bool Evaluate(FPoseContext& Output) override
+		{
+			Output.ResetToRefPose();
+			const FBoneContainer& Bones = Output.Pose.GetBoneContainer();
+			for (const FCompactPoseBoneIndex Bone : Output.Pose.ForEachBoneIndex())
+			{
+				const int32 I = Bones.MakeMeshPoseIndex(Bone).GetInt();      // a farther copy of the mesh has fewer bones
+				if (Ours.IsValidIndex(I) && Ours[I] && Local.IsValidIndex(I)) Output.Pose[Bone] = Local[I];
+			}
+			for (const TPair<FName, float>& C : Curves) Output.Curve.Set(C.Key, C.Value);
+			return true;
+		}
+
+		TArray<FTransform> Local;
+		TArray<bool> Ours;
+		TArray<TPair<FName, float>> Curves;
+	};
+}
+
+FAnimInstanceProxy* UGlFaceAnim::CreateAnimInstanceProxy() { return new FGlFaceProxy(this); }
+void UGlFaceAnim::DestroyAnimInstanceProxy(FAnimInstanceProxy* Proxy) { delete Proxy; }
--- a/Source/GlacierLine/GlPerson.h
+++ b/Source/GlacierLine/GlPerson.h
@@ -6,6 +6,7 @@
 #include "CoreMinimal.h"
 #include "Templates/UniquePtr.h"
 
+class AActor;
 class UPoseableMeshComponent;
 namespace gl { struct Drawn; struct Valley; struct View; }
 
@@ -39,6 +40,8 @@
 	/// What one sees of oneself: the same figure once more, whose head and neck are drawn together into a point, so the camera can stand where the eyes are. It follows every bone, and is only seen while the camera really is
 	/// at the eyes of this body (not while it is still on its way into a seat, or up at the lookout for the last picture). It lives longer than this; null: no longer
 	void Mirror(UPoseableMeshComponent* Headless);
+	/// The head of a MetaHuman takes the place of ours: Actor is its assembled blueprint, of which only the face and the hair are used, and the figure is SK_<who>_mh. It lives longer than this
+	void Head(AActor& MetaHuman);
 
 private:
 	struct FBody;
--- a/Source/GlacierLine/GlPerson.cpp
+++ b/Source/GlacierLine/GlPerson.cpp
@@ -1,6 +1,9 @@
 #include "GlPerson.h"
 
 #include "GlacierLine.h"
+#include "GlFace.h"
+#include "Components/SkeletalMeshComponent.h"
+#include "GameFramework/Actor.h"
 #include "Components/PoseableMeshComponent.h"
 #include "Engine/SkinnedAsset.h"
 #include "ReferenceSkeleton.h"
@@ -203,6 +206,130 @@
 		bool Below(int32 I, int32 Over) const { while (I >= 0 && I != Over) I = Up[I]; return I >= 0; }
 	};
 
+	/// the head of a MetaHuman on one of our bodies. Its mesh hangs on the part of ours; bones that both have (spine, neck, head) move it as if its skin had always been bound to ours, and the face gets curves
+	struct FHead
+	{
+		AActor* Actor = nullptr;
+		USkeletalMeshComponent* Mesh = nullptr;
+		UGlFaceAnim* Anim = nullptr;
+		TArray<int32> Up, Bone;
+		TArray<FTransform> Own, Rest, Now;
+		FVector Lift = FVector::ZeroVector;           // from its eyes to ours, at rest
+
+		bool Read(AActor& MetaHuman, const FPart& Ours)
+		{
+			Actor = &MetaHuman;
+			TArray<UActorComponent*> All;
+			MetaHuman.GetComponents(All);
+			for (UActorComponent* C : All)
+			{
+				USkeletalMeshComponent* S = Cast<USkeletalMeshComponent>(C);
+				if (S && !Mesh && S->GetName().StartsWith(TEXT("Face"))) Mesh = S;
+				else if (S) { S->SetVisibility(false); S->SetCastShadow(false); S->SetComponentTickEnabled(false); }      // its body: ours is the one with the clothes
+				else if (C->GetClass()->GetName().Contains(TEXT("LODSync"))) C->DestroyComponent();                       // it would choose by the body that nobody sees
+			}
+			const USkinnedAsset* Asset = Mesh ? Mesh->GetSkinnedAsset() : nullptr;
+			if (!Asset) return false;
+			const FReferenceSkeleton& Skeleton = Asset->GetRefSkeleton();
+			int32 Known = 0, Left = INDEX_NONE, Right = INDEX_NONE;
+			for (int32 I = 0; I < Skeleton.GetNum(); ++I)
+			{
+				const FString Name = Skeleton.GetBoneName(I).ToString().ToLower();
+				const int32 Over = Skeleton.GetParentIndex(I), Which = gl::body::bone_number(GlCore::Text(Name));
+				Up.Add(Over);
+				Bone.Add(Which >= 0 && Ours.Find(Which) >= 0 ? Which : INDEX_NONE);
+				Own.Add(Skeleton.GetRefBonePose()[I]);
+				Rest.Add(Over < 0 ? Own[I] : Own[I] * Rest[Over]);
+				if (Bone[I] >= 0) ++Known;
+				if (Name == TEXT("facial_l_eye")) Left = I;
+				if (Name == TEXT("facial_r_eye")) Right = I;
+			}
+			const int32 Mine = Ours.Find(gl::body::b_eye), Other = Ours.Find(gl::body::b_eye + gl::body::kSide);
+			if (Left < 0 || Right < 0 || Mine < 0 || Other < 0 || Bone.IndexOfByKey(static_cast<int32>(gl::body::b_head)) < 0) return false;
+			Lift = (Ours.Rest[Mine].GetLocation() + Ours.Rest[Other].GetLocation() - Rest[Left].GetLocation() - Rest[Right].GetLocation()) / 2;
+			Now = Rest;
+			Mesh->AttachToComponent(Ours.Mesh, FAttachmentTransformRules::SnapToTargetNotIncludingScale);
+			Mesh->SetAnimInstanceClass(UGlFaceAnim::StaticClass());
+			Mesh->VisibilityBasedAnimTickOption = EVisibilityBasedAnimTickOption::AlwaysTickPoseAndRefreshBones;
+			Mesh->SetTickGroup(TG_PostUpdateWork);
+			Mesh->SetBoundsScale(2);
+			Anim = Cast<UGlFaceAnim>(Mesh->GetAnimInstance());
+			return Anim && Known > 2;
+		}
+
+		void Write(const gl::body::Person& Person, const FPart& Ours, const FVector& Shift)
+		{
+			if (!Anim) return;
+			Anim->Local.SetNum(Now.Num());
+			Anim->Ours.SetNum(Now.Num());
+			for (int32 I = 0; I < Now.Num(); ++I)
+			{
+				const int32 B = Bone[I];
+				Anim->Ours[I] = B >= 0;
+				if (B < 0) { Now[I] = Up[I] < 0 ? Own[I] : Own[I] * Now[Up[I]]; continue; }
+				const FQuat Q = Turn(Person.pose.turn[static_cast<std::size_t>(B)]);
+				FQuat Whole = Q * Rest[I].GetRotation();
+				Whole.Normalize();
+				const FVector Arm = Rest[I].GetLocation() + Lift - Ours.Rest[Ours.Find(B)].GetLocation();
+				// what lies under the shirt draws back a little, so it never comes through the cloth
+				const double Size = B == gl::body::b_neck_01 || B == gl::body::b_neck_02 || B == gl::body::b_head ? 1 : .94;
+				Now[I] = FTransform(Whole, GlCore::Place(Person.pose.at[static_cast<std::size_t>(B)]) + Q.RotateVector(Arm) + Shift, FVector(Size));
+				if (Now[I].ContainsNaN()) return;
+				Anim->Local[I] = Up[I] < 0 ? Now[I] : Now[I].GetRelativeTransform(Now[Up[I]]);
+			}
+			Speak(Person);
+		}
+
+		/// What our own face does with its bones, said in the curves of a MetaHuman (0 to 1). The numbers divide by what our bones do at most, see face() in core/gl_body.h
+		void Speak(const gl::body::Person& Person)
+		{
+			namespace b = gl::body;
+			const auto& Pose = Person.pose;
+			const gl::Quat Back = b::inv(Pose.turn[b::b_head]);
+			const double Size = FMath::Max(.5, Person.rig().face);
+			const auto Off = [&](int B) { const std::size_t K = static_cast<std::size_t>(B); return (Back.turn(Pose.at[K] - Pose.at[b::b_head]) - Person.rig().bone(B, b::b_head)) / Size; };
+			const auto Nod = [&](int B) { const gl::Quat Q = Back * Pose.turn[static_cast<std::size_t>(B)]; return 2 * std::atan2(Q.x, Q.w); };
+			TArray<TPair<FName, float>>& C = Anim->Curves;
+			C.Reset();
+			const auto Put = [&C](const TCHAR* Name, double Value) { C.Emplace(FName(*(FString(TEXT("CTRL_expressions_")) + Name)), static_cast<float>(FMath::Clamp(Value, 0., 1.))); };
+			const auto Lips = [&Put](const FString& Name, double Value) { for (const TCHAR* Part : {TEXT("UL"), TEXT("UR"), TEXT("DL"), TEXT("DR")}) Put(*(Name + Part), Value); };
+
+			const double Jaw = FMath::Max(0., -Nod(b::b_jaw) / .42), Shut = Person.mouth.shut, Round = FMath::Max(0., -Person.mouth.wide), Wide = FMath::Max(0., Person.mouth.wide);
+			Put(TEXT("jawOpen"), Jaw);
+			Lips(TEXT("mouthLipsTogether"), FMath::Min(1., Jaw * 1.2) * Shut);      // m b p: the lips meet although the jaw hangs
+			Lips(TEXT("mouthPress"), .35 * Shut);
+			Lips(TEXT("mouthFunnel"), .55 * Round);
+			Lips(TEXT("mouthLipsPurse"), .65 * Round);
+			for (int S = 0; S < 2; ++S)
+			{
+				const int D = S * b::kSide;
+				const double K = S ? 1 : -1;
+				const FString End = S ? TEXT("R") : TEXT("L");
+				const auto Side = [&](const TCHAR* Name, double Value) { Put(*(Name + End), Value); };
+				const double Smile = Off(b::b_cheek + D).z / .0068, Frown = -K * Off(b::b_brow_in + D).x / .0042, In = (Off(b::b_brow_in + D).z + .0036 * Frown) / .0066, Out = Off(b::b_brow_out + D).z / .0050;
+				Side(TEXT("mouthCornerPull"), .8 * Smile);
+				Side(TEXT("mouthCornerDepress"), -.6 * Smile);
+				Side(TEXT("eyeCheekRaise"), .45 * Smile);
+				Side(TEXT("mouthStretch"), .35 * Wide);
+				Side(TEXT("mouthLowerLipDepress"), .35 * Jaw * (1 - Shut));
+				Side(TEXT("mouthUpperLipRaise"), .15 * Jaw * (1 - Shut));
+				Side(TEXT("mouthLowerLipBite"), .6 * Person.mouth.tuck);              // f v
+				Side(TEXT("browRaiseIn"), .7 * In);
+				Side(TEXT("browRaiseOuter"), .7 * Out);
+				Side(TEXT("browDown"), .8 * Frown);
+				Side(TEXT("browLateral"), .5 * Frown);
+				const gl::V3 Look = (Back * Pose.turn[static_cast<std::size_t>(b::b_eye + D)]).turn(gl::V3(0, 1, 0));
+				const double Yaw = std::atan2(Look.x, Look.y), Pitch = std::asin(FMath::Clamp(Look.z, -1., 1.));
+				Side(TEXT("eyeLookRight"), Yaw / .70);
+				Side(TEXT("eyeLookLeft"), -Yaw / .70);
+				Side(TEXT("eyeLookUp"), Pitch / .52);
+				Side(TEXT("eyeLookDown"), -Pitch / .60);
+				const double Follow = Pitch * (Pitch < 0 ? .72 : .80), Lid = Nod(b::b_lid_up + D);
+				Side(TEXT("eyeBlink"), ((Follow - Lid) / FMath::Max(.2, Follow + Person.rig().lid) - .19) / .81);      // .19: how far our lids hang with open eyes; those of a MetaHuman have that already
+			}
+		}
+	};
+
 	/// who this is. The places at rest come from the mesh itself, because its skin is bound to those
 	gl::body::Rig Rig(const gl::Json& People, const FString& Who, FPart& Part)
 	{
@@ -248,6 +375,7 @@
 {
 	const FGlCrowd::FBook& Book;
 	FPart Part;
+	TUniquePtr<FHead> Head;                           // or null: the face is ours
 	gl::body::Person Person;
 	double Phase = 0, Due = 0;                        // so that not all of them are stepped in the same picture; seconds since the last step
 	double Back[3] = {0, 0, 0};                       // how far the own body stands beside its place, metres to the right, ahead and up
@@ -310,10 +438,28 @@
 	if (Body->Told >= 0) Headless->SetCustomPrimitiveDataFloat(Sky, Body->Told);
 }
 
+void FGlPerson::Head(AActor& MetaHuman)
+{
+	TUniquePtr<FHead> New = MakeUnique<FHead>();
+	if (!New->Read(MetaHuman, Body->Part))
+	{
+		UE_LOG(LogGlacierLine, Error, TEXT("theatre: %s has no face with the bones of a MetaHuman, so this person has none"), *MetaHuman.GetName());
+		return;
+	}
+	Body->Head = MoveTemp(New);
+	// our own head: the slots that gl_metahuman.py has gathered it in
+	UPoseableMeshComponent* Mesh = Body->Part.Mesh;
+	const TArray<FName> Slots = Mesh->GetMaterialSlotNames();
+	for (int32 I = 0; I < Slots.Num(); ++I)
+		for (const TCHAR* Name : {TEXT("eyes"), TEXT("lashes"), TEXT("mouth"), TEXT("hair"), TEXT("brows")})
+			if (Slots[I] == FName(Name)) for (int32 Copy = 0; Copy < Mesh->GetNumLODs(); ++Copy) Mesh->ShowMaterialSection(I, I, false, Copy);
+}
+
 void FGlPerson::Show(const gl::Drawn& Now, const gl::View& Eye, const gl::Valley* Ground, double Seconds)
 {
 	FBody& B = *Body;
 	if (!IsAlive()) return;
+	if (B.Head) B.Head->Actor->SetActorHiddenInGame(!B.Part.Mesh->IsVisible());
 	if (B.Part.Twin && !Now.own) B.Part.Twin->SetVisibility(false);
 	const gl::Life& L = Now.life;
 	const double Size = Now.size > 0 ? Now.size : 1;
@@ -389,4 +535,5 @@
 		B.Part.Twin->SetVisibility(FVector::Dist(Mine, GlCore::Place(Eye.at)) < 45);
 	}
 	B.Part.Write(B.Person.pose, Shift);
+	if (B.Head) B.Head->Write(B.Person, B.Part, Shift);
 }
--- a/Source/GlacierLine/GlTheatre.cpp
+++ b/Source/GlacierLine/GlTheatre.cpp
@@ -13,6 +13,8 @@
 #include "Engine/Scene.h"
 #include "Engine/SkeletalMesh.h"
 #include "Engine/StaticMesh.h"
+#include "Engine/World.h"
+#include "GameFramework/Actor.h"
 #include "HAL/IConsoleManager.h"
 #include "HAL/PlatformTime.h"
 #include "Materials/MaterialInstanceDynamic.h"
@@ -34,6 +36,7 @@
 
 	TAutoConsoleVariable<int32> Living(TEXT("gl.People"), 1, TEXT("People with bones (SK_...) live: 1 yes, 0 no, then the standing figures are drawn. Read when somebody is seen for the first time"));
 
+	TAutoConsoleVariable<int32> MetaHumans(TEXT("gl.MetaHumans"), 1, TEXT("Main characters have the heads of METAHUMAN.md: 1 yes, 0 no. Read when somebody is seen for the first time"));
 	TAutoConsoleVariable<int32> OwnBody(TEXT("gl.Body"), 1, TEXT("What one sees of oneself in the first person view: 1 the own body with its hands, without its head; 0 nothing, only the shadow"));
 
 	/// glass that glows while a lamp burns: the material, which bits of gl::Drawn::lamps light it, its parameter, and what that is worth switched off, burning and with the brake lamps on.
@@ -56,6 +59,7 @@
 	struct FBody
 	{
 		UStaticMesh* Solid = nullptr; UStaticMesh* Glass = nullptr;
+		UClass* Head = nullptr; USkeletalMesh* Neck = nullptr;      // the MetaHuman whose head he has (METAHUMAN.md), and the figure without its own
 		USkeletalMesh* Skin = nullptr;                // somebody with bones: GlPerson moves them, for every movement the same mesh
 		float Far = 0;                                // centimetres. Small things are not drawn beyond, 0: always
 		TArray<TPair<int32, int32>> Glows;            // number of the material, line in Lamps
@@ -69,6 +73,7 @@
 		const FBody* Body = nullptr;
 		UMeshComponent* Main = nullptr; UStaticMeshComponent* Glass = nullptr;
 		TUniquePtr<FGlPerson> Person;                 // what lives in Main, if Body->Skin
+		AActor* Head = nullptr;                       // the MetaHuman whose head Person has
 		UPoseableMeshComponent* Twin = nullptr;       // the own body without its head. It hangs on Main; GlPerson says when it is seen
 		USceneComponent* Carrier = nullptr;           // the part it hangs on now
 		gl::Pose At; double Size = 0;                 // where Main was put last; Size 0: nowhere yet
@@ -155,6 +160,11 @@
 		if (bPerson)
 		{
 			if (Living.GetValueOnGameThread() != 0) B.Skin = Keep(Find<USkeletalMesh>(FString::Printf(TEXT("/Game/World/People/SK_%s.SK_%s"), *Who(Model), *Who(Model))));
+			if (B.Skin && MetaHumans.GetValueOnGameThread() != 0)
+			{
+				B.Head = Keep(Find<UClass>(FString::Printf(TEXT("/Game/World/MetaHuman/BP_%s.BP_%s_C"), *Who(Model), *Who(Model))));
+				B.Neck = Keep(Find<USkeletalMesh>(FString::Printf(TEXT("/Game/World/MetaHuman/SK_%s_mh.SK_%s_mh"), *Who(Model), *Who(Model))));
+			}
 			if (B.Skin) return &Bodies.emplace(Model, B).first->second;
 			B.Solid = Keep(Find<UStaticMesh>(GlCore::Model(Model + "_" + Act)));
 		}
@@ -270,6 +280,8 @@
 		if (T.Main) for (auto& Other : Things) if (Other.second.Carrier == T.Main) Other.second.Carrier = nullptr;
 		T.Person.Reset();
 		Destroy(T.Glass);
+		if (T.Head) T.Head->Destroy();
+		T.Head = nullptr;
 		Destroy(T.Twin);
 		Destroy(T.Main);
 		T.Main = nullptr; T.Glass = nullptr; T.Twin = nullptr; T.Carrier = nullptr;
@@ -291,10 +303,19 @@
 		if (New->Skin)
 		{
 			UPoseableMeshComponent* Part = MakeMesh<UPoseableMeshComponent>(Me.RootComponent, At);
-			Part->SetSkinnedAssetAndUpdate(New->Skin);
+			const bool bHead = New->Head && New->Neck && !D.own;      // oneself is only seen as a shadow and without a head
+			Part->SetSkinnedAssetAndUpdate(bHead ? New->Neck : New->Skin);
 			Part->RegisterComponent();
 			T.Main = Part;
 			T.Person = MakeUnique<FGlPerson>(Crowd, Who(D.model), *Part, D.key);
+			if (bHead)
+			{
+				FActorSpawnParameters How;
+				How.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
+				How.ObjectFlags |= RF_Transient;
+				T.Head = Me.GetWorld()->SpawnActor(New->Head, &FVector::ZeroVector, &FRotator::ZeroRotator, How);
+				if (T.Head) { T.Head->SetActorEnableCollision(false); T.Person->Head(*T.Head); }
+			}
 			return;
 		}
 		UStaticMeshComponent* Part = static_cast<UStaticMeshComponent*>(T.Main);
```

## 8. Links

1. https://dev.epicgames.com/documentation/metahuman/getting-started-with-metahuman-creator-in-unreal-engine
2. https://github.com/aaronson2012/MagnumOpus/issues/12 (5.75 GB in 5.8.4)
3. https://note.com/arcnel/n/n971d19572962?hl=en (16 GB, 35 GB of free disk)
4. https://dev.epicgames.com/documentation/metahuman/metahuman-hardware-requirements-in-unreal-engine
5. https://forums.unrealengine.com/t/5-6-metahuman-creator-assembly-constant-crashing-memory-limit-reached/2512750
6. https://dev.epicgames.com/documentation/metahuman/metahuman-creator-python-scripting-in-unreal-engine (the most important page: open it on the PC)
7. https://forums.unrealengine.com/t/5-8-4-metahuman-creator-editor-memory-grows-by-5-18-gb-per-scripted-build-and-is-never-released/2848954
8. https://dev.epicgames.com/documentation/metahuman/platform-support-and-lod-specifications-for-metahumans
9. https://www.metahuman.com/license
10. https://wiki.licenseware.io/wiki/unreal-engine-eula-royalties-and-seats/
11. https://ffoolabs.com/en/ai-en/unreal-engine-5-9-release-eula-en/
12. https://www.unrealengine.com/ue-devs-can-now-choose-to-train-ai-models-on-their-projects
13. https://github.com/db-lyon/ue-mcp/issues/1354 and https://github.com/Babon-Innovations-b-v/score/issues/220
14. https://medium.com/@Jamesroha/metahuman-5-6-5-7-pipeline-reference-170d302b078e and https://metahuman-avatar.com/blog/metahuman-game-development-best-practices
15. https://dev.epicgames.com/documentation/unreal-engine/API/Plugins/MetaHumanCharacterEditor/UMetaHumanCharacterEditorSubsyst-
16. https://dev.epicgames.com/documentation/unreal-engine/API/Plugins/MetaHumanCoreTechLib/FConformTargetParams and https://dev.epicgames.com/documentation/unreal-engine/BlueprintAPI/MetaHuman/Conforming/TrackFaceLandmarksfromImage
17. https://dev.epicgames.com/documentation/unreal-engine/API/Plugins/MetaHumanCharacterEditor/FMetaHumanCharacterEditorBuildPa- and https://dev.epicgames.com/documentation/unreal-engine/API/Plugins/MetaHumanCharacterEditor/FMetaHumanCharacterAutoRiggingRe-
18. https://github.com/miahnelson/photo-to-playable-metahuman
19. https://github.com/qsfghjyutr/MetaHuman-DNA-Optimizer and https://virtualfilmer.com/csv-column-headers-for-metahuman-data-face-animation-importer/
20. https://www.typingmind.com/skills/kevinpbuckley-ue-metahuman-animator and https://forums.unrealengine.com/t/metahuman-face-rig-doesnt-attach-to-head/2568375
21. https://forums.unrealengine.com/t/metahuman-face-mesh-detached-from-body-when-using-setleaderposecomponent-in-gasp-no-runtime-retargeting/2710131

Also useful: https://dev.epicgames.com/documentation/metahuman/metahuman-5-8-release-notes-in-unreal-engine, https://dev.epicgames.com/documentation/metahuman/metahuman-5-9-release-notes-in-unreal-engine, https://dev.epicgames.com/documentation/metahuman/skin-material-tools, https://forums.unrealengine.com/t/metahuman-python-api-add-ability-to-edit-metahuman-creator-assets-in-place/2763639 (a rigged character cannot be changed by script: therefore `again` begins anew), https://forums.unrealengine.com/t/ue-5-9-0-metahuman-creator-retains-about-1-gib-of-additional-dedicated-gpu-memory-per-reopen/2885142.
None of these pages could be opened here; what stands above comes from their text in search results.
