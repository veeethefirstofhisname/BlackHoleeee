// Engine: UnrealClient.h
#pragma once
#include "CoreMinimal.h"
#include "InputCoreTypes.h"
class ENGINE_API FViewport { public: virtual ~FViewport() {} FIntPoint GetSizeXY() const { return FakeSize; } FIntPoint FakeSize = FIntPoint(1920, 1080), FakeMouse = FIntPoint(960, 540); bool bFakeCapture = false; int32 GetMouseX() const { return FakeMouse.X; } int32 GetMouseY() const { return FakeMouse.Y; } void SetMouse(const int32 X, const int32 Y) { FakeMouse = FIntPoint(X, Y); } bool HasFocus() const; bool HasMouseCapture() const { return bFakeCapture; } void CaptureMouse(bool bCapture) { bFakeCapture = bCapture; } bool KeyState(FKey Key) const; bool IsFullscreen() const { return false; } DECLARE_MULTICAST_DELEGATE_TwoParams(FOnViewportResized, FViewport*, uint32); static FOnViewportResized ViewportResizedEvent; };
struct ENGINE_API FScreenshotRequest { static void RequestScreenshot(bool bInShowUI); static void RequestScreenshot(const FString& InFilename, bool bInShowUI, bool bAddFilenameSuffix, bool bHdrScreenshot = false); static bool IsScreenshotRequested(); };
