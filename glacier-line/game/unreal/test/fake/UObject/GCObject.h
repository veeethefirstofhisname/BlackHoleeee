// CoreUObject: UObject/GCObject.h
#pragma once
#include "UObject/UObjectGlobals.h"
/// a plain C++ class that holds objects: AddReferencedObjects names them
class COREUOBJECT_API FGCObject { public: FGCObject(); FGCObject(FGCObject const&); virtual ~FGCObject(); FGCObject& operator=(const FGCObject&) { return *this; } virtual void AddReferencedObjects(FReferenceCollector& Collector) = 0; virtual FString GetReferencerName() const = 0; virtual bool GetReferencerPropertyName(UObject* Object, FString& OutPropertyName) const { (void)Object; (void)OutPropertyName; return false; } };
