// The valley itself: every model of data/world.bin at its place, and the lamps that never move. Nothing here ever moves, only the lamps follow the clock and the eye.
#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "GlWorld.generated.h"

class UPackage;
class UPointLightComponent;
class UStaticMesh;
class UStaticMeshComponent;
namespace gl { struct Show; }

/// Stands once in the map (Content/Python/gl_level.py), always at the zero point: the places in the list are places in the world.
/// In the game it starts by itself and is ready after some seconds. In the window of the editor it shows the same valley, made of parts that are never saved
UCLASS(NotBlueprintable)
class GLACIERLINE_API AGlWorld : public AActor
{
	GENERATED_BODY()

public:
	AGlWorld();

	/// once for every picture of the game: lamps
	void Follow(const gl::Show& Now, float Seconds);
	/// everything stands (or cannot stand: then the log and Trouble() say why)
	bool IsReady() const;
	/// 0 to 1, for the loading picture
	double Progress() const;
	/// takes everything away, also in the middle of building. BuildAgain() brings it back
	void Clear();
	/// a sentence for the player when nothing at all could be shown, otherwise empty
	FString Trouble() const;

	/// show the valley in the window of the editor. Off saves much memory while working on other things
	UPROPERTY(EditAnywhere, Category = "Glacier Line")
	bool bPreview = true;

	/// in the window of the editor: the lamps that burn only in the dark are on
	UPROPERTY(EditAnywhere, Category = "Glacier Line")
	bool bLampsOfTheNight = false;

	/// takes everything away and reads the list again, for example after new models have been brought into the project
	UFUNCTION(CallInEditor, Category = "Glacier Line", meta = (DisplayName = "Build again"))
	void BuildAgain();

	virtual void BeginPlay() override;
	virtual void EndPlay(const EEndPlayReason::Type Reason) override;
	virtual void Destroyed() override;
	virtual void BeginDestroy() override;
	virtual void Tick(float Seconds) override;
	virtual bool ShouldTickIfViewportsOnly() const override;

private:
	struct FPlan;                                             // made by a worker thread
	struct FBuild;                                            // how far it is
	TSharedPtr<FBuild> Build;
	int32 Number = 0;                                         // of this start: a mesh that comes for an older one is thrown away

	/// beside the list of meshes in the plan, null as long as one is not there
	UPROPERTY(Transient, DuplicateTransient)
	TArray<TObjectPtr<UStaticMesh>> Meshes;

	UPROPERTY(Transient, DuplicateTransient)
	TArray<TObjectPtr<UStaticMeshComponent>> Parts;

	UPROPERTY(Transient, DuplicateTransient)
	TArray<TObjectPtr<UPointLightComponent>> Lamps;

	void Begin();
	void Stop();
	void Go();
	void Load();
	void Loaded(int32 Mesh, UPackage* Package);
	void MakePart(int32 Part);
	void MakeLamp(int32 Lamp);
	void LampsFollow(const FVector& Eye, double Dark, float Seconds);
	void Report() const;
};
