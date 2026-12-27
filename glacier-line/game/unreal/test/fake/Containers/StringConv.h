// Core: Containers/StringConv.h
#pragma once
#include "CoreTypes.h"
#include "Misc/CString.h"
#include "Containers/ContainersFwd.h"
/// text of one coding turned into another one. It lives only as long as this object: never keep the pointer of UTF8_TO_TCHAR(x) in a variable
template <typename ToType, typename FromType> class CORE_API TStringConversion {
public:
	explicit TStringConversion(const FromType* Source) { if (Source) { int32 n = 0; while (Source[n]) ++n; FakeSet(Source, n); } }
	TStringConversion(const FromType* Source, int32 SourceLen) { if (Source) FakeSet(Source, SourceLen); }
	~TStringConversion() { delete[] Ptr; }
	const ToType* Get() const { return Ptr; }
	int32 Length() const { return StringLength; }
	explicit operator bool() const { return Ptr != nullptr; }
	const ToType* operator*() const { return Ptr; }
private:
	TStringConversion(const TStringConversion&) = delete; TStringConversion& operator=(const TStringConversion&) = delete;
	void FakeSet(const FromType* Source, int32 Len);
	ToType* Ptr = nullptr; int32 StringLength = 0;
};
typedef TStringConversion<TCHAR, ANSICHAR> FFakeAnsiToTchar; typedef TStringConversion<ANSICHAR, TCHAR> FTCHARToUTF8;
/// char text that is read as utf-8
class FUTF8ToTCHAR : public TStringConversion<TCHAR, UTF8CHAR> { public: explicit FUTF8ToTCHAR(const ANSICHAR* Source) : TStringConversion((const UTF8CHAR*)Source) {} explicit FUTF8ToTCHAR(const UTF8CHAR* Source) : TStringConversion(Source) {} FUTF8ToTCHAR(const ANSICHAR* Source, int32 Len) : TStringConversion((const UTF8CHAR*)Source, Len) {} FUTF8ToTCHAR(const UTF8CHAR* Source, int32 Len) : TStringConversion(Source, Len) {} };
#define TCHAR_TO_UTF8(str) (ANSICHAR*)FTCHARToUTF8((const TCHAR*)str).Get()
#define UTF8_TO_TCHAR(str) (TCHAR*)FUTF8ToTCHAR((const ANSICHAR*)str).Get()
/// letters above 127 are lost here: they become question marks
#define TCHAR_TO_ANSI(str) (ANSICHAR*)fake::FTcharToAnsi(static_cast<const TCHAR*>(str)).Get()
#define ANSI_TO_TCHAR(str) (TCHAR*)FFakeAnsiToTchar(static_cast<const ANSICHAR*>(str)).Get()
template <typename To, typename From> TStringConversion<To, From> StringCast(const From* Str) { return TStringConversion<To, From>(Str); }
template <typename To, typename From> TStringConversion<To, From> StringCast(const From* Str, int32 Len) { return TStringConversion<To, From>(Str, Len); }
namespace fake { class FTcharToAnsi { public: CORE_API explicit FTcharToAnsi(const TCHAR* Source); ~FTcharToAnsi() { delete[] Ptr; } const ANSICHAR* Get() const { return Ptr; } private: FTcharToAnsi(const FTcharToAnsi&) = delete; ANSICHAR* Ptr = nullptr; }; }
