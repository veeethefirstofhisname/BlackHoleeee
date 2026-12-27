// ApplicationCore: GenericPlatform/GenericWindow.h
#pragma once
#include "CoreMinimal.h"
namespace EWindowMode { enum Type : int { Fullscreen, WindowedFullscreen, Windowed, NumWindowModes }; static inline Type ConvertIntToWindowMode(int32 InWindowMode) { return InWindowMode == 0 ? Fullscreen : InWindowMode == 1 ? WindowedFullscreen : Windowed; } }
