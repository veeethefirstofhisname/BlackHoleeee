// Slate: Framework/Commands/InputChord.h
#pragma once
#include "CoreMinimal.h"
#include "InputCoreTypes.h"
struct FInputChord { FKey Key; uint8 bShift : 1 = 0; uint8 bCtrl : 1 = 0; uint8 bAlt : 1 = 0; uint8 bCmd : 1 = 0; FInputChord() {} FInputChord(const FKey InKey) : Key(InKey) {} FInputChord(const FKey InKey, bool s, bool c, bool a, bool m) : Key(InKey), bShift(s), bCtrl(c), bAlt(a), bCmd(m) {} };
