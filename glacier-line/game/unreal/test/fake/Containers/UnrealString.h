// Core: Containers/UnrealString.h
#pragma once
#include "Containers/Array.h"
#include "Containers/StringConv.h"
#include "Containers/StringFwd.h"
#include "Misc/CString.h"
#include "Misc/VarArgs.h"
struct FStringFormatArg;
typedef TMap<FString, FStringFormatArg> FStringFormatNamedArguments;
typedef TArray<FStringFormatArg> FStringFormatOrderedArguments;
template <typename T> struct TIsCharType { enum { Value = std::is_same_v<T, ANSICHAR> || std::is_same_v<T, TCHAR> || std::is_same_v<T, UTF8CHAR> }; };

/// text. The same letters big and small count as the same for ==, < and as a key of TMap; Equals and Compare look at the size of the letters
class FString {
public:
	using AllocatorType = FDefaultAllocator; using ElementType = TCHAR; using FmtCharType = TCHAR;
	FString() = default; FString(FString&&) = default; FString(const FString&) = default; FString& operator=(FString&&) = default; FString& operator=(const FString&) = default;
	FString(const TCHAR* Str) { if (Str && *Str) FakeSet(Str, FCString::Strlen(Str)); }
	CORE_API FString(const ANSICHAR* Str);                                              // plain letters only: everything above 127 becomes a question mark. For utf-8: FString(UTF8_TO_TCHAR(Text))
	CORE_API FString(const UTF8CHAR* Str);
	FString(int32 Len, const TCHAR* Str) { if (Str && Len) FakeSet(Str, Len); }
	explicit FString(FStringView Str);
	FString& operator=(const TCHAR* Str) { return *this = FString(Str); }
	FString& operator=(FStringView Str);
	TCHAR& operator[](int32 Index) { checkf(IsValidIndex(Index), TEXT("String index out of bounds: Index %i from a string with a length of %i"), Index, Len()); return Data.GetData()[Index]; }
	const TCHAR& operator[](int32 Index) const { checkf(IsValidIndex(Index), TEXT("String index out of bounds: Index %i from a string with a length of %i"), Index, Len()); return Data.GetData()[Index]; }
	const TCHAR* operator*() const { return Data.Num() ? Data.GetData() : TEXT(""); }
	TArray<TCHAR>& GetCharArray() { return Data; }
	const TArray<TCHAR>& GetCharArray() const { return Data; }
	SIZE_T GetAllocatedSize() const { return Data.GetAllocatedSize(); }
	TCHAR* begin() { return Data.GetData(); }
	const TCHAR* begin() const { return Data.GetData(); }
	TCHAR* end() { return Data.GetData() + Len(); }
	const TCHAR* end() const { return Data.GetData() + Len(); }
	int32 Len() const { return Data.Num() ? Data.Num() - 1 : 0; }
	bool IsEmpty() const { return Data.Num() <= 1; }
	bool IsValidIndex(int32 Index) const { return Index >= 0 && Index < Len(); }
	void Empty(int32 Slack = 0) { Data.Empty(Slack ? Slack + 1 : 0); }
	void Reset(int32 NewReservedSize = 0) { Data.Reset(NewReservedSize ? NewReservedSize + 1 : 0); }
	void Shrink() { Data.Shrink(); }
	void Reserve(int32 CharacterCount) { check(CharacterCount >= 0); if (CharacterCount > 0) Data.Reserve(CharacterCount + 1); }
	FString& AppendChars(const TCHAR* Str, int32 Count) { check(Count >= 0); if (Count) FakeAdd(Str, Count); return *this; }
	FString& AppendChar(TCHAR C) { return *this += C; }
	FString& Append(const TCHAR* Text, int32 Count) { return AppendChars(Text, Count); }
	FString& Append(const FString& Text) { return *this += Text; }
	FString& Append(const TCHAR* Text) { return *this += Text; }
	FString& operator+=(TCHAR C) { if (C) FakeAdd(&C, 1); return *this; }
	FString& operator+=(const TCHAR* Str) { if (Str) FakeAdd(Str, FCString::Strlen(Str)); return *this; }
	FString& operator+=(const FString& Str) { if (Str.Len()) { const FString Copy(Str); FakeAdd(*Copy, Copy.Len()); } return *this; }
	FString& operator+=(FStringView Str);
	CORE_API void AppendInt(int32 InNum);
	CORE_API void InsertAt(int32 Index, TCHAR Character); CORE_API void InsertAt(int32 Index, const FString& Characters);
	CORE_API void RemoveAt(int32 Index, int32 Count = 1, EAllowShrinking AllowShrinking = EAllowShrinking::Default);
	CORE_API bool RemoveFromStart(const FString& InPrefix, ESearchCase::Type SearchCase = ESearchCase::IgnoreCase);
	CORE_API bool RemoveFromEnd(const FString& InSuffix, ESearchCase::Type SearchCase = ESearchCase::IgnoreCase);
	friend FString operator+(const FString& A, const FString& B) { FString R(A); R.FakeAdd(*B, B.Len()); return R; }
	friend FString operator+(const FString& A, const TCHAR* B) { FString R(A); R += B; return R; }
	friend FString operator+(const TCHAR* A, const FString& B) { FString R(A); R.FakeAdd(*B, B.Len()); return R; }
	template <typename C, std::enable_if_t<std::is_same_v<C, TCHAR>, int> = 0> friend FString operator+(const FString& A, C B) { FString R(A); R += B; return R; }
	template <typename C, std::enable_if_t<std::is_same_v<C, TCHAR>, int> = 0> friend FString operator+(C A, const FString& B) { FString R; R += A; R += B; return R; }
	CORE_API void PathAppend(const TCHAR* Str, int32 StrLength);
	friend FString operator/(const FString& A, const TCHAR* B) { FString R(A); R.PathAppend(B, FCString::Strlen(B)); return R; }
	friend FString operator/(const FString& A, const FString& B) { FString R(A); R.PathAppend(*B, B.Len()); return R; }
	friend FString operator/(const TCHAR* A, const FString& B) { FString R(A); R.PathAppend(*B, B.Len()); return R; }
	friend bool operator==(const FString& A, const FString& B) { return A.Equals(B, ESearchCase::IgnoreCase); }
	friend bool operator==(const FString& A, const TCHAR* B) { return FCString::Stricmp(*A, B) == 0; }
	friend bool operator==(const FString& A, const ANSICHAR* B) { return A == FString(B); }
	friend bool operator<(const FString& A, const FString& B) { return FCString::Stricmp(*A, *B) < 0; }
	friend bool operator<=(const FString& A, const FString& B) { return FCString::Stricmp(*A, *B) <= 0; }
	friend bool operator>(const FString& A, const FString& B) { return FCString::Stricmp(*A, *B) > 0; }
	friend bool operator>=(const FString& A, const FString& B) { return FCString::Stricmp(*A, *B) >= 0; }
	[[nodiscard]] FString Left(int32 Count) const { const int32 n = FakeClamp(Count); return FString(n, **this); }
	[[nodiscard]] FString LeftChop(int32 Count) const { return FString(FakeClamp(Len() - Count), **this); }
	[[nodiscard]] FString Right(int32 Count) const { const int32 n = FakeClamp(Count); return FString(n, **this + Len() - n); }
	[[nodiscard]] FString RightChop(int32 Count) const { const int32 n = FakeClamp(Len() - Count); return FString(n, **this + Len() - n); }
	[[nodiscard]] FString Mid(int32 Start) const { return RightChop(Start); }
	[[nodiscard]] FString Mid(int32 Start, int32 Count) const { if (Count < 0) return FString(); const int32 a = FakeClamp(Start), n = Count < Len() - a ? Count : Len() - a; return FString(n, **this + a); }
	void LeftInline(int32 Count, EAllowShrinking = EAllowShrinking::Default) { *this = Left(Count); }
	void LeftChopInline(int32 Count, EAllowShrinking = EAllowShrinking::Default) { *this = LeftChop(Count); }
	void RightInline(int32 Count, EAllowShrinking = EAllowShrinking::Default) { *this = Right(Count); }
	void RightChopInline(int32 Count, EAllowShrinking = EAllowShrinking::Default) { *this = RightChop(Count); }
	void MidInline(int32 Start, int32 Count, EAllowShrinking = EAllowShrinking::Default) { *this = Mid(Start, Count); }
	[[nodiscard]] CORE_API int32 Find(const TCHAR* SubStr, ESearchCase::Type SearchCase = ESearchCase::IgnoreCase, ESearchDir::Type SearchDir = ESearchDir::FromStart, int32 StartPosition = INDEX_NONE) const;
	[[nodiscard]] int32 Find(const FString& SubStr, ESearchCase::Type SearchCase = ESearchCase::IgnoreCase, ESearchDir::Type SearchDir = ESearchDir::FromStart, int32 StartPosition = INDEX_NONE) const { return Find(*SubStr, SearchCase, SearchDir, StartPosition); }
	[[nodiscard]] bool Contains(const TCHAR* SubStr, ESearchCase::Type SearchCase = ESearchCase::IgnoreCase, ESearchDir::Type SearchDir = ESearchDir::FromStart) const { return Find(SubStr, SearchCase, SearchDir) != INDEX_NONE; }
	[[nodiscard]] bool Contains(const FString& SubStr, ESearchCase::Type SearchCase = ESearchCase::IgnoreCase, ESearchDir::Type SearchDir = ESearchDir::FromStart) const { return Find(*SubStr, SearchCase, SearchDir) != INDEX_NONE; }
	bool FindChar(TCHAR InChar, int32& Index) const { for (int32 i = 0; i < Len(); ++i) if (Data.GetData()[i] == InChar) { Index = i; return true; } Index = INDEX_NONE; return false; }
	bool FindLastChar(TCHAR InChar, int32& Index) const { for (int32 i = Len(); i--;) if (Data.GetData()[i] == InChar) { Index = i; return true; } Index = INDEX_NONE; return false; }
	[[nodiscard]] bool Equals(const FString& Other, ESearchCase::Type SearchCase = ESearchCase::CaseSensitive) const { return Len() == Other.Len() && !Compare(Other, SearchCase); }
	[[nodiscard]] int32 Compare(const FString& Other, ESearchCase::Type SearchCase = ESearchCase::CaseSensitive) const { return SearchCase == ESearchCase::CaseSensitive ? FCString::Strcmp(**this, *Other) : FCString::Stricmp(**this, *Other); }
	CORE_API bool Split(const FString& InS, FString* LeftS, FString* RightS, ESearchCase::Type SearchCase = ESearchCase::IgnoreCase, ESearchDir::Type SearchDir = ESearchDir::FromStart) const;
	[[nodiscard]] CORE_API FString ToUpper() const; [[nodiscard]] CORE_API FString ToLower() const; CORE_API void ToUpperInline(); CORE_API void ToLowerInline();
	[[nodiscard]] CORE_API FString LeftPad(int32 ChCount) const; [[nodiscard]] CORE_API FString RightPad(int32 ChCount) const;
	[[nodiscard]] bool IsNumeric() const { return !IsEmpty() && FCString::IsNumeric(**this); }
	[[nodiscard]] bool StartsWith(const FString& InPrefix, ESearchCase::Type SearchCase = ESearchCase::IgnoreCase) const { return !InPrefix.IsEmpty() && Len() >= InPrefix.Len() && Left(InPrefix.Len()).Equals(InPrefix, SearchCase); }
	[[nodiscard]] bool EndsWith(const FString& InSuffix, ESearchCase::Type SearchCase = ESearchCase::IgnoreCase) const { return !InSuffix.IsEmpty() && Len() >= InSuffix.Len() && Right(InSuffix.Len()).Equals(InSuffix, SearchCase); }
	[[nodiscard]] CORE_API bool MatchesWildcard(const FString& Wildcard, ESearchCase::Type SearchCase = ESearchCase::IgnoreCase) const;
	[[nodiscard]] CORE_API FString TrimStartAndEnd() const; [[nodiscard]] CORE_API FString TrimStart() const; [[nodiscard]] CORE_API FString TrimEnd() const; void TrimStartAndEndInline() { *this = TrimStartAndEnd(); } void TrimStartInline() { *this = TrimStart(); } void TrimEndInline() { *this = TrimEnd(); }
	[[nodiscard]] CORE_API FString TrimQuotes(bool* bQuotesRemoved = nullptr) const; [[nodiscard]] CORE_API FString Reverse() const;
	CORE_API int32 ParseIntoArray(TArray<FString>& OutArray, const TCHAR* pchDelim, bool InCullEmpty = true) const;
	CORE_API int32 ParseIntoArrayLines(TArray<FString>& OutArray, bool InCullEmpty = true) const;
	CORE_API int32 ParseIntoArrayWS(TArray<FString>& OutArray, const TCHAR* pchExtraDelim = nullptr, bool InCullEmpty = true) const;
	[[nodiscard]] CORE_API FString Replace(const TCHAR* From, const TCHAR* To, ESearchCase::Type SearchCase = ESearchCase::IgnoreCase) const;
	CORE_API int32 ReplaceInline(const TCHAR* SearchText, const TCHAR* ReplacementText, ESearchCase::Type SearchCase = ESearchCase::IgnoreCase);
	CORE_API void ReplaceCharInline(TCHAR SearchChar, TCHAR ReplacementChar, ESearchCase::Type SearchCase = ESearchCase::IgnoreCase);
	[[nodiscard]] CORE_API bool ToBool() const;
	[[nodiscard]] CORE_API static FString FromInt(int32 Num);
	[[nodiscard]] CORE_API static FString FormatAsNumber(int32 InNumber);
	[[nodiscard]] CORE_API static FString SanitizeFloat(double InFloat, const int32 InMinFractionalDigits = 1);
	[[nodiscard]] static FString Chr(TCHAR Ch) { return FString(1, &Ch); }
	[[nodiscard]] CORE_API static FString ChrN(int32 NumCharacters, TCHAR Char);
	[[nodiscard]] static FString ConstructFromPtrSize(const TCHAR* Ptr, int32 Size) { return FString(Size, Ptr); }
	template <typename... Types> [[nodiscard]] static FString Printf(UE::Core::TCheckedFormatString<TCHAR, Types...> Fmt, Types... Args) { const fake::FArg A[] = {fake::FArg(Args)..., fake::FArg()}; FString R; R.FakePrint(Fmt.Format, A, static_cast<int32>(sizeof...(Types))); return R; }
	template <typename... Types> FString& Appendf(UE::Core::TCheckedFormatString<TCHAR, Types...> Fmt, Types... Args) { const fake::FArg A[] = {fake::FArg(Args)..., fake::FArg()}; FakePrint(Fmt.Format, A, static_cast<int32>(sizeof...(Types))); return *this; }
	[[nodiscard]] CORE_API static FString Format(const TCHAR* InFormatString, const FStringFormatNamedArguments& InNamedArguments);
	[[nodiscard]] CORE_API static FString Format(const TCHAR* InFormatString, const FStringFormatOrderedArguments& InOrderedArguments);
	template <typename RangeType> [[nodiscard]] static FString Join(const RangeType& Range, const TCHAR* Separator) { FString R; bool bFirst = true; for (const auto& e : Range) { if (bFirst) bFirst = false; else R += Separator; R += e; } return R; }
	template <typename RangeType, typename ProjectionType> [[nodiscard]] static FString JoinBy(const RangeType& Range, const TCHAR* Separator, ProjectionType Proj) { FString R; bool bFirst = true; for (const auto& e : Range) { if (bFirst) bFirst = false; else R += Separator; R += Proj(e); } return R; }
	CORE_API void FakePrint(const TCHAR* Format, const fake::FArg* Args, int32 Num);          // adds the printed text
private:
	TArray<TCHAR> Data;                                                                          // with the zero at its end, or empty
	int32 FakeClamp(int32 n) const { return n < 0 ? 0 : (n > Len() ? Len() : n); }
	void FakeSet(const TCHAR* Str, int32 Count) { Data.Empty(Count + 1); FakeAdd(Str, Count); }
	void FakeAdd(const TCHAR* Str, int32 Count) { if (Count <= 0) return; if (Data.Num()) Data.Pop(EAllowShrinking::No); Data.Append(Str, Count); Data.Add(TCHAR(0)); }
};
template <typename T, std::enable_if_t<std::is_same_v<T, FString>, int> = 0> uint32 GetTypeHash(const T& S) { uint32 h = 0; for (const TCHAR* p = *S; *p; ++p) h = h * 31 + (uint32)FChar::ToUpper(*p); return h; }
inline int32 GetNum(const FString& String) { return String.Len(); }
inline TCHAR* GetData(FString& String) { return String.GetCharArray().GetData(); }
inline const TCHAR* GetData(const FString& String) { return *String; }
struct FStringFormatArg { FString Text; FStringFormatArg(int32 V) : Text(FString::Printf(TEXT("%d"), V)) {} FStringFormatArg(uint32 V) : Text(FString::Printf(TEXT("%u"), V)) {} FStringFormatArg(int64 V) : Text(FString::Printf(TEXT("%lld"), V)) {} FStringFormatArg(uint64 V) : Text(FString::Printf(TEXT("%llu"), V)) {} FStringFormatArg(float V) : Text(FString::Printf(TEXT("%f"), V)) {} FStringFormatArg(double V) : Text(FString::Printf(TEXT("%f"), V)) {} FStringFormatArg(FString V) : Text(MoveTemp(V)) {} FStringFormatArg(const TCHAR* V) : Text(V) {} FStringFormatArg(const ANSICHAR* V) : Text(V) {} };
inline FString LexToString(int8 V) { return FString::Printf(TEXT("%d"), V); }
inline FString LexToString(int16 V) { return FString::Printf(TEXT("%d"), V); }
inline FString LexToString(int32 V) { return FString::Printf(TEXT("%d"), V); }
inline FString LexToString(int64 V) { return FString::Printf(TEXT("%lld"), V); }
inline FString LexToString(uint8 V) { return FString::Printf(TEXT("%u"), V); }
inline FString LexToString(uint16 V) { return FString::Printf(TEXT("%u"), V); }
inline FString LexToString(uint32 V) { return FString::Printf(TEXT("%u"), V); }
inline FString LexToString(uint64 V) { return FString::Printf(TEXT("%llu"), V); }
inline FString LexToString(float V) { return FString::Printf(TEXT("%f"), V); }
inline FString LexToString(double V) { return FString::Printf(TEXT("%f"), V); }
inline FString LexToString(bool V) { return V ? TEXT("true") : TEXT("false"); }
inline FString LexToString(const TCHAR* V) { return V; }
inline FString LexToString(FString V) { return V; }
inline void LexFromString(int32& Out, const TCHAR* Buffer) { Out = FCString::Atoi(Buffer); }
inline void LexFromString(int64& Out, const TCHAR* Buffer) { Out = FCString::Atoi64(Buffer); }
inline void LexFromString(float& Out, const TCHAR* Buffer) { Out = FCString::Atof(Buffer); }
inline void LexFromString(double& Out, const TCHAR* Buffer) { Out = FCString::Atod(Buffer); }
inline void LexFromString(bool& Out, const TCHAR* Buffer) { Out = FCString::ToBool(Buffer); }
inline void LexFromString(FString& Out, const TCHAR* Buffer) { Out = Buffer; }
CORE_API FString BytesToHex(const uint8* Bytes, int32 NumBytes);
CORE_API int32 HexToBytes(const FString& HexString, uint8* OutBytes);
#include "Containers/StringView.h"
inline FString::FString(FStringView Str) { if (Str.Len()) FakeSet(Str.GetData(), Str.Len()); }
inline FString& FString::operator=(FStringView Str) { return *this = FString(Str); }
inline FString& FString::operator+=(FStringView Str) { FakeAdd(Str.GetData(), Str.Len()); return *this; }
