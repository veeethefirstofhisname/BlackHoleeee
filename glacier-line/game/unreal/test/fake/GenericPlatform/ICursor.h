// ApplicationCore: GenericPlatform/ICursor.h
#pragma once
#include "CoreMinimal.h"
namespace EMouseCursor { enum Type : int { None, Default, TextEditBeam, ResizeLeftRight, ResizeUpDown, ResizeSouthEast, ResizeSouthWest, CardinalCross, Crosshairs, Hand, GrabHand, GrabHandClosed, SlashedCircle, EyeDropper, Custom, TotalCursorCount }; }
/// only the simple part; the real one has more functions that a platform has to write
class ICursor { public: virtual ~ICursor() {} virtual FVector2D GetPosition() const = 0; virtual void SetPosition(const int32 X, const int32 Y) = 0; virtual void SetType(const EMouseCursor::Type InNewCursor) = 0; virtual EMouseCursor::Type GetType() const = 0; virtual void GetSize(int32& Width, int32& Height) const = 0; virtual void Show(bool bShow) = 0; };
