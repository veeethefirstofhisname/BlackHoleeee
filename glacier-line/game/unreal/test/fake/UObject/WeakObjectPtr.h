// CoreUObject: UObject/WeakObjectPtr.h
#pragma once
#include "CoreMinimal.h"
class UObject;
struct COREUOBJECT_API FWeakObjectPtr {
	FWeakObjectPtr() {} FWeakObjectPtr(TYPE_OF_NULLPTR) {} FWeakObjectPtr(const UObject* Object) { *this = Object; } void operator=(const UObject* Object) { Id = Object ? fake::WeakOf(Object) : 0; } void Reset() { Id = 0; } bool operator==(const FWeakObjectPtr& o) const { return Id == o.Id || (!IsValid() && !o.IsValid()); } bool operator==(TYPE_OF_NULLPTR) const { return !IsValid(); }
	UObject* Get() const { return (UObject*)fake::WeakGet(Id); } UObject* Get(bool) const { return Get(); } UObject* GetEvenIfUnreachable() const { return Get(); } bool IsValid() const { return fake::WeakAlive(Id); } bool IsValid(bool bEvenIfPendingKill, bool bThreadsafeTest = false) const { (void)bThreadsafeTest; return bEvenIfPendingKill ? fake::WeakGet(Id) != nullptr : IsValid(); } bool IsStale() const { return Id && !IsValid(); } bool IsExplicitlyNull() const { return Id == 0; } uint32 GetTypeHash() const { return ::GetTypeHash(Id); }
	uint64 Id = 0;
};
FORCEINLINE uint32 GetTypeHash(const FWeakObjectPtr& P) { return P.GetTypeHash(); }
