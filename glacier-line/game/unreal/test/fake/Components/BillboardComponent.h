// Engine: Components/BillboardComponent.h
#pragma once
#include "CoreMinimal.h"
#include "Components/PrimitiveComponent.h"
class UTexture2D;
class ENGINE_API UBillboardComponent : public UPrimitiveComponent { FAKE_CLASS(UBillboardComponent, UPrimitiveComponent) UBillboardComponent(const FObjectInitializer& ObjectInitializer = FObjectInitializer::Get()); TObjectPtr<UTexture2D> Sprite; uint8 bIsScreenSizeScaled : 1 = 0; float ScreenSize = .0025f; virtual void SetSprite(UTexture2D* NewSprite) { Sprite = NewSprite; } protected: virtual void FakeVisit(fake::FRefs& r) override { Super::FakeVisit(r); fake::Refer(r, Sprite); } };
