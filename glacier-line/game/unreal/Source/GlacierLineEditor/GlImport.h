// Makes the meshes of the game out of the model files (DESIGN.md, sections 2, 3 and 8). Only in the editor, called from Python (Content/Python/gl_models.py):
//     unreal.GlImport.import_models(files, names)          files: whole paths of .glm files; names: the same models as the rules call them, "land/3_-2", "loco"
#pragma once

#include "CoreMinimal.h"
#include "Kismet/BlueprintFunctionLibrary.h"
#include "GlImport.generated.h"

class UMaterial;
class UMaterialExpression;

UCLASS()
class GLACIERLINEEDITOR_API UGlImport : public UBlueprintFunctionLibrary
{
	GENERATED_BODY()

public:
	/// Makes a mesh out of every file, many at once, and saves them. A mesh that is up to date (see ModelIsNew) is left alone.
	/// Returns how many of these models are on the disk and up to date afterwards. What went wrong stands in the log and in FailedModels
	UFUNCTION(BlueprintCallable, Category = "Glacier Line")
	static int32 ImportModels(const TArray<FString>& Files, const TArray<FString>& Names);

	/// Names of the models that the last call of ImportModels could not make
	UFUNCTION(BlueprintCallable, Category = "Glacier Line")
	static TArray<FString> FailedModels();

	/// Whether the mesh of this model has to be made (again): it is missing, or it was made from another file or by an older importer, or one of its materials was missing then and is there now.
	/// Stamp: what StampOf says about the file, or simply the path of the .glm file
	UFUNCTION(BlueprintCallable, Category = "Glacier Line")
	static bool ModelIsNew(const FString& Name, const FString& Stamp);

	/// From what a mesh is made: version of the importer, size and date of the file. Empty if there is no such file
	UFUNCTION(BlueprintCallable, Category = "Glacier Line")
	static FString StampOf(const FString& File);

	/// True: from now on ImportModels makes every model, also those that are up to date
	UFUNCTION(BlueprintCallable, Category = "Glacier Line")
	static void MakeAll(bool bAll);

	/// A name as it may stand in the name of an asset: every sign that is not allowed becomes _, only - becomes m
	UFUNCTION(BlueprintCallable, Category = "Glacier Line")
	static FString Clean(const FString& Text);

	/// Connects an output of a node with one of the two inputs of a material that Python does not see: "ClearCoat" or "ClearCoatRoughness" (varnish of locomotive and cars)
	UFUNCTION(BlueprintCallable, Category = "Glacier Line")
	static bool ConnectMaterialInput(UMaterialExpression* Node, const FString& Output, UMaterial* Material, const FString& Pin);
};
