# When Unreal, the compiler or the picture complains

The project was written and tested without Unreal: with stand-ins for the engine (`test/`), and by four
strict readers who compared every name with descriptions of 5.6 to 5.9. This page is the list of places
where the real 5.9 may still see it differently, and what to write then. First the log, then this list,
then guessing. Logs: `C:\GlacierLine\build.log`, `make.log`, `setup.log`, `report.txt`; the game itself
writes `Saved\Logs\GlacierLine.log` beside the project.

After a repair on another computer: push, and on the PC start the one line of `setup_pc.ps1` again. It
fetches the news, builds, and makes only what is missing.

## 1. The compiler

| What it says, or the name in it | Where | Write instead |
|---|---|---|
| any other warning Cxxxx that comes out of `core/` | `GlCore.h`, list of `#pragma warning(disable : …)` | add the number |
| C4702, unreachable code | both `Build.cs` | `CppCompileWarningSettings.UnreachableCodeWarningLevel = WarningLevel.Off;` in the constructor. Never in the `Target.cs` files: the engine refuses that |
| C4458, C4459 in `GlHud.cpp` | after `#include "GlCore.h"` | `#pragma warning(disable : 4458 4459)` |
| `CppStandard` too old | both `Build.cs` | delete the line `CppStandard = …` |
| `BuildSettingsVersion.Latest`, `EngineIncludeOrderVersion.Latest` | both `Target.cs` | `BuildSettingsVersion.V8`, `EngineIncludeOrderVersion.Unreal5_9` |
| wants 14.50 or takes 14.51 | `setup_pc.ps1`, line of `Build.bat` | add `-Compiler=VisualStudio2022` |
| LNK2019 with a name of `Net/Core` or `FUniqueNetId` | `GlacierLine.Build.cs` | add `"NetCore"`, or `"CoreOnline"` |
| `CancelPending` | `GlPlay.cpp` | `GEngine->Exec(&W, TEXT("CANCEL"));`, or `GEngine->SetClientTravel(World, TEXT("?closed"), TRAVEL_Absolute);` |
| `AsyncThread(…, StackSize)`, `TFuture::Reset` | `GlPlay.cpp` | `Async(EAsyncExecution::Thread, …)`, assign an empty `TFuture` |
| a name of `ENetworkFailure` or `ETravelFailure` | `GlPlay.cpp` | delete that `case`, `default` stays |
| `SetGameCameraCutThisFrame` | `GlPlayer.cpp` | `PlayerCameraManager->bGameCameraCutThisFrame = true;` |
| `Destroy()` of a guest's controller does not end the connection | `GlPlayer.cpp`, `Drop` | `Line->Close(ENetCloseResult::Unknown);` with `Net/Core/Connection/NetCloseResult.h` and module `NetCore` |
| `RegisterInputPreProcessor(Ear)` is ambiguous | `GlHud.cpp` | `RegisterInputPreProcessor(Ear, 0)` |
| `FSlateFontInfo(File, 20)` | `GlHud.cpp` | `FSlateFontInfo(MakeShared<FStandaloneCompositeFont>(NAME_None, File, EFontHinting::Default, EFontLoadingPolicy::LazyLoad), 20)`, include `Fonts/CompositeFont.h` |
| `B.Emplace(FLinearColor::White, radius)` | `GlHud.cpp` | `B.Add(FSlateRoundedBoxBrush(FSlateColor(FLinearColor::White), radius))` |
| `GetCursorDelta().IsNearlyZero()`, `.SizeSquared()` | `GlHud.cpp` | `FVector2D(Event.GetCursorDelta()).IsNearlyZero()` and so on |
| `GetLocalHostAddr` | `GlHud.cpp` | `TArray<TSharedPtr<FInternetAddr>> All; if (Net->GetLocalAdapterAddresses(All)) …` |
| `SetAerialPespectiveViewDistanceScale` | `GlSky.cpp` | `SetAerialPerspectiveViewDistanceScale` |
| `bAllowMegaLights` | `GlSky.cpp` | by name, as `ShadowCacheInvalidationBehavior` in `GlWorld.cpp` |
| any `GL_SET(name, …)` | `GlSky.cpp` | leave out that one line |
| `ViewLocationsRenderedLastFrame` | `GlWorld.cpp` | `World->CachedViewInfoRenderedLastFrame[0].ViewToWorld.GetOrigin()` after a look at `.Num()`, or leave it out: only the lamps in the editor window stop following |
| `LoadPackageAsync(FString, delegate, priority)` | `GlWorld.cpp` | `FLoadPackageAsyncOptionalParams` with `CompletionDelegate` and `PackagePriority`, `FPackagePath::FromPackageNameChecked` (`Misc/PackagePath.h`) |
| `InstanceMinDrawDistance` | `GlMeadow.cpp` | by name, as `ShadowCacheInvalidationBehavior` |
| `AddInstances`, `SetCustomDataValue` before the part is registered | `GlMeadow.cpp` | register first |
| `SetNaniteSettings` | `GlImport.cpp` | `Mesh.GetNaniteSettings() = Settings;` |
| `SetAutoComputeLODScreenSize` | `GlImport.cpp` | `Mesh.bAutoComputeLODScreenSize = false;` |
| `GetExpressionInputForProperty`, `MP_CustomData0/1` | `GlImport.cpp`, `ConnectMaterialInput` | look at `UMaterialEditingLibrary::ConnectMaterialProperty` of this version |
| `bStopWhenOwnerDestroyed` | `GlTheatre.cpp` | leave the line out |
| plug-in `EditorScriptingUtilities` not found | `GlacierLine.uproject` | delete the entry |

## 2. The scripts (`gl_setup.py`)

| What happens | Write or do instead |
|---|---|
| the map cannot be made without a window | open the editor, then type below the log: `py gl_setup.py level check` |
| `CERTIFICATE_VERIFY_FAILED` for pictures | `gl_pictures.py`, `certificates()`: add `c.verify_flags &= ~ssl.VERIFY_X509_STRICT` (Python 3.13 is stricter; the chain and the name are still checked) |
| the program ends at a material | it is left out after two starts; the text of the compiler stands in `gl_report.json`. If every one ends it: `said = None` instead of the call of `recompile_material` |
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
| everything shows its inner side | `GlImport.cpp`: `bTurnCorners = true`, `Version` one higher, then `py gl_setup.py models` |
| the view is too wide or too narrow | `GlPlayer.cpp`, `CalcCamera` (`AspectRatio`) and `[/Script/Engine.LocalPlayer]` in `DefaultEngine.ini` |
| red text RAY TRACING GEOMETRY OVER BUDGET | `r.RayTracing.ResidentGeometryMemoryPoolSizeInMB` in `DefaultEngine.ini` (2000 now, never above 2047) |
| ends with a name like `RayTracingGeometry` while the valley loads | `r.RayTracing.PersistentSBT=0` under `[SystemSettings]` |
| the lake mirrors sky where the shore should be | in the game: `r.RayTracing.Culling.Radius 150000`. If it stays fast, put it under `[SystemSettings]`. For the far mountains also delete `case gl::What::FarLand:` in `RaysOf`, `GlWorld.cpp` |
| slow in the woods | `gl.World.TreeRays=0` under `[SystemSettings]` (woods get a little brighter inside) |
| slow at the ground | `M_ground_game_62a8` is the first suspect: `stat gpu`, then fewer layers |
| leaves and grass flicker | `r.Nanite.ComputeRasterization 0`; if that cures it, into `DefaultEngine.ini` |
| the shadows of the grass stand still and that is ugly | `GlMeadow.cpp`, `Take`: leave out `ShadowCacheInvalidationBehavior` |
| memory of the graphics card is too small | `r.Nanite.Streaming.StreamingPoolSize=512`, then a lower level of the pictures, last `FallbackScale = .5f` in `GlImport.cpp` and the models again |
| holes in the ground from far, or a line in the log about Nanite clusters | raise `r.Nanite.MaxCandidateClusters`, `MaxVisibleClusters`, `MaxNodes`, only if the log asks |
| lamps give no light, or too many are slow | `r.MegaLights.Supported=1` under `[/Script/Engine.RendererSettings]` |
| white at the end of every tunnel, black at its beginning, for seconds | `GlSky.cpp`: `AutoExposureSpeedUp`, `AutoExposureSpeedDown` |
| clouds do not follow the weather | the number of the cover in the engine's cloud material has another name: `GlSky.cpp`, `Prepare` |
| the valley does not show in the window of the editor, but Play works | Ctrl + R in the window (a remote desktop switches the living picture off) |
| the finished game has no meshes | `DefaultGame.ini`: the same lines also under `[/Script/DeveloperToolSettings.ProjectPackagingSettings]` |
| friends connect, but nothing arrives | `net.Iris.UseIrisReplication=0` under `[SystemSettings]` |

## 4. Numbers to try when it is too slow

`stat unit`, `stat gpu` and `ProfileGPU` tell where the time goes. In this order: `sg.GlobalIlluminationQuality 2`,
`sg.ReflectionQuality 2`, `r.ScreenPercentage 67`, `gl.World.TreeRays 0`, `r.RayTracing.Culling.Radius 15000`,
`sg.ShadowQuality 2`, `sg.FoliageQuality 2`. The menu of the game has the same as one switch (Settings, Quality).
