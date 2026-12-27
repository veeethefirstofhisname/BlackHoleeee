// CoreUObject: UObject/Field.h
#pragma once
#include "CoreMinimal.h"
#include "UObject/NameTypes.h"
#include "UObject/ObjectMacros.h"
class UStruct;
class COREUOBJECT_API FField { public: virtual ~FField() {} FString GetName() const { return NamePrivate.ToString(); } FName GetFName() const { return NamePrivate; } UStruct* GetOwnerStruct() const { return FakeOwner; } bool IsA(const char* k) const { return FakeIs(k); } FField* Next = nullptr; protected: friend struct fake::FAccess; FName NamePrivate; UStruct* FakeOwner = nullptr; virtual bool FakeIs(const char* k) const { (void)k; return false; } template <typename T> friend T* CastField(FField* f); };
