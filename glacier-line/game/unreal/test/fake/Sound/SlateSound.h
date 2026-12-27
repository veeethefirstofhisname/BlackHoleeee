// SlateCore: Sound/SlateSound.h
#pragma once
#include "CoreMinimal.h"
#include "UObject/ObjectPtr.h"
struct FSlateSound { UObject* GetResourceObject() const { return Object; } void SetResourceObject(UObject* o) { Object = o; } private: TObjectPtr<UObject> Object; };
