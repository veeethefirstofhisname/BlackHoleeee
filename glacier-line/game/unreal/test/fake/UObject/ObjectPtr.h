// CoreUObject: UObject/ObjectPtr.h
#pragma once
#include "CoreMinimal.h"
#include "UObject/ObjectMacros.h"
class UObject;
/// holds a UObject and never frees it. Only as a UPROPERTY it keeps the object alive
template <typename T> struct TObjectPtr {
	using ElementType = T; using InElementType = T;
	TObjectPtr() : P(nullptr) {} TObjectPtr(TYPE_OF_NULLPTR) : P(nullptr) {} TObjectPtr(const TObjectPtr&) = default; TObjectPtr(TObjectPtr&&) = default;
	template <typename U> requires (!std::is_same_v<U, T> && std::is_convertible_v<U*, T*>) FORCEINLINE TObjectPtr(const TObjectPtr<U>& Other) : P((UObject*)Other.Get()) {} template <typename U> requires (std::is_convertible_v<U*, T*>) FORCEINLINE TObjectPtr(U* Object) : P((UObject*)const_cast<std::remove_const_t<U>*>(Object)) {}
	template <typename U> requires (!std::is_convertible_v<U, TObjectPtr> && requires(const U& u) { static_cast<T*>(u); } && !std::is_pointer_v<U>) FORCEINLINE explicit TObjectPtr(const U& Object) : P((UObject*)static_cast<T*>(Object)) {} explicit TObjectPtr(T& Reference) : P((UObject*)&Reference) {}
	TObjectPtr& operator=(const TObjectPtr&) = default; TObjectPtr& operator=(TObjectPtr&&) = default; TObjectPtr& operator=(TYPE_OF_NULLPTR) { P = nullptr; return *this; } template <typename U> requires (std::is_convertible_v<U*, T*>) TObjectPtr& operator=(U* Object) { P = (UObject*)const_cast<std::remove_const_t<U>*>(Object); return *this; } template <typename U> requires (!std::is_same_v<U, T> && std::is_convertible_v<U*, T*>) TObjectPtr& operator=(const TObjectPtr<U>& Other) { P = (UObject*)Other.Get(); return *this; }
	template <typename U> requires (std::is_convertible_v<T*, U*>) bool operator==(const TObjectPtr<U>& Other) const { return P == (UObject*)Other.Get(); } bool operator==(const TObjectPtr& Other) const { return P == Other.P; } bool operator==(TYPE_OF_NULLPTR) const { return P == nullptr; } template <typename U> requires (std::is_convertible_v<U*, const T*> || std::is_convertible_v<T*, const U*>) bool operator==(U* Other) const { return (const void*)P == (const void*)Other; }
	explicit operator bool() const { return P != nullptr; } bool operator!() const { return P == nullptr; } T* Get() const { return (T*)P; } FORCEINLINE operator T*() const { return Get(); } FORCEINLINE T* operator->() const { return Get(); } FORCEINLINE T& operator*() const { return *Get(); } bool IsResolved() const { return true; } FString GetPathName() const { return P ? FakePath(P) : TEXT("None"); } FString GetName() const { return P ? FakeName(P) : TEXT("None"); }
	friend uint32 GetTypeHash(const TObjectPtr& V) { return PointerHash(V.P); }
private:
	UObject* P; static COREUOBJECT_API FString FakePath(const UObject* o); static COREUOBJECT_API FString FakeName(const UObject* o);
};
namespace fake { COREUOBJECT_API FString PathOf(const UObject* o); COREUOBJECT_API FString NameOf(const UObject* o); } template <typename T> FString TObjectPtr<T>::FakePath(const UObject* o) { return fake::PathOf(o); } template <typename T> FString TObjectPtr<T>::FakeName(const UObject* o) { return fake::NameOf(o); }
template <typename T> FORCEINLINE T* ToRawPtr(const TObjectPtr<T>& Ptr) { return Ptr.Get(); } template <typename T> FORCEINLINE T* ToRawPtr(T* Ptr) { return Ptr; } template <typename T> FORCEINLINE const TObjectPtr<T>& ToObjectPtr(const TObjectPtr<T>& P) { return P; } template <typename T> FORCEINLINE TObjectPtr<T> MakeObjectPtrUnsafe(const UObject* Obj) { return TObjectPtr<T>((T*)const_cast<UObject*>(Obj)); }
template <typename T, typename A> FORCEINLINE const TArray<T*, A>& ObjectPtrDecay(const TArray<TObjectPtr<T>, A>& Arr) { return reinterpret_cast<const TArray<T*, A>&>(Arr); }
template <typename T> struct TIsTObjectPtr { enum { Value = false }; }; template <typename T> struct TIsTObjectPtr<TObjectPtr<T>> { enum { Value = true }; };
