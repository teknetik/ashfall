// People data at run time: port/export/characters/people.json and the resident route networks
// (Unity Resources/PopulationTrialNetwork.json, ChildrenRoutineNetwork.json), copied by the importer's `people` step
// to Content/Ashfall/Data/Json/People/. Also the QA view of everyone (snapshot "people", command "peopleState").
#pragma once

#include "CoreMinimal.h"
#include "Subsystems/WorldSubsystem.h"
#include "AshfallPeopleSubsystem.generated.h"

class AAshfallPerson;
class FJsonObject;

/** Unity ResidentNetwork: authored, capsule-verified points and links in Unity space. */
struct ASHFALL_API FAshfallResidentNetwork
{
	struct FPoint
	{
		FString Zone;
		FString Label;
		FVector Position = FVector::ZeroVector;
		TArray<int32> Links;
		bool bDestination = false;
		float Facing = 0.f;
	};
	FString Name;
	TArray<FPoint> Points;

	bool Load(const FString& Path, FString& OutError);
	int32 Component(int32 Node) const;
	/** Nearest point (optionally in one zone), or INDEX_NONE. */
	int32 Nearest(const FVector& UnityPosition, const FString* Zone = nullptr) const;
	/** Breadth-first path from From to To, excluding From; empty when unreachable. */
	TArray<int32> FindPath(int32 From, int32 To) const;

private:
	mutable TArray<int32> Components;
};

UCLASS()
class ASHFALL_API UAshfallPeopleSubsystem : public UWorldSubsystem
{
	GENERATED_BODY()

public:
	static UAshfallPeopleSubsystem* Get(const UObject* WorldContext);

	/** Directory with people.json and the networks: <Content>/Ashfall/Data/Json/People. */
	static FString DataDirectory();

	/** people.json entry for a person, or null. Loads people.json on first use. */
	TSharedPtr<FJsonObject> FindEntry(FName PersonId);
	/** people.json "player" block (arm-pose profiles of the player), or null. */
	TSharedPtr<FJsonObject> PlayerEntry();
	const FAshfallResidentNetwork* GetNetwork(const FString& Name);
	int32 NumEntries();

	void Register(AAshfallPerson* Person);
	void Unregister(AAshfallPerson* Person);
	const TArray<TWeakObjectPtr<AAshfallPerson>>& GetPeople() const { return People; }

	// QA (development builds; the bridge calls these)
	void AppendQaSnapshot(const TSharedRef<FJsonObject>& Snapshot) const;
	/** peopleState: writes people-state.json (every person, clip, rate, ground) into Folder. */
	bool HandleQaCommand(const FString& Action, const TSharedPtr<FJsonObject>& Command, const FString& Folder, FString& OutError);

protected:
	virtual bool DoesSupportWorldType(const EWorldType::Type WorldType) const override;

private:
	void EnsureLoaded();
	TSharedPtr<FJsonObject> Document;
	TMap<FName, TSharedPtr<FJsonObject>> Entries;
	TMap<FString, TUniquePtr<FAshfallResidentNetwork>> Networks;
	TArray<TWeakObjectPtr<AAshfallPerson>> People;
	bool bLoaded = false;
};
