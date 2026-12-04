#include "Core/AshfallLandmark.h"

#include "Components/SceneComponent.h"
#include "EngineUtils.h"

AAshfallLandmark::AAshfallLandmark()
{
	PrimaryActorTick.bCanEverTick = false;
	RootComponent = CreateDefaultSubobject<USceneComponent>(TEXT("Root"));
	SetHidden(true);
}

AAshfallLandmark* AAshfallLandmark::Find(const UWorld* World, FName Id)
{
	if (!World || Id.IsNone())
	{
		return nullptr;
	}
	for (TActorIterator<AAshfallLandmark> It(World); It; ++It)
	{
		if (It->LandmarkId == Id)
		{
			return *It;
		}
	}
	return nullptr;
}
