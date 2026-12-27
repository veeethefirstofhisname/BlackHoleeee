// CoreUObject: UObject/Interface.h
#pragma once
#include "UObject/Object.h"
#include "UObject/UObjectGlobals.h"
class COREUOBJECT_API UInterface : public UObject { FAKE_CLASS(UInterface, UObject) UInterface(const FObjectInitializer& I = FObjectInitializer::Get()); }; class COREUOBJECT_API IInterface { protected: virtual ~IInterface() {} };
