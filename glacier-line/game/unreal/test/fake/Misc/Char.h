// Core: Misc/Char.h
#pragma once
#include "CoreTypes.h"
template <typename CharType> struct TChar {
	static CharType ToUpper(CharType C) { return (C >= 'a' && C <= 'z') ? (CharType)(C - 32) : (sizeof(CharType) > 1 && ((C >= 0xe0 && C <= 0xfe && C != 0xf7) || (C >= 0x430 && C <= 0x44f))) ? (CharType)(C - 32) : C; }
	static CharType ToLower(CharType C) { return (C >= 'A' && C <= 'Z') ? (CharType)(C + 32) : (sizeof(CharType) > 1 && ((C >= 0xc0 && C <= 0xde && C != 0xd7) || (C >= 0x410 && C <= 0x42f))) ? (CharType)(C + 32) : C; }
	static bool IsUpper(CharType C) { return ToLower(C) != C; }
	static bool IsLower(CharType C) { return ToUpper(C) != C; }
	static bool IsAlpha(CharType C) { return IsUpper(C) || IsLower(C); }
	static bool IsDigit(CharType C) { return C >= '0' && C <= '9'; }
	static bool IsHexDigit(CharType C) { return IsDigit(C) || (C >= 'a' && C <= 'f') || (C >= 'A' && C <= 'F'); }
	static bool IsAlnum(CharType C) { return IsAlpha(C) || IsDigit(C); }
	static bool IsGraph(CharType C) { return C > 32 && C != 127; }
	static bool IsPunct(CharType C) { return IsGraph(C) && C < 127 && !IsAlnum(C); }
	static bool IsIdentifier(CharType C) { return IsAlnum(C) || C == '_'; }
	static bool IsUnderscore(CharType C) { return C == '_'; }
	static bool IsWhitespace(CharType C) { return C == ' ' || (C >= 9 && C <= 13) || (sizeof(CharType) > 1 && (C == 0x85 || C == 0xa0 || C == 0x3000 || (C >= 0x2000 && C <= 0x200a) || C == 0x2028 || C == 0x2029 || C == 0x202f)); }
	static bool IsLinebreak(CharType C) { return (C >= 10 && C <= 13) || (sizeof(CharType) > 1 && (C == 0x85 || C == 0x2028 || C == 0x2029)); }
	static int32 ConvertCharDigitToInt(CharType C) { return static_cast<int32>(C) - static_cast<int32>('0'); }
};
typedef TChar<TCHAR> FChar; typedef TChar<ANSICHAR> FCharAnsi; typedef TChar<WIDECHAR> FCharWide;
struct FTextChar : public TChar<TCHAR> {};
