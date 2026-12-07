using UnrealBuildTool;

public class Ashfall : ModuleRules
{
	public Ashfall(ReadOnlyTargetRules Target) : base(Target)
	{
		PCHUsage = PCHUsageMode.UseExplicitOrSharedPCHs;

		// Pruned dependency list for Ashfall runtime, UI, AI, animation, audio, and tests.
		PublicDependencyModuleNames.AddRange(new string[] {
			"Core",
			"CoreUObject",
			"Engine",
			"InputCore",
			"EnhancedInput",
			"UMG",
			"Slate",
			"SlateCore",
			"CommonInput",
			"Json",
			"ApplicationCore",
			"RenderCore",
			"RHI",
			"HTTP",
			"AnimGraphRuntime",
			"AnimationCore",
			"ControlRig",
			"RigVM",
			"NavigationSystem",
			"AIModule",
			"StateTreeModule",
			"GameplayStateTreeModule",
			"Niagara",
			"MetasoundEngine",
			"MetasoundFrontend",
			"SkeletalMerging",
			"PhysicsCore",
			"HairStrandsCore",
			"PoseSearch",
			"AnimationWarpingRuntime",
			"RigLogicModule",
			"CinematicCamera",
			"LevelSequence",
			"MovieScene",
			"ClothingSystemRuntimeCommon",
			"ChaosCloth"
		});

		if (Target.bBuildEditor)
		{
			PrivateDependencyModuleNames.AddRange(new string[] {
				"UnrealEd",
				"MeshDescription",
				"StaticMeshDescription",
				"AnimGraph",
				"BlueprintGraph",
				"ControlRigDeveloper",
				"StateTreeEditorModule",
				"MetasoundEditor",
				"MetasoundGraphCore",
				"MetasoundStandardNodes",
				"PoseSearchEditor",
				"AnimationWarpingEditor",
				"ClothingSystemEditor",
				"ClothingSystemEditorInterface",
				"SkeletalMeshEditor"
			});
		}

		// Module root, so headers include each other as "Core/...", "Player/...", "Game/...", "World/...", "UI/...".
		PublicIncludePaths.Add(ModuleDirectory);
	}
}
