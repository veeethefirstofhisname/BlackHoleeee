# When Unreal, the compiler or the picture complains

The project was written and tested without Unreal: with stand-ins for the engine (`test/`), and by eleven
strict readers. Seven of them went through all 2,255 names of the engine that the code uses, one by one.
This page is the list of places where the real 5.9 may still see it differently, and what to write then.
First the log, then this list, then guessing. Logs: `C:\GlacierLine\build.log`, `make.log`, `setup.log`, `report.txt`; the game itself
writes `Saved\Logs\GlacierLine.log` beside the project.

After a repair on another computer: push, and on the PC start the one line of `setup_pc.ps1` again. It
fetches the news, builds, and makes only what is missing.

## 1. The compiler

| What it says, or the name in it | Where | Write instead |
|---|---|---|
| any other warning Cxxxx that comes out of `core/` | `GlCore.h`, list of `#pragma warning(disable : …)` | add the number |
| C4702, unreachable code | both `Build.cs` | `CppCompileWarningSettings.UnreachableCodeWarningLevel = WarningLevel.Off;` in the constructor. Never in the `Target.cs` files: the engine refuses that |
| C4458, C4459 (a local name hides another one) | `GlCore.h` switches both off for every .cpp. If one comes out of a header | the same line `#pragma warning(disable : 4458 4459)` before that header |
| `CppStandard` too old | both `Build.cs` | delete the line `CppStandard = …` |
| `BuildSettingsVersion.Latest`, `EngineIncludeOrderVersion.Latest` | both `Target.cs` | leave `Latest` if it is any way possible, it fits every version. Otherwise by the engine: 5.6 `V5`, `Unreal5_6`; 5.7 `V6`, `Unreal5_7`; 5.8 `V7`, `Unreal5_8`; 5.9 `V8`, `Unreal5_9` |
| wants 14.50 or takes 14.51 | `setup_pc.ps1`, line of `Build.bat` | add `-Compiler=VisualStudio2022` |
| LNK2019 with a name of `Net/Core` or `FUniqueNetId` | `GlacierLine.Build.cs` | add `"NetCore"`, or `"CoreOnline"` |
| `CancelPending` | `GlPlay.cpp` | `GEngine->Exec(&W, TEXT("CANCEL"));`, or `GEngine->SetClientTravel(World, TEXT("?closed"), TRAVEL_Absolute);` |
| `AsyncThread(…, StackSize)`, `TFuture::Reset` | `GlPlay.cpp` | `Async(EAsyncExecution::Thread, …)`, assign an empty `TFuture` |
| a name of `ENetworkFailure` or `ETravelFailure` | `GlPlay.cpp` | delete that `case`, `default` stays |
| `FPlatformProcess::UserSettingsDir` | `Home` in `GlSaves.cpp` | return `FPaths::ProjectSavedDir()`: the games then lie in the project as before |
| `FFileHelper::LoadFileToString`, `SaveStringToFile`, `EEncodingOptions::ForceUTF8WithoutBOM` | `GlSaves.cpp` (`choices.txt`) | the arguments of `Misc/FileHelper.h` of this version; `SaveStringToFile(Text, *File)` alone is enough |
| `OnMouseWheel` "does not override" | `SGlMenu` in `GlHud.cpp` | delete the line: the page of the saved games still moves with the arrow keys |
| `SetGameCameraCutThisFrame` | `GlPlayer.cpp` | `PlayerCameraManager->bGameCameraCutThisFrame = true;` |
| `Destroy()` of a guest's controller does not end the connection | `GlPlayer.cpp`, `Drop` | `if (UNetConnection* Line = GetNetConnection()) Line->Close(ENetCloseResult::Unknown);` with `Engine/NetConnection.h`, `Net/Core/Connection/NetCloseResult.h` and module `NetCore` |
| `PlayDynamicForceFeedback`, `EDynamicForceFeedbackAction` | `GlPlayer.cpp`, `Rumble` | the function is only used if the engine knows it in this form (`requires`); is the enum missing, make `Rumble` empty: only the vibration is lost |
| `RegisterInputPreProcessor(Ear)` is ambiguous | `GlHud.cpp` | `RegisterInputPreProcessor(Ear, 0)` |
| `FSlateFontInfo(File, 20)` | `GlHud.cpp` | `FSlateFontInfo(MakeShared<FStandaloneCompositeFont>(NAME_None, File, EFontHinting::Default, EFontLoadingPolicy::LazyLoad), 20)`, include `Fonts/CompositeFont.h` |
| `B.Emplace(FLinearColor::White, radius)` | `GlHud.cpp` | `B.Add(FSlateRoundedBoxBrush(FSlateColor(FLinearColor::White), radius))` |
| `GetCursorDelta().IsNearlyZero()`, `.SizeSquared()` | `GlHud.cpp` | `FVector2D(Event.GetCursorDelta()).IsNearlyZero()` and so on |
| `GetLocalHostAddr` | `GlHud.cpp` | `TArray<TSharedPtr<FInternetAddr>> All; if (Net->GetLocalAdapterAddresses(All)) …` |
| `bAllowMegaLights` | `GlSky.cpp` | by name, as `ShadowCacheInvalidationBehavior` in `GlWorld.cpp` |
| any `GL_SET(name, …)` | `GlSky.cpp` | leave out that one line |
| `ViewLocationsRenderedLastFrame` | `GlWorld.cpp` | `World->CachedViewInfoRenderedLastFrame[0].ViewToWorld.GetOrigin()` after a look at `.Num()`, or leave it out: only the lamps in the editor window stop following |
| `LoadPackageAsync(FString, delegate, priority)` | `GlWorld.cpp` | `FLoadPackageAsyncOptionalParams` with `CompletionDelegate` and `PackagePriority`, `FPackagePath::FromPackageNameChecked` (`Misc/PackagePath.h`) |
| `InstanceMinDrawDistance` | `GlMeadow.cpp` | by name, as `ShadowCacheInvalidationBehavior` |
| `AddInstances`, `SetCustomDataValue` before the part is registered | `GlMeadow.cpp` | register first |
| `SetNaniteSettings`, `SetAutoComputeLODScreenSize`, `SetAerialPespectiveViewDistanceScale`, `EncryptionKey` | `GlImport.cpp`, `GlSky.cpp`, `GlFriends.cpp` | nothing: the compiler takes the name that is there (`if constexpr (requires …)`). It only works inside a template |
| `BatchBuild(Meshes, true, nullptr, &Errors)` | `GlImport.cpp` | `for (UStaticMesh* M : Meshes) M->Build(true, &Errors);` |
| `HasValidNaniteData` | `GlImport.cpp` | leave the warning out |
| `FinishAllCompilation` | `GlImport.cpp` | `#include "AssetCompilingManager.h"`; if it is gone: `FStaticMeshCompilingManager::Get().FinishAllCompilation();` (`StaticMeshCompiler.h`) |
| `GetExpressionInputForProperty`, `MP_CustomData0/1` | `GlImport.cpp`, `ConnectMaterialInput` | look at `UMaterialEditingLibrary::ConnectMaterialProperty` of this version |
| `bStopWhenOwnerDestroyed` | `GlTheatre.cpp` | leave the line out |
| `BoneSpaceTransforms` (private, or gone) | `GlPerson.cpp`, top | `#define GL_BONES_AT_ONCE 0`: the bones are then written by name, tested as well, a little slower |
| `RefreshBoneTransforms(nullptr)` | `GlPerson.cpp`, `Write` | leave the line out: it is only for the very first picture, afterwards the tick of the part does it (`SetTickGroup(TG_PostUpdateWork)`), because `SetBoneTransformByName` for the root has told it that there is something new |
| `GetRefSkeleton`, `FReferenceSkeleton` | `GlPerson.cpp`, `Read` | `#include "Engine/SkeletalMesh.h"`, `Cast<USkeletalMesh>(Mesh->GetSkinnedAsset())->GetRefSkeleton()` |
| `SetSkinnedAssetAndUpdate` | `GlTheatre.cpp`, `Dress` | `SetSkinnedAsset(…)` before `RegisterComponent()` |
| `PoseableMeshComponent` is gone altogether | `GlTheatre.cpp`, `GlPerson.cpp` | the third way in section 5 |
| C2660 `ImportText_InContainer` does not take 4 arguments | `GlMeadow.cpp`, `GlWorld.cpp`, `GlImport.cpp` | a fifth one: `…, PPF_None, GWarn)`, include `CoreGlobals.h` |
| C2027 undefined type `FInside`, `FBed`, `FState`, `FStage`, `FBuild` out of a `.gen.cpp` | the class that is named | declare in the header `UGlPlay(); UGlPlay(FVTableHelper& Helper); virtual ~UGlPlay();` and write the three into the .cpp, behind the definition of that type |
| `UE_SOURCE_LOCATION` in `UE::Tasks::Launch` | `GlMeadow.cpp`, `GlWorld.cpp` | a plain text: `TEXT("GlMeadow")` |
| C7595, `TCheckedFormatString` | the line that is named | the sign does not fit the value. `*Name` for FString, `*Name.ToString()` for FName, `static_cast<int32>(…)` with `%d` |
| `bOnlyRelevantToOwner` | `GlPlayer.cpp` | delete the line, it only saves a little traffic |
| `GetTickableGameObjectWorld` overrides nothing | `GlPlay.h`, `GlPlay.cpp` | take the `const` away |
| `PreLogin` overrides nothing | `GlPlayer.h`, `GlPlayer.cpp` | copy the declaration out of `GameFramework/GameModeBase.h` of the installed engine |
| `SetShowMouseCursor` | `GlPlayer.cpp` | `bShowMouseCursor = bWants;` |
| `GetMaterial` of the clouds | `GlSky.cpp` | `Clouds->Material` |
| C2248, a member of a light, the fog, the sky or a part is private | `GlSky.cpp`, `GlMeadow.cpp` | the function with `Set` in front: `SetIntensity`, `SetLightColor`, `SetAtmosphereSunLight`, `SetFogHeightFalloff`, `SetAffectDynamicIndirectLighting`, `SetVisibleInRayTracing`, `SetBoundsScale` |
| `IsCompiling` | `GlWorld.cpp` | leave the line out: only the editor stands still a little longer the first time |
| `Duration`, `bLooping`, `VirtualizationMode` of a sound | `GlTheatre.cpp`, `GlPlay.cpp` | read with `GetDuration()` (not for loops: there it is endless), write by name as in `GlWorld.cpp` |
| `ComputeDesiredSize`: other return type | `GlHud.cpp`, twice | `FVector2f` instead of `FVector2D` |
| a function of `FGlEar` overrides nothing | `GlHud.cpp` | copy its parameters out of `Framework/Application/IInputProcessor.h` |
| `GetOutputs` | `GlImport.cpp` | `Node->Outputs` |
| 0x800711C7 while a file `…Rules.dll` is loaded | Windows | Smart App Control blocks what the build tool has just made. Ask the owner of the PC: Windows Security, App and browser control. It may not be possible to switch it on again |
| a header, a manifest or the platform Win64 of the engine is missing | Epic Games Launcher | launchers older than 0.132.0 install only a part. Bring the launcher up to date, then the three dots beside the engine, Options, and Verify |
| the finished game ends at once, no log | | first try an empty template project the same way. If that ends too, it is the engine: [a thread about 5.8](https://forums.unrealengine.com/t/non-editor-builds-in-ue5-8-crash-in-msvc-before-main-method-even-in-non-modified-1st-person-template-project/2733524) |
| plug-in `EditorScriptingUtilities` or `OnlineSubsystemUtils` not found | `GlacierLine.uproject` | delete the entry. (The second one carries the network of friends; the engine has it on by itself) |
| `RulesError` with the name `FabToolset` | `GlacierLine.uproject`, `setup_pc.ps1` | the shop plug-in Fab of the launcher is newer than the engine. It is already switched off in `GlacierLine.uproject`; if the error still comes, add `-DisablePlugin=Fab` behind `-NoUBA` in the line of `Build.bat`, or uninstall Fab in the launcher |

## 2. The scripts (`gl_setup.py`)

| What happens | Write or do instead |
|---|---|
| the map cannot be made without a window | open the editor, then type below the log: `py gl_setup.py level check` |
| `CERTIFICATE_VERIFY_FAILED` for pictures | `gl_pictures.py`, `certificates()`: add `c.verify_flags &= ~ssl.VERIFY_X509_STRICT` (Python 3.13 is stricter; the chain and the name are still checked) |
| the program ends at a material | it is left out after two starts. What the compiler says about its text stands in `make.log` and in `Saved\Logs`: look for "Failed to compile Material". Never call `recompile_material`: in 5.8 it ends the whole program when a text is wrong |
| `M_sky_cloud` cannot be made (a name of the cloud node, or the domain) | leave it out: without it the clouds of the engine take over by themselves. The kind `cloud` in `gl_looks.py` |
| "expected unqualified-id" in a material text | one of the short names (`G`, `GL`, `T0`, `SS`, `P`) is a macro now: rename it in `tool/looks.py` |
| `DDX`, `DDY` unknown | `ddx`, `ddy`; in the texts for rays 0 |
| `Material.Wrap_WorldGroupSettings` unknown | `T0Sampler` |
| `View.ViewSizeAndInvSize`, `View.ViewToClip` unknown | `ResolvedView.…` (`gl_looks.py`) |
| `MaterialExpressionTruncateLWC` missing | connect directly and write `WSDemote(WP)` in the text |
| pins of `RayTracingQualitySwitch` | connect `Cut` directly with the opacity mask |
| pins of the water node | print `pins` in `gl_looks.py`, use those names |
| `TextureFactory`, `SoundFactory` gone | nothing to do: the scripts then use the new importer |
| `find_package`, `unload_packages` gone | delete the lines in `gl_base.py`; it then stops earlier for memory and goes on with the next start |
| a very long silence at `M_ground_game_62a8` | normal, it is by far the heaviest material |

## 3. The picture

| What one sees | Do |
|---|---|
| everything shows its inner side | `GlImport.cpp`: `bTurnCorners = true`, `Version` one higher, build the C++ part, then `py gl_setup.py models people` (the higher number makes every mesh again) |
| the view is too wide or too narrow | `GlPlayer.cpp`, `CalcCamera` (`AspectRatio`) and `[/Script/Engine.LocalPlayer]` in `DefaultEngine.ini` |
| red text RAY TRACING GEOMETRY OVER BUDGET | `r.RayTracing.ResidentGeometryMemoryPoolSizeInMB` in `DefaultEngine.ini` (2000 now, never above 2047) |
| ends with a name like `RayTracingGeometry` while the valley loads | `r.RayTracing.PersistentSBT=0` under `[SystemSettings]` |
| the lake mirrors sky where the shore should be | in the game: `r.RayTracing.Culling.Radius 150000`. If it stays fast, put it under `[SystemSettings]`. For the far mountains also delete `case gl::What::FarLand:` in `RaysOf`, `GlWorld.cpp` |
| no waves and no foam behind the boats, or a square of strange water around the eye | the picture of the wake does not arrive. In the game `gl.Wake 0` switches it off. The function is `AGlSky::Trail` in `GlSky.cpp`; names in it that were never tried: `FUpdateTextureRegion2D` (`RHI.h`, perhaps `RHITypes.h`), `UTexture2D::UpdateTextureRegions`, `PF_FloatRGBA` |
| the music does not come in, or the importer refuses `.flac` | `python tool/music.py wav FOLDER` (needs ffmpeg) makes `.wav` out of the pieces; put them into `sounds/music/` and write `.wav` instead of `.flac` into `sounds/sounds.json`, then `py gl_setup.py sounds` |
| slow in the woods | `gl.World.TreeRays=0` under `[SystemSettings]` (woods get a little brighter inside), then `gl.World.TreeWind=0` (trees stand still) |
| from Unreal 5.7 on: slow in woods and meadows, much time in the shadows (`stat gpu`, `Shadow Depths`) | `r.Shadow.Virtual.UseReceiverMaskDirectional=0` under `[SystemSettings]`. It is on since 5.7 and draws the shadow of everything that sways again in every picture (they move with the wind, which is nicer). With 0 the shadows of the plants stand still, as in 5.6 ([forum](https://forums.unrealengine.com/t/2729511)) |
| Unreal 5.6: trees near the eye throw no shadow | a fault of that version with moving Nanite plants ([forum](https://forums.unrealengine.com/t/unreal-engine-5-6-nanite-trees-painted-with-foliage-tool-dont-cast-shadows-when-wpo-is-enabled/2596402)): `gl.World.TreeWind=0`, or a newer engine |
| slow at the ground | `M_ground_game_62a8` is the first suspect: `stat gpu`, then fewer layers |
| leaves and grass flicker | `r.Nanite.ComputeRasterization 0`; if that cures it, into `DefaultEngine.ini` |
| the shadows of the grass or of the trees stand still and that is ugly | `GlMeadow.cpp`, `Take`, and `GlWorld.cpp`: leave out `ShadowCacheInvalidationBehavior` |
| memory of the graphics card is too small | `r.Nanite.Streaming.StreamingPoolSize=512`, then a lower level of the pictures, last `FallbackScale = .5f` in `GlImport.cpp` and the models again |
| holes in the ground from far, or a line in the log about Nanite clusters | raise `r.Nanite.MaxCandidateClusters`, `MaxVisibleClusters`, `MaxNodes`, only if the log asks |
| lamps give no light, or too many are slow | `r.MegaLights.Supported=1` under `[/Script/Engine.RendererSettings]` |
| white at the end of every tunnel, black at its beginning, for seconds | `GlSky.cpp`: `AutoExposureSpeedUp`, `AutoExposureSpeedDown` |
| clouds do not follow the weather | the number of the cover in the engine's cloud material has another name: `GlSky.cpp`, `Prepare` |
| no clouds at all, though `M_sky_cloud` is there | is the box "Used with Volumetric Cloud" set, is the domain Volume, the blend mode Additive? Then the pins: colour in Albedo, `Through` in Extinction |
| clouds glow when the sun is behind you, not when you look towards it | the sign of the phase is the other way round in this version: `const_phase_g=-.6`, `const_phase_g2=.25` in `gl_looks.py` (two texts of Epic say opposite things) |
| clouds are too thick, too thin, too grey | the last factor of the density in `CLOUD`, `tool/looks.py` (`0.070` fair, `0.036` covered sky), then `looks.py make`, on the PC `py gl_setup.py looks` |
| clouds are slow | `gl_looks.py`: `ray_march_volume_shadow=False`; then `r.VolumetricCloud.ViewRaySampleMaxCount 512` |
| a wrong address of a friend stays silent for minutes | `InitialConnectTimeout` in `DefaultEngine.ini` (`[/Script/OnlineSubsystemUtils.IpNetDriver]`), 30 instead of 60 to 300 |
| no picture, a line about `mfplat.dll` | Windows Server without media: `setup_pc.ps1 -Steps look` adds the feature `Server-Media-Foundation`, then start the PC again |
| the valley does not show in the window of the editor, but Play works | Ctrl + R in the window (a remote desktop switches the living picture off) |
| the finished game has no meshes | `DefaultGame.ini`: the same lines also under `[/Script/DeveloperToolSettings.ProjectPackagingSettings]` |
| friends connect, but nothing arrives | `net.Iris.UseIrisReplication=0` under `[SystemSettings]` |

### To look at with friends on the real computer

- Three people in the back of the farm car and two in the back of the blue car: feet behind the front seats, shoulders not in each other or in the doors (`feet_from`, `feet_to` and `at` of the seats in `gl_rides.h`).
- The eyes of somebody in the back of the blue car (`eye` .90 above the seat): does the head of the driver leave enough of the road to see?
- Four players at the cafe: the white car stands in line behind the blue one and nobody has seen it jump there; the small boat lies at the jetty and does not rub against it in the waves, also with four people in it who wait for the gas.
- There is no can in the hand of somebody who bails yet, only the water goes down faster.
- The meeting in the train: does the list cover the window (`GlHud.cpp`, `Cast`)? Do all eight people sit, and does the picture get dark for a moment when the train is put back (every six minutes or so, `cast::roll`)? Does the code stand above the list, and does a friend who comes late see the list as well?
- Two people press at once in a talk: the small line "Ready: ..." must be readable without drawing the eye. In c7 all vote at the camp fire: 40 seconds, too long or too short: `kVote` in `core/gl_together.h`.
- The end of chapter 2 with somebody in the village and somebody in the car: goal "Ready to leave", hold E far away. The place where he arrives must not be inside a wall.
- Signs: hands and fingers of "come here", "wait" and "thumb up" from in front and from the side (`gl_body.h`, `made::frame`, and the finger rules at "thumb_up"): only seen as a figure of capsules so far. The calls are heard up to 60 m (`kHears`); too loud or too often: volume .8 and 1 in `signs::step`.

Hands, to be judged with a real gamepad and a real mouse:

| What | Where |
|---|---|
| the gamepad shakes too much or too little: slipping, emergency brake, joints, loose ground | `core/gl_feel.h`, `Shudder::move`; short blows: `blows()`; everything: slider Vibration |
| the gamepad does not shake at all | is it the device that was touched last? Then `Rumble` in `GlPlayer.cpp`: hold one motor for a second with a fixed number |
| the view turns back to the road too soon or too late, too fast, too far into the bend | `core/gl_play.h`, `head()`: 1.5 s, .38 s, .45 and .2 rad |
| walking feels like a boat, or like a camera on rails | `core/gl_walk.h`, `Gait::high`: 1.2 cm and 2.5 cm; `land()`; slider Shaking |
| the row of keys below the hint does not fit beside the instruments | `GlHud.cpp`, `KeyLine`: it breaks into two rows, `Room` says when |

- **The train sways too much or too little**: `kRoll`, `kSide`, `kUp` and the factors in `sway()` (core/gl_sway.h); the head: `Nod::kMost`, `Nod::kTurn` and the 25 (spring) in `Nod::step`. Look out of a coach window at 15 and at 50 km/h, and stand in the aisle.
  With "Shaking" at 0 nothing of it may be left. The dark door between two coaches opens and closes by at most 4 cm; if one sees light there, take `kRoll` down.
- **The blows of the wheels come late or in heaps**: they are single sounds, two per bogie every 15 m. In section 3 of the log no "too many voices" may stand; if they are too loud or thin in the coach change `gain` of `joint_1` to `joint_5` in sounds/sounds.json.
- **The last pull (chapter 7)**: try it once with a full lever and no sand: the wheels must scream loose, Beat calls, she rolls back, and after 15 m he stops her. If it is too hard, raise `Train::kSlide`; if too easy, lower it (core/gl_train.h).

### To listen to on the real computer (rooms, watch, village)

| What | Where |
|---|---|
| no reverberation at all | `ActivateReverbEffect` needs the audio mixer and a reverb submix (Project Settings, Audio, default since 4.25). Try `au.Debug.Sounds 1` and an Audio Volume with the same numbers; `FStage::Ring` in `GlTheatre.cpp` gives priority 10 |
| rooms ring too much or too little | `rooms::echoes()` in `core/gl_room.h`: `wet` first, then `decay`. Compare church, cafe, tunnel, gallery, coach, one after the other |
| the reverberation jumps instead of blending | the last number (1 s) in `Ring()`; the engine blends the numbers, not two rooms |
| the compiler does not know `ManualReverbSendLevel`, `ReverbSendMethod` or a field of `UReverbEffect` | names from the API pages of `FSoundAttenuationSettings` and `UReverbEffect` (`Sound/ReverbEffect.h`); look into the header of the engine |
| the watch is heard too much, or nobody notices it | `ears::Tick::kBase` (.15) and `gain` of `watch_tick`; it must be lost in wind and motor and clear in a quiet room |
| the steps of friends sound like the own ones, or too many | loudness in `ears::Feet::move`, `kMost`, `kFar` |
| sounds behind walls are too dull, or flicker at a door | `rooms::Walls` (.55 volume, .3 s) and `.065` in `FStage::Sing` |
| the clapping at the bridge comes too early, too long, too loud | the numbers at the top of `Crowd`; `gain` of `clap_all` |
| hands go through each other when they clap; the hand misses the mouth | `made::frame` in `core/gl_body.h`, names `clap` and `hand_to_mouth` |

## 4. Numbers to try when it is too slow

`stat unit`, `stat gpu` and `ProfileGPU` tell where the time goes. In this order: `sg.GlobalIlluminationQuality 2`,
`sg.ReflectionQuality 2`, `r.ScreenPercentage 67`, `gl.World.TreeRays 0`, `r.RayTracing.Culling.Radius 15000`,
`sg.ShadowQuality 2`, `sg.FoliageQuality 2`. The menu of the game has the same as one switch (Settings, Quality).

## 5. People with bones

`gl_people.py` makes `/Game/World/People/SK_<who>` out of `people/<who>.fbx`; `GlPerson.cpp` steps the evaluator (`core/gl_body.h`) and writes its places into the bones, in the numbers of `moves.bin` and `people.json`.
Whoever has no FBX is drawn as before, frozen in one pose. **`gl.People 0`** in the console (before the person is first seen) shows everybody in the old way: the quickest test whether something comes from here.

**The own body** (hands on the wheel, legs, jacket when one looks down) is the same figure once more without head and neck (`FGlPerson::Mirror`), seen only by the camera at its eyes; the figure with the head stands at the same place unseen and gives the shadow and
the mirror image. `gl.Body 0` switches it off at once. If one looks into the own collar: in `GlPerson.cpp`, `Show`, the limits of `Want` move the body back and down (−.4 m and −.35 m at most). If panes and the lake show somebody without a head,
`SetAffectIndirectLightingWhileHidden` and `SetVisibleInRayTracing(false)` in `GlTheatre.cpp` do not work as expected in this version: take the second one out and leave only the shadow.

| What one sees | Do |
|---|---|
| people stand with arms half spread and do not move | the log says why: no `moves.bin`, or fewer than 20 known bones (the importer has renamed them). If it says nothing: `GL_BONES_AT_ONCE 0` |
| they follow one picture late (a hand beside the wheel while the car turns), or stand still in the rest pose | the tick of the part comes before `UGlPlay::Tick`, or it does not know that the bones are new (`SetBoneTransformByName` for the root in `Write` has to tell it): first `GL_BONES_AT_ONCE 0`. If that does not help, call `RefreshBoneTransforms` in `Write` in every picture, for `Mesh` and for `Twin`. That costs smears behind arms and legs that swing |
| they lie on the ground, are tiny, or look away from where they go | the log says how much `SK_<who>` was turned or scaled. It is put right by itself if `people.json` lists the person; better are other options in `gl_people.py`, `old_importer` |
| the FBX is not imported at all | two importers are tried. The new one alone: in `figure` only `new_importer`. Is `Interchange.FeatureFlags.Import.FBX` gone, `FbxFactory` as well, then the first attempt fails, the second does it |
| grey, or like a chessboard | the slot names in the log must be `skin`, `eyes`, `cloth_1` …; a new importer may have added something. `py gl_setup.py people again` |
| people vanish at the edge of the picture | larger numbers for `positive_bounds_extension` in `gl_people.py`, or `SetBoundsScale(3)` in `GlPerson.cpp` |
| black or flickering in mirrors, in the light of the lamps | `r.SkinCache.Mode 1`, `r.RayTracing.Geometry.SupportSkeletalMeshes 1`; else `support_ray_tracing` off in `gl_people.py`: only their bounced light is lost |
| hair too thin far away / like wood close by | `person_hair` in `gl_looks.py`: `opacity_mask_clip_value` lower / higher; the root of the hair at the lower edge of its picture: `NormalTS=float3(0,1,0)` in `gl_people.py` |
| wax instead of skin, or chalk | `Soft` (light that wanders inside, 0 to 1), `Shine`, `Rough` of `M_person_skin`; for one person in `people/<who>.json`: `"slots": {"skin": {"params": {"Soft": 0.6}}}` |
| eyes: the iris swims when one walks past | `Deep` of `M_person_eye` (centimetres, 0 switches it off) |
| dark stains on the clothes at the armpits, or clothes without any depth in the folds | `Shade` of `M_person_cloth`: lower / higher (0 to 1) |
| pores or threads too large | `Pores`, `Threads`: how many of them side by side in the whole width of the picture. Best is `"metres"` in the slot of `<who>.json` |
| wet people in the coach, dry ones in the rain | `Outside` in the materials is number 7 of the thing that is drawn (`Sky` in `GlPerson.cpp`): both must have the same number |
| too slow | `Close`, `Middle`, `Distant` at the top of `GlPerson.cpp` (metres up to which every picture, 30 and 15 times a second are reckoned) |

The third way, if there is no `UPoseableMeshComponent` any more (written down, never compiled): an ordinary `USkeletalMeshComponent` with an animation of its own, which only hands on what `FPart::Write` has reckoned.

```cpp
USTRUCT() struct FGlPersonProxy : public FAnimInstanceProxy
{
	GENERATED_BODY()
	FGlPersonProxy() = default;
	explicit FGlPersonProxy(UAnimInstance* I) : FAnimInstanceProxy(I) {}
	TArray<FTransform> Pose;                          // places relative to the parent, in the order of the mesh
	virtual bool Evaluate(FPoseContext& Out) override
	{
		const FBoneContainer& B = Out.Pose.GetBoneContainer();
		for (const FCompactPoseBoneIndex I : Out.Pose.ForEachBoneIndex()) { const int32 M = B.MakeMeshPoseIndex(I).GetInt(); if (Pose.IsValidIndex(M)) Out.Pose[I] = Pose[M]; }
		return true;
	}
};
UCLASS(Transient) class UGlPersonAnim : public UAnimInstance
{
	GENERATED_BODY()
public:
	void Take(const TArray<FTransform>& Pose) { GetProxyOnGameThread<FGlPersonProxy>().Pose = Pose; }
protected:
	virtual FAnimInstanceProxy* CreateAnimInstanceProxy() override { return new FGlPersonProxy(this); }
};
```

`SetSkeletalMeshAsset`, `SetAnimInstanceClass(UGlPersonAnim::StaticClass())`, `RegisterComponent`; in `FPart::Write` then `Take(...)` with the same list that goes into `BoneSpaceTransforms` now.

## 6. Friends with a code (`GlFriends.cpp`)

**The quickest way out:** rename `Content/Data/friends.json` and build again. Nothing of this is compiled then, and friends meet with addresses.

The names of the C library were written down without its headers. Confirmed in public descriptions of Epic: `EOS_Lobby_CreateLobbyOptions` with
`LobbyId`, `bEnableJoinById`, `bDisableHostMigration`, `bEnableRTCRoom`; `EOS_P2P_SendPacketOptions`; the way with the device id and `EOS_DuplicateNotAllowed`; `EOS_NotFound` for a lobby that is not there;
`FEOSSDKPlatformConfig`, `AddPlatformConfig`, `CreatePlatform(name)`. **Everything else could not be looked up**; the real names stand in
`Engine/Source/ThirdParty/EOSSDK/SDK/Include/eos_*_types.h` and `Engine/Plugins/Online/EOSShared/Source/EOSShared/Public/IEOSSDKManager.h`.

| What it says, or the name in it | Write instead |
|---|---|
| `GL_FRIENDS` is 0 although the file is there | the build has kept its old plan: touch `GlacierLine.Build.cs` (README) or delete `Intermediate` |
| the folder `EOSSDK` or the module `EOSSDK`, `EOSShared` is not found | the SDK has moved: look for `EOSSDK.Build.cs`, set `Library` in `GlacierLine.Build.cs` |
| the plug-in `EOSShared` makes trouble although nobody plays with a code | take its entry out of `GlacierLine.uproject` (it is optional) |
| `IEOSSDKManager`, `FEOSSDKPlatformConfig`, `AddPlatformConfig`, `CreatePlatform`, `IEOSPlatformHandlePtr`, `*Held` as `EOS_HPlatform` | `#define GL_FRIENDS_PLUGIN 0` at the top of `GlFriends.cpp`: then `EOS_Platform_Create`, `EOS_Platform_Tick`, `EOS_Platform_Release` are used. Of the plug-in only `IEOSSDKManager::Get()->IsInitialized()` stays: it has loaded the DLL. If this name is wrong too, take the two lines out |
| a field of `FEOSSDKPlatformConfig` | in `FillIn` put it into `if constexpr (requires { … })` as `EncryptionKey` |
| `Flags`, `EOS_PF_DISABLE_OVERLAY`, `EOS_PLATFORM_OPTIONS_API_LATEST` | leave the flag out; the newest number is in `eos_types.h` |
| nothing ever answers, after 30 s "cannot be reached", but the internet works | the plug-in does not tick: in `FService::Tick` (first one) write `if (Handle) EOS_Platform_Tick(Handle);` |
| a macro `EOS_…_API_LATEST` | the number in the comment of `ApiVersion` of that struct |
| `EOS_LPL_PUBLICADVERTISED`, `EOS_LMS_…`, `EOS_PR_…`, `EOS_RC_AllowRelays`, `EOS_ECT_DEVICEID_ACCESS_TOKEN` | the enums of `eos_lobby_types.h`, `eos_p2p_types.h`, `eos_common.h`; same order and meaning |
| `EOS_Lobby_TooManyPlayers`, `EOS_Lobby_LobbyAlreadyExists` | `eos_result.h`. If one is missing take the `if` out: the player reads a less exact sentence |
| `EOS_Lobby_JoinLobbyById` | in `GoInById` write only `Fail(NoCode);`: a full game is then told as "nobody has this code" |
| `EOS_LobbyDetails_GetMemberByIndex`, `…GetMemberCount`, `EOS_Lobby_CopyLobbyDetailsHandle` | keep a list of those who joined, from `Tell` (`EOS_LMS_JOINED`), and ask it in `IsMember` |
| `EOS_P2P_ReceivePacket` with other arguments (`EOS_P2P_SocketId*` or a pointer to it) | give it what it wants, the name of the socket is not used |
| `EOS_P2P_SetRelayControl` | leave it out, relays are allowed by themselves |
| `ContinuanceToken` is no longer good in the next picture (`EOS_Connect_CreateUser` fails) | call `EOS_Connect_CreateUser` inside `Answer` when the result is `EOS_InvalidUser` |
| the sentence about `friends.json` | the log says the result. Access denied: the policy of the client (Connect, Lobbies, P2P); not configured: product, sandbox and deployment do not belong together |

Two games on **one** computer are the same player for the service. The second one then makes itself a new device id and gets in, but for an honest test take two computers.

## The story on the road

| What you see | Where to turn |
|---|---|
| somebody in the car talks too long or too late | the places `ride_...` at the end of `story/places.txt` (metre and reach); `kWaits`, `kQuiet` in `core/gl_ramble.h`. Then `core/test/run.sh along` |
| complaints about the driving come too often or never | `kBrakes`, `kSlides`, `kHits`, `kAgain` in `core/gl_ramble.h` |
| over the noise of the engine nobody is understood | look first whether `hush` in `core/gl_stage.h` goes to 1 while a ride talk is on, then at the volume of the engine there |
| the lamp on the lake cannot be seen from the boat, or is a ball | `l.size` of the lamp of `other` in `core/gl_stage.h`, `kBehind` in `core/gl_lantern.h` |
| the man in the other boat stands in the planks or in the air | `other.point(-1.63, .04)` and `life.seat` in `core/gl_stage.h` |
| the hand slides off the tiller, the oars or the can to bail with | `tiller_grip`, `kInside`, `stroke` and `scoop` in `core/gl_boats.h`; the same numbers are GRIP in `tool/st_boat_motor.py` and IN in `tool/st_boat_things.py`. Then `core/test/run.sh boats` |
| the oars row backwards | the rower looks to the bow and pushes: `stroke` in `core/gl_boats.h` (blade), `back_of` (his back) |
| water shows outside of the planks of a boat, or stands above the bench | `kFillA`, `kFillB` in `core/gl_boat_water.h`; both and the sheets are made by `tool/st_boat_bilge.py` out of the lines of the hull |
| the wet rope hangs over the slip or sinks into it | the thing `slip_rope` in `data/things.txt` (third number: height; fourth: 11.3 degrees, the slope of the slip) |

## Saved games and who is away

| What you see | Where to turn |
|---|---|
| no saved games although there were some | they lie in `%LOCALAPPDATA%\GlacierLine\Saved\Games`. The log says `saved games: N files taken over from ...` once. To take them over again delete `taken_over.log` in the old folder |
| the settings are forgotten | `%LOCALAPPDATA%\GlacierLine\Saved\choices.txt`; the log says `choices: cannot write` |
| the game stops although nobody has looked away (an overlay, a remote desk) | Settings, "Stop when away" off. The moment is `kBehind` in `core/gl_away.h` |
| the game says that the gamepad is gone while it is there | `HasGamepad` in `GlPlay.cpp` asks `FSlateApplication::IsGamepadAttached()`. If this driver never tells the truth, let it return `true` |
| "Your game and the one of ... are not the same" with two fresh copies | compare the small sign in the corner of the first page on both computers. A different sign: one file in `Content/Data` differs. Copy the whole folder of the finished game |
| no date in the corner of the first page | `Content/Data/version.txt` is missing: `gl_setup.py data` writes it |
