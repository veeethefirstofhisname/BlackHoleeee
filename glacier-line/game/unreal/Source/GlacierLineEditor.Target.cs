// The editor with the game and with the importer of the models
using UnrealBuildTool;

public class GlacierLineEditorTarget : TargetRules
{
	public GlacierLineEditorTarget(TargetInfo Target) : base(Target)
	{
		Type = TargetType.Editor;
		DefaultBuildSettings = BuildSettingsVersion.Latest;
		IncludeOrderVersion = EngineIncludeOrderVersion.Latest;
		ExtraModuleNames.AddRange(new string[] { "GlacierLine", "GlacierLineEditor" });
	}
}
