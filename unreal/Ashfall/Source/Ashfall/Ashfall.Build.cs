using UnrealBuildTool;

public class Ashfall : ModuleRules
{
	public Ashfall(ReadOnlyTargetRules Target) : base(Target)
	{
		PCHUsage = PCHUsageMode.UseExplicitOrSharedPCHs;

		// Superset for every area (core, game logic, UI, tests) so other agents need not edit this file.
		PublicDependencyModuleNames.AddRange(new string[] {
			"Core",
			"CoreUObject",
			"Engine",
			"InputCore",
			"EnhancedInput",
			"UMG",
			"Slate",
			"SlateCore",
			"CommonUI",
			"CommonInput",
			"Json",
			"JsonUtilities",
			"DeveloperSettings",
			"GameplayTags",
			"ApplicationCore",
			"RenderCore",
			"RHI",
			"AudioMixer",
			"HTTP"
		});

		// Module root, so headers include each other as "Core/...", "Player/...", "Game/...", "World/...", "UI/...".
		PublicIncludePaths.Add(ModuleDirectory);
	}
}
