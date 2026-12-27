// Core: Containers/StringView.h
#pragma once
#include "Containers/StringFwd.h"
#include "Misc/CString.h"
#include "Misc/AssertionMacros.h"
template <typename CharType> class TStringView {
public:
	using ElementType = const CharType; using ViewType = TStringView<CharType>;
	constexpr TStringView() = default;
	constexpr TStringView(const CharType* InData) : DataPtr(InData), Size(0) { if (InData) while (InData[Size]) ++Size; }
	constexpr TStringView(const CharType* InData, int32 InSize) : DataPtr(InData), Size(InSize) {}
	template <typename CharRangeType, std::enable_if_t<!std::is_same_v<std::decay_t<CharRangeType>, TStringView> && std::is_same_v<decltype(std::declval<const CharRangeType&>().Len()), int32> && std::is_convertible_v<decltype(*std::declval<const CharRangeType&>()), const CharType*>, int> = 0> TStringView(const CharRangeType& InRange) : DataPtr(*InRange), Size(InRange.Len()) {}
	const CharType& operator[](int32 Index) const { checkf(Index >= 0 && Index < Size, TEXT("Index out of bounds on StringView: index %i on a view with a length of %i"), Index, Size); return DataPtr[Index]; }
	constexpr const CharType* GetData() const { return DataPtr; }
	constexpr int32 Len() const { return Size; }
	constexpr bool IsEmpty() const { return Size == 0; }
	void RemovePrefix(int32 n) { DataPtr += n; Size -= n; }
	void RemoveSuffix(int32 n) { Size -= n; }
	void Reset() { DataPtr = nullptr; Size = 0; }
	TStringView Left(int32 n) const { return {DataPtr, FakeClamp(n)}; }
	TStringView LeftChop(int32 n) const { return {DataPtr, FakeClamp(Size - n)}; }
	TStringView Right(int32 n) const { const int32 k = FakeClamp(n); return {DataPtr + Size - k, k}; }
	TStringView RightChop(int32 n) const { const int32 k = FakeClamp(Size - n); return {DataPtr + Size - k, k}; }
	TStringView Mid(int32 Position, int32 CharCount = 0x7fffffff) const { const int32 a = FakeClamp(Position); return {DataPtr + a, CharCount < Size - a ? (CharCount > 0 ? CharCount : 0) : Size - a}; }
	TStringView SubStr(int32 Position, int32 CharCount) const { return Mid(Position, CharCount); }
	TStringView TrimStartAndEnd() const { return TrimStart().TrimEnd(); }
	TStringView TrimStart() const { int32 a = 0; while (a < Size && TChar<CharType>::IsWhitespace(DataPtr[a])) ++a; return {DataPtr + a, Size - a}; }
	TStringView TrimEnd() const { int32 n = Size; while (n && TChar<CharType>::IsWhitespace(DataPtr[n - 1])) --n; return {DataPtr, n}; }
	int32 Compare(TStringView B, ESearchCase::Type Case = ESearchCase::CaseSensitive) const { const int32 n = Size < B.Size ? Size : B.Size, r = Case == ESearchCase::CaseSensitive ? TCString<CharType>::Strncmp(DataPtr, B.DataPtr, n) : TCString<CharType>::Strnicmp(DataPtr, B.DataPtr, n); return r ? r : (Size < B.Size ? -1 : Size > B.Size); }
	bool Equals(TStringView B, ESearchCase::Type Case = ESearchCase::CaseSensitive) const { return Size == B.Size && !Compare(B, Case); }
	bool StartsWith(TStringView P, ESearchCase::Type Case = ESearchCase::IgnoreCase) const { return Size >= P.Size && Left(P.Size).Equals(P, Case); }
	bool EndsWith(TStringView P, ESearchCase::Type Case = ESearchCase::IgnoreCase) const { return Size >= P.Size && Right(P.Size).Equals(P, Case); }
	bool StartsWith(CharType C) const { return Size > 0 && DataPtr[0] == C; }
	bool EndsWith(CharType C) const { return Size > 0 && DataPtr[Size - 1] == C; }
	bool FindChar(CharType C, int32& OutIndex) const { for (int32 i = 0; i < Size; ++i) if (DataPtr[i] == C) { OutIndex = i; return true; } OutIndex = INDEX_NONE; return false; }
	bool FindLastChar(CharType C, int32& OutIndex) const { for (int32 i = Size; i--;) if (DataPtr[i] == C) { OutIndex = i; return true; } OutIndex = INDEX_NONE; return false; }
	int32 Find(TStringView S, int32 StartPosition = 0) const { for (int32 i = StartPosition; i + S.Size <= Size; ++i) if (!TCString<CharType>::Strncmp(DataPtr + i, S.DataPtr, S.Size)) return i; return INDEX_NONE; }
	bool Contains(TStringView S) const { return Find(S) != INDEX_NONE; }
	const CharType* begin() const { return DataPtr; }
	const CharType* end() const { return DataPtr + Size; }
	friend bool operator==(TStringView A, TStringView B) { return A.Equals(B, ESearchCase::IgnoreCase); }          // text is the same whether big or small letters
	friend bool operator<(TStringView A, TStringView B) { return A.Compare(B, ESearchCase::IgnoreCase) < 0; }
private: int32 FakeClamp(int32 n) const { return n < 0 ? 0 : (n > Size ? Size : n); } const CharType* DataPtr = nullptr; int32 Size = 0;
};
#define TEXTVIEW(str) (FStringView(TEXT(str), static_cast<int32>(sizeof(TEXT(str)) / sizeof(TCHAR)) - 1))
#define ANSITEXTVIEW(str) (FAnsiStringView(str, static_cast<int32>(sizeof(str)) - 1))
template <typename CharType> uint32 GetTypeHash(TStringView<CharType> V) { uint32 h = 0; for (const CharType c : V) h = h * 31 + (uint32)TChar<CharType>::ToUpper(c); return h; }
