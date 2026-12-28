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

		// Friends with a code (GlFriends.h): only when the owner has written the numbers of the free service into this file (README.md), and only when this engine has the library. Otherwise nothing of it is built, and the menu asks for addresses
		string Settings = Path.GetFullPath(Path.Combine(ModuleDirectory, "..", "..", "Content", "Data", "friends.json"));
		string Library = Path.Combine(EngineDirectory, "Source", "ThirdParty", "EOSSDK");
		bool bFriends = File.Exists(Settings) && Directory.Exists(Library);
		PrivateDefinitions.Add("GL_FRIENDS=" + (bFriends ? "1" : "0"));
		if (bFriends)
		{
			PrivateDependencyModuleNames.AddRange(new string[] { "EOSSDK", "EOSShared" });
			ExternalDependencies.Add(Settings);
		}
	}
}
