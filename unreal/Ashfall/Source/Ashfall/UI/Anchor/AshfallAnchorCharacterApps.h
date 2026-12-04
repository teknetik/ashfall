// The Anchor's character pages (Unity CharacterLoadoutPanel + AnatomyLayout, anchor/APPS.md section 10):
//   Equipment - PRIMARY / SECONDARY (the weapon, DMG RPM RNG ACC WT, recoil and condition bars, its mod slots; carried
//               weapons and fitting mods) and ARMOUR & KIT (body map with measured leaders, slot inspector, carried pieces
//               that fit with their comparison, carry mounts);
//   Implants  - the same body map for the implant slots, eye included, with augmentation sockets;
//   Stats     - level, experience, unspent points, attributes, skills by category and derived values with the selected
//               row's breakdown; points are spent with + (Enter or the RAISE chip).
// Everything reads and writes the session core's character, crafting and pack models.
#pragma once

#include "CoreMinimal.h"
#include "UI/Anchor/AshfallAnchorApp.h"
#include "AshfallAnchorCharacterApps.generated.h"

class UAshfallAnchorCells;
class UTextBlock;
struct FAshfallCell;
struct FAshfallCellState;

/** A body map with a slot inspector and a candidate list (Equipment's ARMOUR & KIT page and Implants). */
UCLASS(Abstract)
class ASHFALL_API UAshfallAnchorBodyApp : public UAshfallAnchorApp
{
	GENERATED_BODY()

public:
	virtual void Refresh() override;
	virtual void FocusContent() override;
	virtual void AppendCellsQa(TArray<TSharedPtr<FJsonValue>>& Out) const override;
	virtual void AppendStateQa(const TSharedRef<FJsonObject>& Out) const override;
	virtual void AppendHints(TArray<FAshfallAnchorHint>& Out) const override;
	virtual bool HandleQa(const FString& Verb, const TSharedPtr<FJsonObject>& Args, FString& OutError) override;

protected:
	virtual void NativeOnInitialized() override;
	/** Implants: the IMPLANTS section; armour: ARMOUR and STORAGE. Weapons pages override everything below. */
	virtual bool IsImplants() const { return false; }
	virtual TArray<FString> MapSlots() const;
	/** Weapon sub-pages (Equipment only). */
	virtual bool IsWeaponPage() const { return false; }
	virtual FString WeaponSlotId() const { return FString(); }

	void BuildCells();
	void Paint(AshfallDraw::FCtx& C, FVector2f Size) const;
	void PaintWeapon(AshfallDraw::FCtx& C, FVector2f Size) const;
	void PaintPack(AshfallDraw::FCtx& C) const;
	void PaintCell(AshfallDraw::FCtx& C, const FAshfallCell& Cell, const FAshfallCellState& S, const FBox2f& R) const;
	void Select(const FString& CellId);
	void Activate(const FString& CellId);
	bool Drop(const FString& From, const FString& To);
	FString SelectedSlot() const;

	UPROPERTY(Transient) TObjectPtr<UAshfallAnchorCells> Cells;
	UPROPERTY(Transient) TObjectPtr<class UCanvasPanel> Canvas;
	UPROPERTY(Transient) TObjectPtr<class UAshfallButton> RemoveButton;
	UPROPERTY(Transient) TObjectPtr<class UAshfallButton> FitButton;
	FString SelectedCell;
	/** The slot the inspector shows (kept while a socket or candidate is selected). */
	FString LastSlot;
	/** The backpack item picked in the column (cand-<id>), equipped by EQUIP SELECTED, Enter, double-click or a drag. */
	FString PackSel;
	/** The selected socket on the selected piece (-1 = the piece itself). */
	int32 Socket = -1;
	TArray<FAshfallBodyBox> Boxes;
	TArray<FName> Candidates;
	FBox2f MapArea, FigureBox, InspectorArea;
	int32 Equips = 0;
};

UCLASS()
class ASHFALL_API UAshfallAnchorEquipmentApp : public UAshfallAnchorBodyApp
{
	GENERATED_BODY()

public:
	virtual void SetSubPage(int32 Page) override;
	virtual void AppendStateQa(const TSharedRef<FJsonObject>& Out) const override;
	virtual bool HandleQa(const FString& Verb, const TSharedPtr<FJsonObject>& Args, FString& OutError) override;
	/** 0 PRIMARY, 1 SECONDARY, 2 ARMOUR & KIT. */
	int32 Page = 2;

protected:
	virtual void NativeOnInitialized() override;
	virtual bool IsWeaponPage() const override { return Page < 2; }
	virtual FString WeaponSlotId() const override { return Page == 0 ? FString(TEXT("primary")) : FString(TEXT("secondary")); }
	UPROPERTY(Transient) TArray<TObjectPtr<class UAshfallButton>> PageButtons;
};

UCLASS()
class ASHFALL_API UAshfallAnchorImplantsApp : public UAshfallAnchorBodyApp
{
	GENERATED_BODY()

protected:
	virtual bool IsImplants() const override { return true; }
};

UCLASS()
class ASHFALL_API UAshfallAnchorStatsApp : public UAshfallAnchorApp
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
	bool Raise(const FString& CellId);

	UPROPERTY(Transient) TObjectPtr<UAshfallAnchorCells> Cells;
	UPROPERTY(Transient) TObjectPtr<class UAshfallButton> RaiseButton;
	FString SelectedCell;
	int32 Raised = 0;
};
