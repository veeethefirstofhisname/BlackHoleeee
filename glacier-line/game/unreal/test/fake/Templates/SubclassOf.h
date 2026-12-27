// CoreUObject: Templates/SubclassOf.h
#pragma once
#include "UObject/Class.h"
template <typename T> class TSubclassOf {
public:
	using ElementType = T; TSubclassOf() {} TSubclassOf(TYPE_OF_NULLPTR) {} TSubclassOf(UClass* From) : Class(From) {} template <typename U> requires (std::is_convertible_v<U*, T*>) TSubclassOf(const TSubclassOf<U>& o) : Class(*o) {} TSubclassOf(const TObjectPtr<UClass>& From) : Class(From.Get()) {} TSubclassOf& operator=(UClass* From) { Class = From; return *this; } template <typename U> requires (std::is_convertible_v<U*, T*>) TSubclassOf& operator=(const TSubclassOf<U>& o) { Class = *o; return *this; }
	UClass* operator*() const { return Class && Class->IsChildOf(T::StaticClass()) ? Class : nullptr; } UClass* Get() const { return **this; } UClass* operator->() const { return **this; } operator UClass*() const { return **this; } T* GetDefaultObject() const { return Class ? Class->template GetDefaultObject<T>() : nullptr; } friend uint32 GetTypeHash(const TSubclassOf& p) { return PointerHash(p.Class); }
private: UClass* Class = nullptr;
};
