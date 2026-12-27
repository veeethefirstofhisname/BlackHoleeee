// InputCore: InputCoreTypes.h
#pragma once
#include "CoreMinimal.h"
class UScriptStruct;
#include "UObject/ObjectMacros.h"
struct INPUTCORE_API FKey {
	FKey() {} FKey(const FName InName) : KeyName(InName) {} FKey(const TCHAR* InName) : KeyName(FName(InName)) {} FKey(const ANSICHAR* InName) : KeyName(FName(InName)) {}
	bool IsValid() const; bool IsModifierKey() const; bool IsGamepadKey() const; bool IsTouch() const; bool IsMouseButton() const; bool IsButtonAxis() const; bool IsAxis1D() const; bool IsAxis2D() const; bool IsAnalog() const { return IsAxis1D() || IsAxis2D(); } bool IsDigital() const { return !IsAnalog(); } FText GetDisplayName(bool bLongDisplayName = true) const; FString ToString() const { return KeyName.ToString(); } FName GetFName() const { return KeyName; } FName GetMenuCategory() const;
	friend bool operator==(const FKey& a, const FKey& b) { return a.KeyName == b.KeyName; } friend bool operator!=(const FKey& a, const FKey& b) { return a.KeyName != b.KeyName; } friend bool operator<(const FKey& a, const FKey& b) { return a.KeyName.LexicalLess(b.KeyName); } friend uint32 GetTypeHash(const FKey& k) { return GetTypeHash(k.KeyName); } static UScriptStruct* StaticStruct();
private: FName KeyName;
};
struct INPUTCORE_API EKeys {
	static const FKey AnyKey, MouseX, MouseY, Mouse2D, MouseScrollUp, MouseScrollDown, MouseWheelAxis, LeftMouseButton, RightMouseButton, MiddleMouseButton, ThumbMouseButton, ThumbMouseButton2, BackSpace, Tab, Enter, Pause, CapsLock, Escape, SpaceBar, PageUp, PageDown, End, Home, Left, Up, Right, Down, Insert, Delete, Zero, One, Two, Three, Four, Five, Six, Seven, Eight, Nine;
	static const FKey A, B, C, D, E, F, G, H, I, J, K, L, M, N, O, P, Q, R, S, T, U, V, W, X, Y, Z, NumPadZero, NumPadOne, NumPadTwo, NumPadThree, NumPadFour, NumPadFive, NumPadSix, NumPadSeven, NumPadEight, NumPadNine, Multiply, Add, Subtract, Decimal, Divide, F1, F2, F3, F4, F5, F6, F7, F8, F9, F10, F11, F12, NumLock, ScrollLock, LeftShift, RightShift, LeftControl, RightControl, LeftAlt, RightAlt, LeftCommand, RightCommand, Semicolon, Equals, Comma, Underscore, Hyphen, Period, Slash, Tilde, LeftBracket, Backslash, RightBracket, Apostrophe, Ampersand, Asterix, Caret, Colon, Dollar, Exclamation, LeftParantheses, RightParantheses, Quote;
	static const FKey Gamepad_Left2D, Gamepad_LeftX, Gamepad_LeftY, Gamepad_Right2D, Gamepad_RightX, Gamepad_RightY, Gamepad_LeftTriggerAxis, Gamepad_RightTriggerAxis, Gamepad_LeftThumbstick, Gamepad_RightThumbstick, Gamepad_Special_Left, Gamepad_Special_Left_X, Gamepad_Special_Left_Y, Gamepad_Special_Right, Gamepad_FaceButton_Bottom, Gamepad_FaceButton_Right, Gamepad_FaceButton_Left, Gamepad_FaceButton_Top, Gamepad_LeftShoulder, Gamepad_RightShoulder, Gamepad_LeftTrigger, Gamepad_RightTrigger, Gamepad_DPad_Up, Gamepad_DPad_Down, Gamepad_DPad_Right, Gamepad_DPad_Left, Gamepad_LeftStick_Up, Gamepad_LeftStick_Down, Gamepad_LeftStick_Right, Gamepad_LeftStick_Left, Gamepad_RightStick_Up, Gamepad_RightStick_Down, Gamepad_RightStick_Right, Gamepad_RightStick_Left, Invalid;
	static bool IsModifierKey(FKey Key) { return Key.IsModifierKey(); } static bool IsGamepadKey(FKey Key) { return Key.IsGamepadKey(); } static void GetAllKeys(TArray<FKey>& OutKeys);
};
enum class EControllerHand : uint8 { Left, Right, AnyHand };  namespace ETouchIndex { enum Type : int { Touch1, Touch2, Touch3, Touch4, Touch5, Touch6, Touch7, Touch8, Touch9, Touch10, CursorPointerIndex, MAX_TOUCHES }; } namespace ETouchType { enum Type : int { Began, Moved, Stationary, ForceChanged, FirstMove, Ended, NumTypes }; }
