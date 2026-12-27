// Core: Misc/CString.h
#pragma once
#include "CoreTypes.h"
#include "Misc/Char.h"
#include "Misc/VarArgs.h"
#include <cstring>
#define MAX_SPRINTF 1024
struct ESearchCase { enum Type { CaseSensitive, IgnoreCase }; };
struct ESearchDir { enum Type { FromStart, FromEnd }; };
namespace fake {
CORE_API int32 Print(TCHAR* Out, SIZE_T Room, const TCHAR* Format, const FArg* Args, int32 Num);          // as snprintf, length without the end or -1
CORE_API int32 Print(ANSICHAR* Out, SIZE_T Room, const ANSICHAR* Format, const FArg* Args, int32 Num);
CORE_API double ToNumber(const TCHAR* Text, const TCHAR** End); CORE_API int64 ToWhole(const TCHAR* Text, const TCHAR** End, int32 Base); CORE_API uint64 ToWholeU(const TCHAR* Text, const TCHAR** End, int32 Base);
CORE_API void Out(const TCHAR* Text);                                                                       // one line on the console
}
template <typename T> struct TCString {
	typedef T CharType;
	static int32 Strlen(const CharType* S) { int32 n = 0; while (S[n]) ++n; return n; }
	static int32 Strnlen(const CharType* S, SIZE_T Max) { int32 n = 0; while ((SIZE_T)n < Max && S[n]) ++n; return n; }
	static int32 Strcmp(const CharType* A, const CharType* B) { for (; *A && *A == *B; ++A, ++B) {} return *A == *B ? 0 : (*A < *B ? -1 : 1); }
	static int32 Strncmp(const CharType* A, const CharType* B, SIZE_T n) { for (; n; --n, ++A, ++B) { if (*A != *B) return *A < *B ? -1 : 1; if (!*A) break; } return 0; }
	static int32 Stricmp(const CharType* A, const CharType* B) { for (;; ++A, ++B) { const CharType a = TChar<CharType>::ToLower(*A), b = TChar<CharType>::ToLower(*B); if (a != b) return a < b ? -1 : 1; if (!a) return 0; } }
	static int32 Strnicmp(const CharType* A, const CharType* B, SIZE_T n) { for (; n; --n, ++A, ++B) { const CharType a = TChar<CharType>::ToLower(*A), b = TChar<CharType>::ToLower(*B); if (a != b) return a < b ? -1 : 1; if (!a) break; } return 0; }
	template <SIZE_T DestCount> static CharType* Strcpy(CharType (&Dest)[DestCount], const CharType* Src) { return Strncpy(Dest, Src, DestCount); }
	static CharType* Strcpy(CharType* Dest, SIZE_T DestCount, const CharType* Src) { return Strncpy(Dest, Src, DestCount); }
	static CharType* Strncpy(CharType* Dest, const CharType* Src, SIZE_T MaxLen) { SIZE_T i = 0; for (; i + 1 < MaxLen && Src[i]; ++i) Dest[i] = Src[i]; Dest[i] = 0; return Dest; }
	static const CharType* Strstr(const CharType* S, const CharType* F) { const int32 n = Strlen(F); for (;; ++S) { if (!Strncmp(S, F, n)) return S; if (!*S) return nullptr; } }
	static const CharType* Stristr(const CharType* S, const CharType* F) { const int32 n = Strlen(F); for (;; ++S) { if (!Strnicmp(S, F, n)) return S; if (!*S) return nullptr; } }
	static const CharType* Strchr(const CharType* S, CharType C) { for (;; ++S) { if (*S == C) return S; if (!*S) return nullptr; } }
	static const CharType* Strrchr(const CharType* S, CharType C) { const CharType* r = nullptr; for (;; ++S) { if (*S == C) r = S; if (!*S) return r; } }
	static int32 Strspn(const CharType* S, const CharType* Mask) { int32 n = 0; while (S[n] && Strchr(Mask, S[n])) ++n; return n; }
	static int32 Strcspn(const CharType* S, const CharType* Mask) { int32 n = 0; while (S[n] && !Strchr(Mask, S[n])) ++n; return n; }
	static bool IsPureAnsi(const CharType* S) { for (; *S; ++S) if ((uint32)*S > 0x7f) return false; return true; }
	static bool IsNumeric(const CharType* S) { if (*S == '-' || *S == '+') ++S; bool bDot = false, bAny = false; for (; *S; ++S) { if (*S == '.') { if (bDot) return false; bDot = true; } else if (TChar<CharType>::IsDigit(*S)) bAny = true; else return false; } return bAny; }
	static int32 Atoi(const CharType* S) { return (int32)fake::ToWhole(S, nullptr, 10); }
	static int64 Atoi64(const CharType* S) { return fake::ToWhole(S, nullptr, 10); }
	static float Atof(const CharType* S) { return (float)fake::ToNumber(S, nullptr); }
	static double Atod(const CharType* S) { return fake::ToNumber(S, nullptr); }
	static int32 Strtoi(const CharType* Start, CharType** End, int32 Base) { const CharType* e; const int32 v = (int32)fake::ToWhole(Start, &e, Base); if (End) *End = const_cast<CharType*>(e); return v; }
	static int64 Strtoi64(const CharType* Start, CharType** End, int32 Base) { const CharType* e; const int64 v = fake::ToWhole(Start, &e, Base); if (End) *End = const_cast<CharType*>(e); return v; }
	static uint64 Strtoui64(const CharType* Start, CharType** End, int32 Base) { const CharType* e; const uint64 v = fake::ToWholeU(Start, &e, Base); if (End) *End = const_cast<CharType*>(e); return v; }
	static bool ToBool(const CharType* S) { static constexpr CharType t[] = {'t', 'r', 'u', 'e', 0}, y[] = {'y', 'e', 's', 0}, o[] = {'o', 'n', 0}; return !Stricmp(S, t) || !Stricmp(S, y) || !Stricmp(S, o) || Atoi(S) != 0; }
	template <typename... Types> static int32 Snprintf(CharType* Dest, SIZE_T DestSize, UE::Core::TCheckedFormatString<CharType, Types...> Fmt, Types... Args) { const fake::FArg A[] = {fake::FArg(Args)..., fake::FArg()}; return fake::Print(Dest, DestSize, Fmt.Format, A, static_cast<int32>(sizeof...(Types))); }
};
typedef TCString<TCHAR> FCString; typedef TCString<ANSICHAR> FCStringAnsi; typedef TCString<WIDECHAR> FCStringWide; typedef TCString<UTF8CHAR> FCStringUtf8;
