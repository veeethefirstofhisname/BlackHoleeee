// Grass, flowers, small plants and stones around the eye, grown while the player moves. Which plant stands where is decided by the rules (core/gl_cover.h, core/gl_meadow.h);
// here they only become instances of meshes.
#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "GlMeadow.generated.h"

class UInstancedStaticMeshComponent;
class UStaticMesh;
namespace gl { class Hull; struct Cover; class Masks; }

UCLASS(NotBlueprintable, NotPlaceable, Transient)
class GLACIERLINE_API AGlMeadow : public AActor
{
	GENERATED_BODY()

public:
	AGlMeadow();

	/// All three have to live until Stop() or the end of the actor, and nobody may change them meanwhile: worker threads read them. Hull may be null: then the plants stand on the coarse ground.
	/// If the trees of the solid world (gl::Block::grow) are not made yet, they are made here, and that takes some seconds
	void Start(const gl::Hull* Hull, const gl::Cover* Cover, const gl::Masks* Masks);
	/// every frame, place of the camera in the world (centimetres)
	void Follow(const FVector& Eye);
	/// takes everything away and waits for the worker threads
	void Stop();
	/// everything around the eye has been grown and is on the screen (for the end of the loading picture)
	bool IsReady() const;
	/// how many plants exist now (not all of them are near enough to be seen)
	int32 Plants() const;

	virtual void EndPlay(const EEndPlayReason::Type Reason) override;
	virtual void BeginDestroy() override;

private:
	struct FBed;
	TSharedPtr<FBed> Bed;

	UPROPERTY(Transient)
	TArray<TObjectPtr<UStaticMesh>> Meshes;

	/// parts that are not used at the moment: not registered, without instances
	UPROPERTY(Transient)
	TArray<TObjectPtr<UInstancedStaticMeshComponent>> Spare;

	UPROPERTY(Transient)
	TArray<TObjectPtr<UInstancedStaticMeshComponent>> Used;

	UInstancedStaticMeshComponent* Take();
	void Give(UInstancedStaticMeshComponent* Part);
};
