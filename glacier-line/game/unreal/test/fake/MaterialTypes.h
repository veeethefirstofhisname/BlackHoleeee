// Engine: MaterialTypes.h
#pragma once
#include "CoreMinimal.h"
#include "Containers/EnumAsByte.h"
enum EMaterialParameterAssociation : int { LayerParameter, BlendParameter, GlobalParameter }; struct FMaterialParameterInfo { FName Name; TEnumAsByte<EMaterialParameterAssociation> Association = GlobalParameter; int32 Index = INDEX_NONE; FMaterialParameterInfo(const TCHAR* InName) : Name(InName) {} FMaterialParameterInfo(const FName& InName = NAME_None) : Name(InName) {} }; struct FHashedMaterialParameterInfo { FName FakeName; FHashedMaterialParameterInfo(const FName& InName = NAME_None) : FakeName(InName) {} FHashedMaterialParameterInfo(const TCHAR* InName) : FakeName(InName) {} FHashedMaterialParameterInfo(const FMaterialParameterInfo& i) : FakeName(i.Name) {} };
