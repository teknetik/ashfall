// Phase 2A/2B Navigation & Crowd AI tests: DetourCrowdAIController defaults/configuration and dynamic UNavModifierComponent
// obstacles on AAshfallVehicle, AAshfallBurnUnstableHazard, and AAshfallHomeDoor.
#include "Tests/AshfallTestHelpers.h"

#if WITH_DEV_AUTOMATION_TESTS

#include "AI/AshfallCrowdAIController.h"
#include "AI/AshfallStateTreeBuilder.h"
#include "Combat/AshfallBurnSubsystem.h"
#include "Combat/AshfallDroid.h"
#include "Companion/AshfallPip.h"
#include "Components/BoxComponent.h"
#include "Components/CapsuleComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "Interact/AshfallInteractActors.h"
#include "Misc/PackageName.h"
#include "NavAreas/NavArea_Default.h"
#include "NavAreas/NavArea_Null.h"
#include "NavModifierComponent.h"
#include "Navigation/CrowdFollowingComponent.h"
#include "Npc/AshfallPerson.h"
#include "StateTree.h"
#include "UObject/Package.h"
#include "Vehicles/AshfallVehicle.h"

#define ASHFALL_NAV_TEST(Class, Path) \
	IMPLEMENT_SIMPLE_AUTOMATION_TEST(Class, Path, AshfallTests::Flags) \
	bool Class::RunTest(const FString& Parameters)

ASHFALL_NAV_TEST(FAshfallCrowdControllerConfigTest, "Ashfall.Nav.CrowdControllerConfig")
{
	AAshfallCrowdAIController* Controller = NewObject<AAshfallCrowdAIController>(GetTransientPackage());
	TestNotNull(TEXT("controller created"), Controller);
	UCrowdFollowingComponent* Crowd = Controller ? Controller->GetCrowdFollowingComponent() : nullptr;
	TestNotNull(TEXT("CrowdFollowingComponent present"), Crowd);
	if (!Crowd)
	{
		return false;
	}

	TestTrue(TEXT("crowd simulation enabled"), Crowd->IsCrowdSimulationEnabled());
	TestEqual(TEXT("avoidance quality high"), Crowd->GetCrowdAvoidanceQuality(), ECrowdAvoidanceQuality::High);
	TestTrue(TEXT("separation enabled"), Crowd->IsCrowdSeparationEnabled());
	TestTrue(TEXT("obstacle avoidance enabled"), Crowd->IsCrowdObstacleAvoidanceEnabled());
	TestTrue(TEXT("anticipate turns enabled"), Crowd->IsCrowdAnticipateTurnsEnabled());
	TestTrue(TEXT("slowdown at goal enabled"), Crowd->IsCrowdSlowdownAtGoalEnabled());
	TestEqual(TEXT("default separation weight"), Crowd->GetCrowdSeparationWeight(), 2.0f);
	TestEqual(TEXT("default query range"), Crowd->GetCrowdCollisionQueryRange(), 250.0f);
	TestEqual(TEXT("default path optimization range"), Crowd->GetCrowdPathOptimizationRange(), 600.0f);

	Controller->ConfigureCrowdAgent(3.5f, 320.0f, 2, 0x0F);
	TestEqual(TEXT("updated separation weight"), Crowd->GetCrowdSeparationWeight(), 3.5f);
	TestEqual(TEXT("updated query range"), Crowd->GetCrowdCollisionQueryRange(), 320.0f);
	TestEqual(TEXT("configured avoidance group"), Controller->GetConfiguredAvoidanceGroup(), 2);
	TestEqual(TEXT("configured groups to avoid"), Controller->GetConfiguredGroupsToAvoid(), 0x0F);
	return true;
}

ASHFALL_NAV_TEST(FAshfallVehicleNavModifierTest, "Ashfall.Nav.VehicleNavModifier")
{
	AAshfallVehicle* Vehicle = NewObject<AAshfallVehicle>(GetTransientPackage());
	TestNotNull(TEXT("vehicle created"), Vehicle);
	if (!Vehicle)
	{
		return false;
	}

	UBoxComponent* Chassis = Vehicle->FindComponentByClass<UBoxComponent>();
	TestNotNull(TEXT("chassis present"), Chassis);
	if (Chassis)
	{
		TestFalse(TEXT("chassis does not statically affect navmesh"), Chassis->CanEverAffectNavigation());
	}

	UNavModifierComponent* Modifier = Vehicle->FindComponentByClass<UNavModifierComponent>();
	TestNotNull(TEXT("vehicle NavModifier present"), Modifier);
	if (Modifier)
	{
		TestEqual(TEXT("vehicle modifier uses NavArea_Null"), Modifier->AreaClass.Get(), UNavArea_Null::StaticClass());
		TestTrue(TEXT("vehicle modifier includes agent height"), static_cast<bool>(Modifier->bIncludeAgentHeight));
		TestTrue(TEXT("vehicle modifier extent covers chassis"), Modifier->FailsafeExtent.X >= Vehicle->ChassisHalfSize.X && Modifier->FailsafeExtent.Y >= Vehicle->ChassisHalfSize.Y);
	}
	return true;
}

ASHFALL_NAV_TEST(FAshfallBurnHazardNavModifierTest, "Ashfall.Nav.BurnUnstableHazardModifier")
{
	AAshfallBurnUnstableHazard* Hazard = NewObject<AAshfallBurnUnstableHazard>(GetTransientPackage());
	TestNotNull(TEXT("unstable hazard created"), Hazard);
	if (!Hazard)
	{
		return false;
	}

	FAshfallBurnHazardDef Def;
	Def.Id = TEXT("c_span");
	Def.Title = TEXT("Collapsed Span");
	Def.Kind = EAshfallBurnHazardKind::Span;
	Def.Size = FVector2D(4.0, 2.0);
	Hazard->Configure(TEXT("cinderline"), Def, EAshfallBurnCondition::Weak);

	UNavModifierComponent* Modifier = Hazard->FindComponentByClass<UNavModifierComponent>();
	TestNotNull(TEXT("hazard NavModifier present"), Modifier);
	if (!Modifier)
	{
		return false;
	}

	TestEqual(TEXT("intact span allows nav"), Modifier->AreaClass.Get(), UNavArea_Default::StaticClass());
	Hazard->Collapse();
	TestTrue(TEXT("hazard collapsed"), Hazard->bCollapsed);
	TestEqual(TEXT("collapsed span blocks nav"), Modifier->AreaClass.Get(), UNavArea_Null::StaticClass());

	Hazard->ResetState(EAshfallBurnCondition::Weak);
	TestFalse(TEXT("hazard reset"), Hazard->bCollapsed);
	TestEqual(TEXT("reset span restores nav"), Modifier->AreaClass.Get(), UNavArea_Default::StaticClass());
	return true;
}

ASHFALL_NAV_TEST(FAshfallHomeDoorNavModifierTest, "Ashfall.Nav.HomeDoorNavModifier")
{
	AAshfallHomeDoor* Door = NewObject<AAshfallHomeDoor>(GetTransientPackage());
	TestNotNull(TEXT("home door created"), Door);
	if (!Door)
	{
		return false;
	}

	UNavModifierComponent* Modifier = Door->FindComponentByClass<UNavModifierComponent>();
	TestNotNull(TEXT("door NavModifier present"), Modifier);
	if (Modifier)
	{
		TestEqual(TEXT("locked door initially blocks nav"), Modifier->AreaClass.Get(), UNavArea_Null::StaticClass());
		TestTrue(TEXT("door modifier includes agent height"), static_cast<bool>(Modifier->bIncludeAgentHeight));
	}
	return true;
}

ASHFALL_NAV_TEST(FAshfallShutterDoorNavModifierTest, "Ashfall.Nav.ShutterDoorNavModifier")
{
	AAshfallShutterDoor* Shutter = NewObject<AAshfallShutterDoor>(GetTransientPackage());
	TestNotNull(TEXT("shutter door created"), Shutter);
	if (!Shutter)
	{
		return false;
	}

	UNavModifierComponent* Modifier = Shutter->FindComponentByClass<UNavModifierComponent>();
	TestNotNull(TEXT("shutter NavModifier present"), Modifier);
	if (Modifier)
	{
		TestEqual(TEXT("open shutter allows nav"), Modifier->AreaClass.Get(), UNavArea_Default::StaticClass());
		TestTrue(TEXT("shutter modifier includes agent height"), static_cast<bool>(Modifier->bIncludeAgentHeight));
	}
	return true;
}

ASHFALL_NAV_TEST(FAshfallPersonCharacterAndCrowdTest, "Ashfall.Nav.PersonCharacterAndCrowdController")
{
	AAshfallPerson* Person = NewObject<AAshfallPerson>(GetTransientPackage());
	TestNotNull(TEXT("person created"), Person);
	if (!Person)
	{
		return false;
	}

	TestTrue(TEXT("person derives from ACharacter"), Person->IsA<ACharacter>());
	TestEqual(TEXT("person uses crowd controller"), Person->AIControllerClass.Get(), AAshfallCrowdAIController::StaticClass());
	TestEqual(TEXT("person auto-possesses"), Person->AutoPossessAI, EAutoPossessAI::PlacedInWorldOrSpawned);
	TestNotNull(TEXT("person Mesh alias bound to GetMesh()"), Person->Mesh);
	TestEqual(TEXT("person Mesh alias matches GetMesh()"), Person->Mesh, Person->GetMesh());
	TestNotNull(TEXT("person capsule exists"), Person->GetCapsuleComponent());
	TestNotNull(TEXT("person character movement exists"), Person->GetCharacterMovement());
	if (Person->GetCharacterMovement())
	{
		TestTrue(TEXT("person step height supports stairs"), Person->GetCharacterMovement()->MaxStepHeight >= 45.f);
	}
	return true;
}

ASHFALL_NAV_TEST(FAshfallPipCharacterAndStateTreeTest, "Ashfall.Nav.PipCharacterAndStateTree")
{
	AAshfallPip* Pip = NewObject<AAshfallPip>(GetTransientPackage());
	TestNotNull(TEXT("pip created"), Pip);
	if (!Pip)
	{
		return false;
	}

	TestTrue(TEXT("pip derives from ACharacter"), Pip->IsA<ACharacter>());
	TestEqual(TEXT("pip uses crowd controller"), Pip->AIControllerClass.Get(), AAshfallCrowdAIController::StaticClass());
	TestEqual(TEXT("pip auto-possesses"), Pip->AutoPossessAI, EAutoPossessAI::PlacedInWorldOrSpawned);
	TestNotNull(TEXT("pip capsule exists"), Pip->GetCapsuleComponent());

#if WITH_EDITOR
	UStateTree* Tree = NewObject<UStateTree>(GetTransientPackage());
	FString Error;
	const bool bBuilt = UAshfallStateTreeBuilder::BuildPipCompanionStateTree(Tree, Error);
	TestTrue(TEXT("ST_PipCompanion builds and compiles cleanly"), bBuilt);
	TestTrue(TEXT("ST_PipCompanion is ready to run"), Tree && Tree->IsReadyToRun());
#endif
	return true;
}

ASHFALL_NAV_TEST(FAshfallDroidCharacterAndStateTreeTest, "Ashfall.Nav.DroidCharacterAndStateTree")
{
	AAshfallDroid* Droid = NewObject<AAshfallDroid>(GetTransientPackage());
	TestNotNull(TEXT("droid created"), Droid);
	if (!Droid)
	{
		return false;
	}

	TestTrue(TEXT("droid derives from ACharacter"), Droid->IsA<ACharacter>());
	TestEqual(TEXT("droid uses crowd controller"), Droid->AIControllerClass.Get(), AAshfallCrowdAIController::StaticClass());
	TestEqual(TEXT("droid auto-possesses"), Droid->AutoPossessAI, EAutoPossessAI::PlacedInWorldOrSpawned);
	TestNotNull(TEXT("droid capsule exists"), Droid->GetCapsuleComponent());

#if WITH_EDITOR
	UStateTree* Tree = NewObject<UStateTree>(GetTransientPackage());
	FString Error;
	const bool bBuilt = UAshfallStateTreeBuilder::BuildDroidCombatStateTree(Tree, Error);
	TestTrue(TEXT("ST_DroidCombat builds and compiles cleanly"), bBuilt);
	TestTrue(TEXT("ST_DroidCombat is ready to run"), Tree && Tree->IsReadyToRun());
#endif
	return true;
}

ASHFALL_NAV_TEST(FAshfallStateTreeSavedAssetsTest, "Ashfall.Nav.StateTreeSavedAssetsLoad")
{
	for (const TCHAR* PkgPath : { TEXT("/Game/Ashfall/AI/ST_DroidCombat"), TEXT("/Game/Ashfall/AI/ST_PipCompanion") })
	{
		if (FPackageName::DoesPackageExist(PkgPath))
		{
			const FString ObjPath = FString::Printf(TEXT("%s.%s"), PkgPath, *FPackageName::GetShortName(PkgPath));
			UStateTree* Tree = LoadObject<UStateTree>(nullptr, *ObjPath);
			TestNotNull(TEXT("saved StateTree loads"), Tree);
			TestTrue(TEXT("saved StateTree is ready to run"), Tree && Tree->IsReadyToRun());
		}
	}
	return true;
}

#endif
