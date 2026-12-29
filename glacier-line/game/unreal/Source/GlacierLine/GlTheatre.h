// Everything that moves, shines and sounds: turns the lists of the rules (core/gl_show.h: things, lights, sounds) into parts of the world, once for every picture. The rules decide what is there; here is only remembered
// which part belongs to which key, so that a picture in which nothing changes costs next to nothing.
#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "GlTheatre.generated.h"

class UActorComponent;
class UReverbEffect;
class USoundAttenuation;
namespace gl { struct Show; }

UCLASS(NotBlueprintable, NotPlaceable, Transient)
class GLACIERLINE_API AGlTheatre : public AActor
{
	GENERATED_BODY()

public:
	AGlTheatre();

	/// makes the world look and sound like the list. Seconds: real time since the last picture. The first call loads the vehicles and the sounds and takes a moment
	void Show(const gl::Show& Now, float Seconds);
	/// takes everything away and stops every sound at once (menu, change of the map). What has been loaded stays loaded
	void Clear();

	virtual void EndPlay(const EEndPlayReason::Type Reason) override;

private:
	struct FStage;                                    // what stands on the stage, in the .cpp because it knows the rules
	TSharedPtr<FStage> Stage;

	/// models, movements and sounds that were needed once: the stage only has plain pointers to them
	UPROPERTY(Transient)
	TArray<TObjectPtr<UObject>> Assets;

	/// every part that the stage has made and not yet destroyed
	UPROPERTY(Transient)
	TArray<TObjectPtr<UActorComponent>> Parts;

	/// how sounds with a place are heard
	UPROPERTY(Transient)
	TObjectPtr<USoundAttenuation> Hearing;

	/// how the place around the ear sounds: two of every kind of gl::Room, because the engine only looks at the numbers again when the object is another one
	UPROPERTY(Transient)
	TArray<TObjectPtr<UReverbEffect>> Echoes;
};
