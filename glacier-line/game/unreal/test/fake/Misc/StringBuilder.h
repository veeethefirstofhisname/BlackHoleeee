// Core: Misc/StringBuilder.h
#pragma once
#include "Containers/UnrealString.h"
/// builds text piece by piece. Since 5.8 only TStringBuilder<256> can be made, FStringBuilderBase& is for parameters
template <typename CharType> class TStringBuilderBase {
public:
	TStringBuilderBase(const TStringBuilderBase&) = delete; TStringBuilderBase& operator=(const TStringBuilderBase&) = delete;
	int32 Len() const { return Text.Len(); }
	const CharType* GetData() const { return *Text; }
	const CharType* ToString() const { return *Text; }
	const CharType* operator*() const { return *Text; }
	FStringView ToView() const { return FStringView(*Text, Text.Len()); }
	void Reset() { Text.Reset(); }
	TStringBuilderBase& AppendChar(CharType Char) { Text += Char; return *this; }
	TStringBuilderBase& Append(const CharType* A, int32 Count) { Text.AppendChars(A, Count); return *this; }
	TStringBuilderBase& Append(FStringView A) { Text += A; return *this; }
	TStringBuilderBase& Append(const ANSICHAR* A) { Text += FString(A); return *this; }
	void RemoveSuffix(int32 n) { Text.LeftChopInline(n); }
	template <typename... Types> TStringBuilderBase& Appendf(UE::Core::TCheckedFormatString<CharType, Types...> Fmt, Types... Args) { Text.Appendf(Fmt, Args...); return *this; }
	friend TStringBuilderBase& operator<<(TStringBuilderBase& B, CharType C) { return B.AppendChar(C); }
	friend TStringBuilderBase& operator<<(TStringBuilderBase& B, const CharType* C) { return B.Append(FStringView(C)); }
	friend TStringBuilderBase& operator<<(TStringBuilderBase& B, const FString& C) { return B.Append(FStringView(C)); }
	friend TStringBuilderBase& operator<<(TStringBuilderBase& B, FStringView C) { return B.Append(C); }
	friend TStringBuilderBase& operator<<(TStringBuilderBase& B, int32 V) { return B.Appendf(TEXT("%d"), V); }
	friend TStringBuilderBase& operator<<(TStringBuilderBase& B, int64 V) { return B.Appendf(TEXT("%lld"), V); }
	friend TStringBuilderBase& operator<<(TStringBuilderBase& B, uint32 V) { return B.Appendf(TEXT("%u"), V); }
	friend TStringBuilderBase& operator<<(TStringBuilderBase& B, uint64 V) { return B.Appendf(TEXT("%llu"), V); }
protected: TStringBuilderBase() = default; FString Text;
};
template <typename CharType, int32 BufferSize> class TStringBuilderWithBuffer : public TStringBuilderBase<CharType> { public: TStringBuilderWithBuffer() = default; using TStringBuilderBase<CharType>::operator=; TStringBuilderWithBuffer& operator=(const CharType* Str) { this->Reset(); this->Append(FStringView(Str)); return *this; } };
template <int32 BufferSize> class TWriteToString : public TStringBuilder<BufferSize> { public: template <typename... ArgTypes> explicit TWriteToString(ArgTypes&&... Args) { ((*static_cast<TStringBuilderBase<TCHAR>*>(this) << static_cast<ArgTypes&&>(Args)), ...); } };
template <int32 BufferSize, typename... ArgTypes> TWriteToString<BufferSize> WriteToString(ArgTypes&&... Args) { return TWriteToString<BufferSize>(static_cast<ArgTypes&&>(Args)...); }
