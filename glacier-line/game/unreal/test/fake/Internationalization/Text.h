// Core: Internationalization/Text.h
#pragma once
#include "Containers/UnrealString.h"
#include "Containers/Map.h"
#include "UObject/NameTypes.h"
#include "Misc/Optional.h"
enum ERoundingMode : int { HalfToEven, HalfFromZero, HalfToZero, FromZero, ToZero, ToNegativeInfinity, ToPositiveInfinity };
struct FNumberFormattingOptions {
	FNumberFormattingOptions() = default;
	bool AlwaysSign = false, UseGrouping = true; ERoundingMode RoundingMode = HalfToEven; int32 MinimumIntegralDigits = 1, MaximumIntegralDigits = 324, MinimumFractionalDigits = 0, MaximumFractionalDigits = 3;
	FNumberFormattingOptions& SetAlwaysSign(bool V) { AlwaysSign = V; return *this; } FNumberFormattingOptions& SetUseGrouping(bool V) { UseGrouping = V; return *this; } FNumberFormattingOptions& SetRoundingMode(ERoundingMode V) { RoundingMode = V; return *this; } FNumberFormattingOptions& SetMinimumIntegralDigits(int32 V) { MinimumIntegralDigits = V; return *this; } FNumberFormattingOptions& SetMaximumIntegralDigits(int32 V) { MaximumIntegralDigits = V; return *this; } FNumberFormattingOptions& SetMinimumFractionalDigits(int32 V) { MinimumFractionalDigits = V; return *this; } FNumberFormattingOptions& SetMaximumFractionalDigits(int32 V) { MaximumFractionalDigits = V; return *this; }
	static const FNumberFormattingOptions& DefaultWithGrouping() { static const FNumberFormattingOptions o; return o; } static const FNumberFormattingOptions& DefaultNoGrouping() { static const FNumberFormattingOptions o = [] { FNumberFormattingOptions r; r.UseGrouping = false; return r; }(); return o; }
};
class FFormatArgumentValue;
typedef TMap<FString, FFormatArgumentValue> FFormatNamedArguments; typedef TArray<FFormatArgumentValue> FFormatOrderedArguments;
/// words for the player. Made from text only on purpose: FText::FromString, LOCTEXT, INVTEXT. Two of them are compared with EqualTo
class FText {
public:
	FText() = default;
	static const FText& GetEmpty() { static const FText t; return t; }
	[[nodiscard]] static FText FromString(const FString& String) { FText t; t.Text = String; return t; } [[nodiscard]] static FText FromString(FString&& String) { FText t; t.Text = MoveTemp(String); return t; } [[nodiscard]] static FText FromStringView(FStringView String) { FText t; t.Text = FString(String); return t; }
	static FText FromName(const FName& Val) { return FromString(Val.ToString()); } static FText AsCultureInvariant(const FString& String) { return FromString(String); } static FText AsCultureInvariant(FString&& String) { return FromString(MoveTemp(String)); }
	const FString& ToString() const { return Text; }
	bool IsEmpty() const { return Text.IsEmpty(); } bool IsEmptyOrWhitespace() const { return Text.TrimStartAndEnd().IsEmpty(); } bool IsNumeric() const { return Text.IsNumeric(); }
	int32 CompareTo(const FText& Other) const { return Text.Compare(Other.Text); } int32 CompareToCaseIgnored(const FText& Other) const { return Text.Compare(Other.Text, ESearchCase::IgnoreCase); } bool EqualTo(const FText& Other) const { return Text.Equals(Other.Text); } bool EqualToCaseIgnored(const FText& Other) const { return Text.Equals(Other.Text, ESearchCase::IgnoreCase); } bool IdenticalTo(const FText& Other) const { return Text.Equals(Other.Text); }
	FText ToUpper() const { return FromString(Text.ToUpper()); } FText ToLower() const { return FromString(Text.ToLower()); } static FText TrimPrecedingAndTrailing(const FText& In) { return FromString(In.Text.TrimStartAndEnd()); }
	CORE_API static FText AsNumber(float Val, const FNumberFormattingOptions* const Options = nullptr); CORE_API static FText AsNumber(double Val, const FNumberFormattingOptions* const Options = nullptr); CORE_API static FText AsNumber(int32 Val, const FNumberFormattingOptions* const Options = nullptr); CORE_API static FText AsNumber(uint32 Val, const FNumberFormattingOptions* const Options = nullptr); CORE_API static FText AsNumber(int64 Val, const FNumberFormattingOptions* const Options = nullptr); CORE_API static FText AsPercent(double Val, const FNumberFormattingOptions* const Options = nullptr); CORE_API static FText AsPercent(float Val, const FNumberFormattingOptions* const Options = nullptr);
	CORE_API static FText Format(FText Fmt, const FFormatNamedArguments& InArguments); CORE_API static FText Format(FText Fmt, const FFormatOrderedArguments& InArguments);
	template <typename... ArgTypes> static FText Format(FText Fmt, ArgTypes... Args); static FText Join(const FText& Delimiter, const TArray<FText>& Args) { FString r; for (int32 i = 0; i < Args.Num(); ++i) { if (i) r += Delimiter.Text; r += Args[i].Text; } return FromString(MoveTemp(r)); }
private: FString Text;
};
class FFormatArgumentValue { public: FFormatArgumentValue(int32 V) : T(FText::AsNumber(V)) {} FFormatArgumentValue(uint32 V) : T(FText::AsNumber(V)) {} FFormatArgumentValue(int64 V) : T(FText::AsNumber(V)) {} FFormatArgumentValue(float V) : T(FText::AsNumber(V)) {} FFormatArgumentValue(double V) : T(FText::AsNumber(V)) {} FFormatArgumentValue(const FText& V) : T(V) {} FFormatArgumentValue(FText&& V) : T(MoveTemp(V)) {} const FText& FakeText() const { return T; } private: FText T; };
template <typename... ArgTypes> FText FText::Format(FText Fmt, ArgTypes... Args) { FFormatOrderedArguments a; a.Reserve(static_cast<int32>(sizeof...(Args))); (a.Add(FFormatArgumentValue(Args)), ...); return Format(MoveTemp(Fmt), a); }
namespace fake { template <SIZE_T N, SIZE_T M, SIZE_T K> FText Loc(const TCHAR (&)[N], const TCHAR (&)[M], const TCHAR (&T)[K]) { return FText::FromString(FString(T)); } }
#define NSLOCTEXT(InNamespace, InKey, InTextLiteral) fake::Loc(TEXT(InNamespace), TEXT(InKey), TEXT(InTextLiteral))
#define LOCTEXT(InKey, InTextLiteral) NSLOCTEXT(LOCTEXT_NAMESPACE, InKey, InTextLiteral)
#define INVTEXT(InTextLiteral) fake::Loc(TEXT(""), TEXT(""), TEXT(InTextLiteral))
#define LOCGEN_NUMBER(...)
