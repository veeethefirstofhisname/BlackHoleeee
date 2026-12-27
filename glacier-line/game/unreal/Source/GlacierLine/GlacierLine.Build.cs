// The game itself: shows what the rules in ../core decide (DESIGN.md)
using System.IO;
using UnrealBuildTool;

public class GlacierLine : ModuleRules
{
	public GlacierLine(ReadOnlyTargetRules Target) : base(Target)
	{
		CppStandard = CppStandardVersion.Cpp20;
		PCHUsage = PCHUsageMode.UseExplicitOrSharedPCHs;
		// every file for itself: a missing include shows at once, and short names of two files never meet
		bUseUnity = false;
		bEnableExceptions = false;
		// the rules: plain C++ without an engine, used as headers (GlCore.h)
		PrivateIncludePaths.Add(Path.GetFullPath(Path.Combine(ModuleDirectory, "..", "..", "..", "core")));
		PublicDependencyModuleNames.AddRange(new string[] { "Core", "CoreUObject", "Engine", "InputCore" });
		// words, instruments and menu; clipboard; the address of this computer that the menu shows to friends; graphics card
		PrivateDependencyModuleNames.AddRange(new string[] { "Slate", "SlateCore", "ApplicationCore", "Sockets", "RenderCore", "RHI" });
	}
}
