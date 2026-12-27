// CoreUObject: UObject/GarbageCollection.h
#pragma once
#include "UObject/UObjectGlobals.h"
#include "CoreGlobals.h"
#define GARBAGE_COLLECTION_KEEPFLAGS (GIsEditor ? RF_Standalone : RF_NoFlags)
