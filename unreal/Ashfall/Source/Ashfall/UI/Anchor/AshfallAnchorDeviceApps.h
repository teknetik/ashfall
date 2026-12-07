// The Anchor's last four applications (anchor area, wave 2):
//   Craft       - known and sealed schematics by group, ingredients have / need (pack first, then the home locker),
//                 tools, requirements, where each is made (which bench, hands-on or timed), the single pin;
//   Map         - Unity's world map on M: the survey pictures (Berms and city), places, Berms sites discovered within
//                 55 m, the respawn ring, the knock-down cross, the tracked mission, Home once leased;
//   Diagnostics - the Lattice: NCU used / total, sensor mode and range, modules and programs with install / enable;
//   Assistant   - the Field Slate on L: the Ward Archive reader (pages, links, sealed schematics, search) and the
//                 offline Archivist.
#pragma once

#include "CoreMinimal.h"
#include "UI/Anchor/AshfallAnchorApp.h"
#include "UI/Anchor/AshfallSlateArchive.h"
#include "AshfallAnchorDeviceApps.generated.h"

class UAshfallAnchorCells;
class UTextBlock;
class UEditableText;
class UTexture2D;
struct FAshfallCell;
struct FAshfallCellState;

/** World map data (port/data/world_map.json) and the discovery state saved as Unity's MapState ("map" section). */
struct ASHFALL_API FAshfallWorldMap
{
	struct FPlace { FString Id, Name, Kind; float X = 0.f, Z = 0.f, Radius = 0.f; };
	struct FLayer { FString Id, File; float XMin = 0.f, ZMin = 0.f, Width = 0.f, Height = 0.f; };
	TArray<FPlace> Places;
	TArray<FLayer> Layers;
	FVector2f Home = FVector2f::ZeroVector;
	FVector2f Gate = FVector2f(-69.f, -3.f);
	FString WaystationId = TEXT("waystation:berms");
	float SiteRadius = 55.f;
	bool bLoaded = false;
	// Discovery (Unity WorldMapDiscovery) and the last knock-down.
	TSet<FString> Found;
	bool bDowned = false;
	FVector2f DownedAt = FVector2f::ZeroVector;
	/** Last sampled player position (Unity x, z), where a knock-down is marked. */
	FVector2f LastPlayer = FVector2f::ZeroVector;

	static FAshfallWorldMap& Get();
	bool Load(const FString& JsonPath);
	bool LoadJson(const FString& Json);
	/** Marks the discoverable places within their radius of the player (Unity x, z); returns the new ones. The machine
	 *  depot waits for the primer's Depot step (WorldMapDiscovery.PrimerAllows). */
	TArray<FString> Visit(FVector2f Player, bool bDepotAllowed);
	TSharedPtr<class FJsonValue> Capture() const;
	void Apply(const TSharedPtr<class FJsonValue>& Value);
	FVector2f RespawnAt() const { return Found.Contains(WaystationId) ? WaystationAt() : Gate; }
	FVector2f WaystationAt() const;
	UTexture2D* LayerTexture(const FString& LayerId) const;
};

UCLASS()
class ASHFALL_API UAshfallAnchorCraftApp : public UAshfallAnchorApp
{
	GENERATED_BODY()
public:
	virtual void Refresh() override;
	virtual void FocusContent() override;
	virtual void AppendHints(TArray<FAshfallAnchorHint>& Out) const override;
	virtual void AppendCellsQa(TArray<TSharedPtr<FJsonValue>>& Out) const override;
	virtual void AppendStateQa(const TSharedRef<FJsonObject>& Out) const override;
	virtual bool HandleQa(const FString& Verb, const TSharedPtr<FJsonObject>& Args, FString& OutError) override;
protected:
	virtual void NativeOnInitialized() override;
private:
	void Paint(AshfallDraw::FCtx& C, FVector2f Size) const;
	void PaintRow(AshfallDraw::FCtx& C, const FAshfallCell& Cell, const FAshfallCellState& S, const FBox2f& R) const;
	void TogglePin();
	void UpdatePinButton();
	UPROPERTY(Transient) TObjectPtr<UAshfallAnchorCells> Cells;
	UPROPERTY(Transient) TObjectPtr<class UAshfallButton> PinButton;
	FString Selected;
	TArray<FString> Order;
};

UCLASS()
class ASHFALL_API UAshfallAnchorMapApp : public UAshfallAnchorApp
{
	GENERATED_BODY()
public:
	virtual void Refresh() override;
	virtual void TickApp(float Dt) override;
	virtual void FocusContent() override;
	virtual void AppendHints(TArray<FAshfallAnchorHint>& Out) const override;
	virtual void AppendStateQa(const TSharedRef<FJsonObject>& Out) const override;
	virtual bool HandleQa(const FString& Verb, const TSharedPtr<FJsonObject>& Args, FString& OutError) override;
	/** World (Unity x, z) to body units and back at the current view. */
	FVector2f ToView(FVector2f World) const;
protected:
	virtual void NativeOnInitialized() override;
	virtual FReply NativeOnKeyDown(const FGeometry& G, const FKeyEvent& K) override;
	virtual FReply NativeOnMouseWheel(const FGeometry& G, const FPointerEvent& E) override;
	virtual FReply NativeOnMouseButtonDown(const FGeometry& G, const FPointerEvent& E) override;
	virtual FReply NativeOnMouseButtonUp(const FGeometry& G, const FPointerEvent& E) override;
	virtual FReply NativeOnMouseMove(const FGeometry& G, const FPointerEvent& E) override;
private:
	void Paint(AshfallDraw::FCtx& C, FVector2f Size) const;
	/** The right column (Unity check-map frame): YOU ARE, TRACKED, IF YOU GO DOWN, PLACES. */
	void PaintSide(AshfallDraw::FCtx& C, FVector2f Size) const;
	void Recentre();
	UPROPERTY(Transient) TObjectPtr<class UAshfallPaint> View;
	UPROPERTY(Transient) TObjectPtr<class UAshfallPaint> Side;
	FVector2f Centre = FVector2f::ZeroVector;
	float Scale = 2.f;   // body units per metre
	FVector2f Player = FVector2f::ZeroVector;
	float PlayerYaw = 0.f;
	bool bHasTarget = false;
	FVector2f Target = FVector2f::ZeroVector;
	FString TargetLabel;
	bool bDragging = false;
	FVector2f DragFrom = FVector2f::ZeroVector, CentreFrom = FVector2f::ZeroVector;
	int32 Drawn = 0;
};

UCLASS()
class ASHFALL_API UAshfallAnchorDiagnosticsApp : public UAshfallAnchorApp
{
	GENERATED_BODY()
public:
	virtual void Refresh() override;
	virtual void FocusContent() override;
	virtual void AppendHints(TArray<FAshfallAnchorHint>& Out) const override;
	virtual void AppendCellsQa(TArray<TSharedPtr<FJsonValue>>& Out) const override;
	virtual void AppendStateQa(const TSharedRef<FJsonObject>& Out) const override;
protected:
	virtual void NativeOnInitialized() override;
private:
	void Paint(AshfallDraw::FCtx& C, FVector2f Size) const;
	void PaintRow(AshfallDraw::FCtx& C, const FAshfallCell& Cell, const FAshfallCellState& S, const FBox2f& R) const;
	void Act(bool bInstall);
	void AssignSelectedToHotbar(int32 SlotNo = 0);
	void UpdateButtons();
	UPROPERTY(Transient) TObjectPtr<UAshfallAnchorCells> Cells;
	UPROPERTY(Transient) TObjectPtr<class UAshfallButton> InstallButton;
	UPROPERTY(Transient) TObjectPtr<class UAshfallButton> EnableButton;
	UPROPERTY(Transient) TObjectPtr<class UAshfallButton> HotbarButton;
	FString Selected;
};

UCLASS()
class ASHFALL_API UAshfallAnchorSlateApp : public UAshfallAnchorApp
{
	GENERATED_BODY()
public:
	virtual void Refresh() override;
	virtual void FocusContent() override;
	virtual void AppendHints(TArray<FAshfallAnchorHint>& Out) const override;
	virtual void AppendCellsQa(TArray<TSharedPtr<FJsonValue>>& Out) const override;
	virtual void AppendStateQa(const TSharedRef<FJsonObject>& Out) const override;
	virtual bool HandleQa(const FString& Verb, const TSharedPtr<FJsonObject>& Args, FString& OutError) override;
	void Navigate(const FString& Address);
	void Ask(const FString& Question);
	UFUNCTION() void OnQueryCommitted(const FText& Text, ETextCommit::Type How);
protected:
	virtual void NativeOnInitialized() override;
private:
	void Paint(AshfallDraw::FCtx& C, FVector2f Size) const;
	void PaintRow(AshfallDraw::FCtx& C, const FAshfallCell& Cell, const FAshfallCellState& S, const FBox2f& R) const;
	void Layout();
	UPROPERTY(Transient) TObjectPtr<UAshfallAnchorCells> Cells;
	UPROPERTY(Transient) TObjectPtr<UEditableText> Query;
	UPROPERTY(Transient) TObjectPtr<class UScrollBox> PageScroll;
	UPROPERTY(Transient) TObjectPtr<class UVerticalBox> PageBox;
	FAshfallSlateArchive Archive;
	FAshfallSlateDoc Doc;
	FString Address;
	TArray<FString> History;
	TArray<const FAshfallSlatePage*> Results;
	FString Answer;
	bool bLoaded = false;
};
