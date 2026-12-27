// SlateCore: Types/SlateEnums.h
#pragma once
#include "CoreMinimal.h"
enum EHorizontalAlignment : int { HAlign_Fill, HAlign_Left, HAlign_Center, HAlign_Right }; enum EVerticalAlignment : int { VAlign_Fill, VAlign_Top, VAlign_Center, VAlign_Bottom }; enum EOrientation : int { Orient_Horizontal, Orient_Vertical }; enum EScrollDirection : int { Scroll_Down, Scroll_Up };
namespace ETextCommit { enum Type : int { Default, OnEnter, OnUserMovedFocus, OnCleared }; } namespace ESelectInfo { enum Type : int { OnKeyPress, OnNavigation, OnMouseClick, Direct }; }
enum class EUINavigation : uint8 { Left, Right, Up, Down, Next, Previous, Num, Invalid }; enum class EUINavigationAction : uint8 { Accept, Back, Num, Invalid }; enum class ENavigationSource : uint8 { FocusedWidget, WidgetUnderCursor }; enum class ENavigationGenesis : uint8 { Keyboard, Controller, User }; enum class EUINavigationRule : uint8 { Escape, Explicit, Wrap, Stop, Custom, CustomBoundary, Invalid };
namespace EButtonClickMethod { enum Type : int { DownAndUp, MouseDown, MouseUp, PreciseClick }; } namespace EButtonTouchMethod { enum Type : int { DownAndUp, Down, PreciseTap }; } namespace EButtonPressMethod { enum Type : int { DownAndUp, ButtonPress, ButtonRelease }; }
enum class EFocusCause : uint8 { Mouse, Navigation, SetDirectly, Cleared, OtherWidgetLostFocus, WindowActivate };
