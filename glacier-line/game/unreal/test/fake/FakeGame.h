// Not a part of Unreal: how a test program runs a game with the stand-ins. The order of the calls is that of the engine: start, open a map, then one Picture() after the other
#pragma once
#include "Fake.h"
#include "FakeProps.h"
#include "InputCoreTypes.h"
#include "Math/IntPoint.h"
class UWorld; class UGameInstance; class AActor; class UActorComponent; class SWidget; class UGameViewportClient;
namespace fake {
// ---- start and end. Folders of fake::Where() have to be set before ----
ENGINE_API void Boot(bool bEditor);                    // makes the engine, one game instance with one player and a window. Settings and the map come from Config/DefaultEngine.ini
ENGINE_API void Shutdown();
// ---- maps: what stands in a map is told by a function, because the real file cannot be read ----
ENGINE_API void Map(const TCHAR* Package, std::function<void(UWorld*)> Fill); ENGINE_API AActor* Place(UWorld* w, UClass* c, const FVector& At, const TCHAR* Name = nullptr);
ENGINE_API bool Open(UGameInstance* g, const FString& Url, FString& Error);          // at once, without a picture in between
ENGINE_API UWorld* OpenEditor(const TCHAR* Package);   // the same map in the window of the editor: nothing begins to play
// ---- one picture: Windows, the engine, the world, the cameras, the widgets ----
ENGINE_API void Picture(double Seconds); ENGINE_API UGameInstance* Game(); ENGINE_API UGameInstance* Guest(const TCHAR* Name); ENGINE_API void Leave(UGameInstance* g); ENGINE_API const std::vector<UGameInstance*>& Games();
// ---- what the player does; it arrives in the next picture. g: at which computer (nullptr = the first) ----
ENGINE_API void Key(FKey k, bool bDown, UGameInstance* g = nullptr); ENGINE_API void Axis(FKey k, float v, UGameInstance* g = nullptr); ENGINE_API void Mouse(double dx, double dy, UGameInstance* g = nullptr); ENGINE_API void Cursor(double x, double y); ENGINE_API void Type(const TCHAR* Text); ENGINE_API void Focus(bool bWindow); ENGINE_API void Window(int32 x, int32 y);
// ---- what is there ----
ENGINE_API std::string Stands(UWorld* w); ENGINE_API std::string Sounds(UWorld* w); ENGINE_API std::vector<std::string> Words(UGameInstance* g = nullptr); ENGINE_API std::string Svg(const std::string& File, UGameInstance* g = nullptr);          // the words of the last picture with place, height and strength; the whole picture as a drawing
 ENGINE_API void Camera(UWorld* w, FVector& At, FRotator& Turn, float& Fov);
struct Net { double Delay = .04, Loss = 0, Patience = 6; int32 Sent = 0, Bytes = 0, Lost = 0, Biggest = 0; }; ENGINE_API Net& Line();          // the way between the computers. Loss 0 to 1 only touches calls that are not Reliable
ENGINE_API std::vector<std::string>& Pretend();          // beginnings of names, for example "/Game/World/People/": whatever is asked for there exists and is a simple stand-in (SK_, A_, SM_, MI_, T_)
// ---- between fake_engine.cpp, fake_game.cpp and fake_slate.cpp ----
ENGINE_API void After(double Seconds, std::function<void()> f); ENGINE_API void Deliver(double Seconds); ENGINE_API void ShutNet(UWorld* w, bool bLost); ENGINE_API void AudioFrame(double Seconds);
ENGINE_API void SlateBegin(UGameViewportClient* v); ENGINE_API void SlateEnd(); ENGINE_API bool SlateKey(UGameViewportClient* v, FKey k, bool bDown); ENGINE_API bool SlateAxis(UGameViewportClient* v, FKey k, float Value); ENGINE_API void SlateType(UGameViewportClient* v, const FString& Text); ENGINE_API void SlateMouse(UGameViewportClient* v, double x, double y); ENGINE_API void SlateMode(UGameViewportClient* v, int32 Kind, const TSharedPtr<SWidget>& Focus); ENGINE_API void SlatePicture(UGameViewportClient* v, float dt);
ENGINE_API bool GameKey(UGameViewportClient* v, FKey k, bool bDown); ENGINE_API bool ViewportHasFocus();
}
