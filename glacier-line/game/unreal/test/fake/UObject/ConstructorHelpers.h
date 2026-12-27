// CoreUObject: UObject/ConstructorHelpers.h
#pragma once
#include "UObject/UObjectGlobals.h"
#include "UObject/ObjectPtr.h"
struct COREUOBJECT_API ConstructorHelpers {
	struct FGCObjectFake {};
	template <class T> struct FObjectFinder : public FGCObjectFake { TObjectPtr<T> Object; FObjectFinder(const TCHAR* ObjectToFind, uint32 InLoadFlags = LOAD_None) { CheckIfIsInConstructor(ObjectToFind); Object = LoadObject<T>(nullptr, ObjectToFind, nullptr, InLoadFlags); if (!Object) FailedToFind(ObjectToFind); } bool Succeeded() const { return !!Object; } }; template <class T> struct FObjectFinderOptional { private: TObjectPtr<T> Object; const TCHAR* Name; public: FObjectFinderOptional(const TCHAR* n) : Name(n) {} T* Get() { if (!Object && Name) { Object = LoadObject<T>(nullptr, Name); Name = nullptr; } return Object; } bool Succeeded() { return Get() != nullptr; } };
	template <class T> struct FClassFinder { TSubclassOf<T> Class; FClassFinder(const TCHAR* n) { CheckIfIsInConstructor(n); Class = StaticLoadClass(T::StaticClass(), nullptr, n); } bool Succeeded() const { return !!*Class; } }; static void FailedToFind(const TCHAR* ObjectToFind); static void CheckIfIsInConstructor(const TCHAR* ObjectToFind);
};
