// CoreUObject: UObject/WeakObjectPtrTemplates.h
#pragma once
#include "UObject/WeakObjectPtr.h"
#include "UObject/WeakObjectPtrTemplatesFwd.h"
#include "UObject/ObjectPtr.h"
/// does not keep the object alive and knows when it is gone. Get() gives null then
template <class T> struct TWeakObjectPtr : private FWeakObjectPtr {
	using ElementType = T;
	TWeakObjectPtr() {} TWeakObjectPtr(TYPE_OF_NULLPTR) {} template <typename U> requires (std::is_convertible_v<U*, T*>) TWeakObjectPtr(U* Object) : FWeakObjectPtr((const UObject*)Object) {} template <typename U> requires (std::is_convertible_v<U*, T*>) TWeakObjectPtr(const TObjectPtr<U>& Object) : FWeakObjectPtr((const UObject*)Object.Get()) {} template <typename U> requires (std::is_convertible_v<U*, T*>) TWeakObjectPtr(const TWeakObjectPtr<U>& Other) : FWeakObjectPtr(reinterpret_cast<const FWeakObjectPtr&>(Other)) {}
	template <typename U> requires (std::is_convertible_v<U*, T*>) TWeakObjectPtr& operator=(U* Object) { FWeakObjectPtr::operator=((const UObject*)Object); return *this; } template <typename U> requires (std::is_convertible_v<U*, T*>) TWeakObjectPtr& operator=(const TObjectPtr<U>& Object) { FWeakObjectPtr::operator=((const UObject*)Object.Get()); return *this; }
	T* Get() const { return (T*)FWeakObjectPtr::Get(); } T* Get(bool b) const { return (T*)FWeakObjectPtr::Get(b); } T* GetEvenIfUnreachable() const { return Get(); } T& operator*() const { return *Get(); } T* operator->() const { return Get(); } explicit operator bool() const { return IsValid(); }
	using FWeakObjectPtr::Reset; using FWeakObjectPtr::IsValid; using FWeakObjectPtr::IsStale; using FWeakObjectPtr::IsExplicitlyNull; using FWeakObjectPtr::GetTypeHash;
	template <typename U> bool operator==(const TWeakObjectPtr<U>& o) const { return Get() == o.Get(); } template <typename U> requires (std::is_convertible_v<U*, const T*> || std::is_convertible_v<T*, const U*>) bool operator==(U* o) const { return (const void*)Get() == (const void*)o; } bool operator==(TYPE_OF_NULLPTR) const { return !IsValid(); } friend uint32 GetTypeHash(const TWeakObjectPtr& p) { return p.GetTypeHash(); }
};
template <typename T> [[nodiscard]] FORCEINLINE TWeakObjectPtr<T> MakeWeakObjectPtr(T* Ptr) { return TWeakObjectPtr<T>(Ptr); } template <typename T> [[nodiscard]] FORCEINLINE TWeakObjectPtr<T> MakeWeakObjectPtr(TObjectPtr<T> Ptr) { return TWeakObjectPtr<T>(Ptr); }
