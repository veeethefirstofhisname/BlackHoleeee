// CoreUObject: UObject/StrongObjectPtrTemplates.h
#pragma once
#include "UObject/StrongObjectPtrTemplatesFwd.h"
#include "UObject/ObjectPtr.h"
namespace fake { COREUOBJECT_API void Hold(const UObject* o, int32 By); }
/// keeps the object alive where a UPROPERTY is not possible
template <typename T> class TStrongObjectPtr {
public:
	using ElementType = T; TStrongObjectPtr() {} TStrongObjectPtr(TYPE_OF_NULLPTR) {} explicit TStrongObjectPtr(T* o) { Reset(o); } TStrongObjectPtr(const TStrongObjectPtr& o) { Reset(o.Get()); } TStrongObjectPtr(TStrongObjectPtr&& o) : P(o.P) { o.P = nullptr; } template <typename U> requires (std::is_convertible_v<U*, T*>) TStrongObjectPtr(const TStrongObjectPtr<U>& o) { Reset(o.Get()); } ~TStrongObjectPtr() { Reset(); }
	TStrongObjectPtr& operator=(const TStrongObjectPtr& o) { Reset(o.Get()); return *this; } TStrongObjectPtr& operator=(TStrongObjectPtr&& o) { if (this != &o) { Reset(); P = o.P; o.P = nullptr; } return *this; } T& operator*() const { check(IsValid()); return *P; } T* operator->() const { check(IsValid()); return P; } bool IsValid() const { return P != nullptr; } explicit operator bool() const { return P != nullptr; } T* Get() const { return P; } void Reset() { Reset(nullptr); } void Reset(T* n) { if (n) fake::Hold((const UObject*)n, 1); if (P) fake::Hold((const UObject*)P, -1); P = n; } friend uint32 GetTypeHash(const TStrongObjectPtr& p) { return PointerHash(p.P); } template <typename U> bool operator==(const TStrongObjectPtr<U>& o) const { return P == o.Get(); } bool operator==(TYPE_OF_NULLPTR) const { return !P; }
private: T* P = nullptr;
};
