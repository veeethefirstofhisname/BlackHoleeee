// The game
using UnrealBuildTool;

public class GlacierLineTarget : TargetRules
{
	public GlacierLineTarget(TargetInfo Target) : base(Target)
	{
		Type = TargetType.Game;
		// an engine from the launcher is already built with the newest settings: older ones here would ask for a build of the whole engine
		DefaultBuildSettings = BuildSettingsVersion.Latest;
		IncludeOrderVersion = EngineIncludeOrderVersion.Latest;
		ExtraModuleNames.Add("GlacierLine");
	}
}
