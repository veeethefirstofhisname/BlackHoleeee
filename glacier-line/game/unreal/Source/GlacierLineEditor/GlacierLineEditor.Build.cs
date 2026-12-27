// Only in the editor: makes the meshes out of the model files (GlImport.h)
using System.IO;
using UnrealBuildTool;

public class GlacierLineEditor : ModuleRules
{
	public GlacierLineEditor(ReadOnlyTargetRules Target) : base(Target)
	{
		CppStandard = CppStandardVersion.Cpp20;
		PCHUsage = PCHUsageMode.UseExplicitOrSharedPCHs;
		bUseUnity = false;
		bEnableExceptions = false;
		// reading a .glm file is part of the plain C++ of the rules
		PrivateIncludePaths.Add(Path.GetFullPath(Path.Combine(ModuleDirectory, "..", "..", "..", "core")));
		PublicDependencyModuleNames.AddRange(new string[] { "Core", "CoreUObject", "Engine" });
		PrivateDependencyModuleNames.AddRange(new string[] { "AssetRegistry", "MeshDescription", "StaticMeshDescription", "PhysicsCore" });
	}
}
