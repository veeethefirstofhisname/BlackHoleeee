// Engine: Engine/DirectionalLight.h
#pragma once
#include "CoreMinimal.h"
#include "Engine/Light.h"
class ENGINE_API ADirectionalLight : public ALight { FAKE_CLASS(ADirectionalLight, ALight) ADirectionalLight(const FObjectInitializer& ObjectInitializer = FObjectInitializer::Get()); };
