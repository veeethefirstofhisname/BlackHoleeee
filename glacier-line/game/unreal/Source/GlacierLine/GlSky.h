// Light, air, weather and the picture itself: sun and moon at their true places, atmosphere, clouds, fog, rain, lightning, light of the sky, exposure, and the numbers in MPC_Valley
// that move grass and water. The rules say hour and weather (gl::Air), everything else follows from the sun and is reckoned in lux, kilometres and EV100 as for a real camera.
#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "GlSky.generated.h"

class UDirectionalLightComponent;
class UExponentialHeightFogComponent;
class UInstancedStaticMeshComponent;
class UMaterialInstanceDynamic;
class UMaterialParameterCollection;
class UPostProcessComponent;
class USkyAtmosphereComponent;
class USkyLightComponent;
class UStaticMesh;
class UStaticMeshComponent;
class UTexture2D;
class UVolumetricCloudComponent;
namespace gl { struct Show; }

UCLASS(NotBlueprintable)
class GLACIERLINE_API AGlSky : public AActor
{
	GENERATED_BODY()

public:
	AGlSky();

	/// once per picture. Without it (editor, or before the first call) it is a beautiful morning at Hour
	void Show(const gl::Show& Now, float Seconds);

	/// hour of the day while no game runs
	UPROPERTY(EditAnywhere, Category = "Sky", meta = (ClampMin = "0", ClampMax = "24"))
	double Hour = 9.5;

	/// the whole picture brighter (+) or darker (-), in stops
	UPROPERTY(EditAnywhere, Category = "Sky", meta = (ClampMin = "-4", ClampMax = "4"))
	double Brighter = 0;

	/// The sun moves in steps of so many degrees: in between the shadows of everything that stands still are kept, which saves much time. 0 = it moves in every picture
	UPROPERTY(EditAnywhere, Category = "Sky", meta = (ClampMin = "0", ClampMax = "1"))
	double SunStep = .02;

	virtual void PostRegisterAllComponents() override;
	virtual void EndPlay(const EEndPlayReason::Type Reason) override;
#if WITH_EDITOR
	virtual void PostEditChangeProperty(FPropertyChangedEvent& Event) override;
#endif

protected:
	virtual void BeginPlay() override;

private:
	UPROPERTY(VisibleAnywhere, Category = "Sky")
	TObjectPtr<UDirectionalLightComponent> Sun;
	UPROPERTY(VisibleAnywhere, Category = "Sky")
	TObjectPtr<UDirectionalLightComponent> Moon;
	UPROPERTY(VisibleAnywhere, Category = "Sky")
	TObjectPtr<UDirectionalLightComponent> Bolt;
	UPROPERTY(VisibleAnywhere, Category = "Sky")
	TObjectPtr<USkyAtmosphereComponent> Atmosphere;
	UPROPERTY(VisibleAnywhere, Category = "Sky")
	TObjectPtr<UVolumetricCloudComponent> Clouds;
	UPROPERTY(VisibleAnywhere, Category = "Sky")
	TObjectPtr<UExponentialHeightFogComponent> Fog;
	UPROPERTY(VisibleAnywhere, Category = "Sky")
	TObjectPtr<USkyLightComponent> SkyLight;
	UPROPERTY(VisibleAnywhere, Category = "Sky")
	TObjectPtr<UPostProcessComponent> Picture;
	/// stars and the face of the moon, only if the material for it exists
	UPROPERTY(VisibleAnywhere, Category = "Sky")
	TObjectPtr<UStaticMeshComponent> Dome;
	/// drops around the eye
	UPROPERTY(VisibleAnywhere, Category = "Sky")
	TObjectPtr<UInstancedStaticMeshComponent> Rain;
	/// the fine water around the eye, with the waves on which the boats swim (models/lake/near.glm). It never moves: its material lays it around the eye, and leaves out the inside of the boats
	UPROPERTY(VisibleAnywhere, Category = "Sky")
	TObjectPtr<UStaticMeshComponent> NearLake;

	UPROPERTY(Transient)
	TObjectPtr<UMaterialInstanceDynamic> CloudLook;
	UPROPERTY(Transient)
	TObjectPtr<UMaterialInstanceDynamic> DomeLook;
	UPROPERTY(Transient)
	TObjectPtr<UMaterialInstanceDynamic> RainLook;
	UPROPERTY(Transient)
	TObjectPtr<UMaterialInstanceDynamic> LakeLook;
	/// waves and foam behind the boats around the eye, new in every picture (core/gl_wake.h)
	UPROPERTY(Transient)
	TObjectPtr<UTexture2D> WakePicture;
	UPROPERTY(Transient)
	TObjectPtr<UMaterialParameterCollection> Numbers;

	struct FState;
	TSharedPtr<FState> State;

	void Prepare();                                   // finds the materials, once
	void Still();                                     // the picture without a game
	void Apply(bool bJump);                           // everything from the numbers in State
	void Look(const gl::Show& Now, float Seconds);    // is there a roof, a tunnel, a vehicle around the eye
	void Drops(const gl::Show& Now, float Seconds);
	void Tell(const gl::Show* Now);                   // MPC_Valley
	void Trail(const gl::Show& Now);                  // waves and foam behind the boats
};
