// Engine: Components/RectLightComponent.h
#pragma once
#include "CoreMinimal.h"
#include "Components/LocalLightComponent.h"
class ENGINE_API URectLightComponent : public ULocalLightComponent { FAKE_CLASS(URectLightComponent, ULocalLightComponent) URectLightComponent(const FObjectInitializer& ObjectInitializer = FObjectInitializer::Get()); float SourceWidth = 64.f, SourceHeight = 64.f, BarnDoorAngle = 88.f, BarnDoorLength = 20.f; FAKE_SET(SetSourceWidth, float, SourceWidth) FAKE_SET(SetSourceHeight, float, SourceHeight) FAKE_SET(SetBarnDoorAngle, float, BarnDoorAngle) FAKE_SET(SetBarnDoorLength, float, BarnDoorLength) };
