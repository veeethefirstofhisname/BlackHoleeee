// Not a part of Unreal: what the stand-ins know about the members of a class while the program runs (settings as text, references of objects, functions). Also used by the files that headers.py writes
#pragma once
#include "Fake.h"
#include "UObject/UnrealType.h"
#include "UObject/UObjectGlobals.h"
#include "Misc/ConfigCacheIni.h"
#include <functional>
#include <map>
#include <vector>
namespace fake {
// ---- names of the values of an enum ----
struct FEnumNames { const TCHAR* Name; std::vector<std::pair<const TCHAR*, int64>> Values; }; template <typename E> const FEnumNames* EnumNames() { return nullptr; }
#define FAKE_ENUM(E, ...) template <> const fake::FEnumNames* fake::EnumNames<E>() { using enum E; static const fake::FEnumNames N{TEXT(#E), {__VA_ARGS__}}; return &N; } template <> UEnum* StaticEnum<E>() { static UEnum* U = fake::MakeEnum(*fake::EnumNames<E>()); return U; }
#define FAKE_V(X) {TEXT(#X), (int64)X}
COREUOBJECT_API UEnum* MakeEnum(const FEnumNames& n);
// ---- text to value and back, as in an ini file ----
COREUOBJECT_API FString Bare(const TCHAR*& t);           // up to the next , or ) that does not belong to it; without quotes
COREUOBJECT_API bool Fields(const TCHAR*& t, const std::function<bool(const FString& Key, const TCHAR*& Value)>& f);          // (A=1,B=(C=2))
COREUOBJECT_API UObject* ObjectFromText(const FString& s, UClass* c); COREUOBJECT_API bool StructFromText(const UScriptStruct* s, const TCHAR*& t, void* p); COREUOBJECT_API FString StructToText(const UScriptStruct* s, const void* p);
template <typename V> bool FromText(const TCHAR*& t, V& v); template <typename V> FString ToText(const V& v);
template <typename V> bool FromText(const TCHAR*& t, V& v) {
	const auto num = [&](auto& a, const TCHAR* n, const FString& k, const TCHAR*& x) { if (!k.Equals(n, ESearchCase::IgnoreCase)) return false; return FromText(x, a); };
	if constexpr (std::is_same_v<V, bool>) { const FString s = Bare(t); if (!(s.Equals(TEXT("true"), ESearchCase::IgnoreCase) || s.Equals(TEXT("false"), ESearchCase::IgnoreCase) || s == TEXT("1") || s == TEXT("0") || s.Equals(TEXT("yes"), ESearchCase::IgnoreCase) || s.Equals(TEXT("no"), ESearchCase::IgnoreCase))) return false; v = s.ToBool(); return true; }
	else if constexpr (requires { typename V::EnumType; v.GetValue(); }) { typename V::EnumType e{}; if (!FromText(t, e)) return false; v = e; return true; }
	else if constexpr (std::is_enum_v<V>) { FString s = Bare(t); const FEnumNames* n = EnumNames<V>(); if (!n) { Hint("the names of an enum are not known to the stand-ins: " + Narrow(s)); return false; } int32 i = s.Find(TEXT("::"), ESearchCase::CaseSensitive, ESearchDir::FromEnd); if (i >= 0) s = s.Mid(i + 2); for (auto& e : n->Values) if (s.Equals(e.first, ESearchCase::IgnoreCase)) { v = (V)e.second; return true; } return false; }
	else if constexpr (std::is_arithmetic_v<V>) { const FString s = Bare(t); const TCHAR* e = nullptr; if (s.IsEmpty()) return false; if constexpr (std::is_floating_point_v<V>) v = (V)ToNumber(*s, &e); else { v = (V)ToWhole(*s, &e, 10); if (*e == '.') ToNumber(*s, &e); } return !*e || *e == 'f'; }
	else if constexpr (std::is_same_v<V, FString>) { v = Bare(t); return true; } else if constexpr (std::is_same_v<V, FName>) { v = FName(*Bare(t)); return true; } else if constexpr (std::is_same_v<V, FText>) { v = FText::FromString(Bare(t)); return true; }
	else if constexpr (std::is_same_v<V, FVector> || std::is_same_v<V, FVector3f>) return Fields(t, [&](const FString& k, const TCHAR*& x) { return num(v.X, TEXT("X"), k, x) || num(v.Y, TEXT("Y"), k, x) || num(v.Z, TEXT("Z"), k, x); }); else if constexpr (std::is_same_v<V, FVector2D> || std::is_same_v<V, FVector2f>) return Fields(t, [&](const FString& k, const TCHAR*& x) { return num(v.X, TEXT("X"), k, x) || num(v.Y, TEXT("Y"), k, x); });
	else if constexpr (std::is_same_v<V, FRotator>) return Fields(t, [&](const FString& k, const TCHAR*& x) { return num(v.Pitch, TEXT("Pitch"), k, x) || num(v.Yaw, TEXT("Yaw"), k, x) || num(v.Roll, TEXT("Roll"), k, x); }); else if constexpr (std::is_same_v<V, FLinearColor> || std::is_same_v<V, FColor>) return Fields(t, [&](const FString& k, const TCHAR*& x) { return num(v.R, TEXT("R"), k, x) || num(v.G, TEXT("G"), k, x) || num(v.B, TEXT("B"), k, x) || num(v.A, TEXT("A"), k, x); });
	else if constexpr (std::is_same_v<V, FSoftObjectPath>) { v = FSoftObjectPath(Bare(t)); return true; }
	else if constexpr (requires { v.ToSoftObjectPath(); }) { v = V(FSoftObjectPath(Bare(t))); return true; }
	else if constexpr (requires { V::StaticStruct(); }) return StructFromText(V::StaticStruct(), t, &v);
	else if constexpr (requires { { v.Get() } -> std::same_as<UClass*>; }) { v = (UClass*)ObjectFromText(Bare(t), UClass::StaticClass()); return true; }          // TSubclassOf
	else if constexpr (requires { typename V::ElementType; v.Get(); std::remove_const_t<typename V::ElementType>::StaticClass(); }) { v = (typename V::ElementType*)ObjectFromText(Bare(t), std::remove_const_t<typename V::ElementType>::StaticClass()); return true; }
	else if constexpr (requires { v.AddDefaulted_GetRef(); }) { while (*t == ' ') ++t; if (*t++ != '(') return false; v.Reset(); while (*t && *t != ')') { if (!FromText(t, v.AddDefaulted_GetRef())) return false; while (*t == ',' || *t == ' ') ++t; } if (*t) ++t; return true; }
	else { Hint("the stand-ins cannot read this kind of value from text: " + Narrow(FString(t))); return false; }
}
template <typename V> FString ToText(const V& v) {
	if constexpr (requires { typename V::EnumType; v.GetValue(); }) return ToText((typename V::EnumType)v.GetValue()); else if constexpr (std::is_same_v<V, bool>) return v ? TEXT("True") : TEXT("False"); else if constexpr (std::is_enum_v<V>) { if (const FEnumNames* n = EnumNames<V>()) for (auto& e : n->Values) if ((V)e.second == v) return e.first; return FString::FromInt((int32)v); } else if constexpr (std::is_floating_point_v<V>) return FString::Printf(TEXT("%f"), (double)v); else if constexpr (std::is_integral_v<V>) return FString::Printf(TEXT("%lld"), (int64)v);
	else if constexpr (std::is_same_v<V, FString>) return v; else if constexpr (std::is_same_v<V, FName> || std::is_same_v<V, FText> || std::is_same_v<V, FSoftObjectPath>) return v.ToString(); else if constexpr (requires { V::StaticStruct(); }) return StructToText(V::StaticStruct(), &v); else if constexpr (requires { v.ToSoftObjectPath(); }) return v.ToString(); else if constexpr (requires { { v.ToString() } -> std::convertible_to<FString>; }) return TEXT("(") + v.ToString().Replace(TEXT(" "), TEXT(",")) + TEXT(")");
	else if constexpr (requires { typename V::ElementType; v.Get(); std::remove_const_t<typename V::ElementType>::StaticClass(); }) return PathOf((const UObject*)v.Get()); else if constexpr (requires { v.Num(); v.GetData(); }) { FString s = TEXT("("); for (int32 i = 0; i < (int32)v.Num(); ++i) s += (i ? TEXT(",") : TEXT("")) + ToText(v[i]); return s + TEXT(")"); } else return TEXT("?");
}
// ---- one member ----
template <typename V, bool bFlag> FProperty* NewProperty(const TCHAR* Name) { FProperty* p; if constexpr (bFlag || std::is_same_v<V, bool>) p = new FBoolProperty; else if constexpr (std::is_same_v<V, float>) p = new FFloatProperty; else if constexpr (std::is_same_v<V, int32>) p = new FIntProperty; else if constexpr (requires { V::StaticStruct(); }) { FStructProperty* s = new FStructProperty; s->Struct = V::StaticStruct(); p = s; } else p = new FProperty; p->FakeName(Name); return p; }
constexpr bool IsFlagName(const char* n) { return n[0] == 'b' && n[1] >= 'A' && n[1] <= 'Z'; }
#define FAKE_PROP(T, M) []() -> FProperty* { using V = std::remove_cv_t<decltype(T::M)>; constexpr bool bFlag = std::is_same_v<V, uint8> && fake::IsFlagName(#M); FProperty* p = fake::NewProperty<V, bFlag>(TEXT(#M)); \
	[]<typename X>(FProperty* q) { if constexpr (requires { &X::M; }) q->FakeOffset = (int32)(std::size_t)((char*)&((X*)(void*)0x10000)->M - (char*)0x10000); (void)q; }.template operator()<T>(p); \
	p->FakeSet = [](const TCHAR*& t, void* o) -> bool { return [&]<typename X>(X* x) { if constexpr (bFlag) { bool b = false; if (!fake::FromText(t, b)) return false; x->M = b; } else { V v = x->M; if (!fake::FromText(t, v)) return false; x->M = v; } return true; }((T*)o); }; p->FakeGet = [](const void* o) -> FString { return [&]<typename X>(const X* x) { if constexpr (bFlag) return fake::ToText(x->M != 0); else { const V v = x->M; return fake::ToText(v); } }((const T*)o); }; return p; }()
// ---- a class, a struct ----
struct FClassInfo { const TCHAR* Name; const TCHAR* Module; UClass* (*Super)(); std::size_t Size, Align; uint32 Flags; void (*Make)(void*, const FObjectInitializer&); const TCHAR* Config; };
struct FFunctionInfo { const TCHAR* Name; uint32 Flags; void (*Call)(UObject*, void*); };
COREUOBJECT_API UClass* MakeClass(const FClassInfo& i); COREUOBJECT_API void AddFunctions(UClass* c, const std::vector<FFunctionInfo>& f); COREUOBJECT_API UScriptStruct* MakeStruct(const TCHAR* Name, const TCHAR* Module, UScriptStruct* Super, std::size_t Size, std::size_t Align, void (*Init)(void*), void (*End)(void*), void (*Copy)(void*, const void*));
struct COREUOBJECT_API FLater { FLater(std::function<void()> f); static void All(); };          // runs f when fake::Start() is called: the order in which the files of a program are set up is not known
template <typename T> void MakeOf(void* p, const FObjectInitializer& I) { if constexpr (std::is_constructible_v<T, const FObjectInitializer&>) ::new (p) T(I); else ::new (p) T(); }
#define FAKE_CLASS_CPP(T, Module, Flags, ...) UClass* T::StaticClass() { static UClass* C = nullptr; if (!C) { C = (UClass*)1; C = fake::MakeClass({TEXT(#T) + 1, TEXT(Module), []() -> UClass* { return Super::StaticClass(); }, sizeof(T), alignof(T), (uint32)(Flags) | CLASS_Native, fake::MakeOf<T>, nullptr}); for (FProperty* p : std::vector<FProperty*>{__VA_ARGS__}) C->FakeAdd(p); } return C; } static const fake::FLater PREPROCESSOR_JOIN(FakeLater_, __COUNTER__)([] { T::StaticClass(); });
#define FAKE_STRUCT_CPP(T, Module, ...) UScriptStruct* T::StaticStruct() { static UScriptStruct* S = nullptr; if (!S) { S = fake::MakeStruct(TEXT(#T) + 1, TEXT(Module), nullptr, sizeof(T), alignof(T), [](void* p) { ::new (p) T(); }, [](void* p) { ((T*)p)->~T(); }, [](void* a, const void* b) { *(T*)a = *(const T*)b; }); for (FProperty* p : std::vector<FProperty*>{__VA_ARGS__}) S->FakeAdd(p); } return S; }
// ---- calls to another computer (UFUNCTION with Server, Client, NetMulticast): goes to the same object there, a little later, or runs at once when it is at home here (fake_engine.cpp) ----
ENGINE_API void Rpc(UObject* Me, const TCHAR* Name, uint32 Flags, std::function<void(UObject*)> Call, int32 Bytes);
template <typename T> int32 SizeOf(const T& v) { if constexpr (requires { v.Num(); v.GetData(); }) { int32 n = 2; for (const auto& e : v) n += SizeOf(e); return n; } else if constexpr (std::is_same_v<T, FString>) return 4 + v.Len(); else return (int32)sizeof(T); }
// ---- files that Unreal would load ----
struct FAssetMaker { std::function<bool(const std::string& Package)> Has; std::function<UObject*(UPackage* Into, const std::string& Name, UClass* Wanted)> Make; }; COREUOBJECT_API std::vector<FAssetMaker>& Assets(); COREUOBJECT_API bool HasAsset(const std::string& Package); COREUOBJECT_API std::function<void(UObject* Asset)>& OnSaved();          // SavePackage calls it, for tests of importers
COREUOBJECT_API std::vector<std::function<void(FReferenceCollector&)>>& Roots();          // the engine names what must stay
COREUOBJECT_API void Loading(int32 Most);          // finishes so many of the packages that LoadPackageAsync was asked for
COREUOBJECT_API void Start();                          // makes all classes and their default objects
COREUOBJECT_API void Finish();                         // destroys every object
COREUOBJECT_API int32 CountObjects(); COREUOBJECT_API void EachObject(const std::function<void(UObject*)>& f); COREUOBJECT_API std::map<std::string, int> ObjectsByClass();
}
