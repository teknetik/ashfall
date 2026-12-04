// The Lattice ocular HUD (Unity Scripts/Interface/Lattice/OcularHud + OcularMarks + OcularTextures + Ocular.uss, and
// the parts Combat/CombatHud draws in the same tree): edge-less corner/side/compass falloffs (no rectangular plates by
// day), the visor frame lines with edge ticks and amber nodes, the compass tape (headings, ticks, pointer, heading
// readout, the place under it, the tracked mission's diamond), the status block (sun/moon, Anchor link, time, weather,
// signal), the tracked mission block (title, instruction, steps or checklist, optional errands, progress), the vitals,
// needs, level with the LEVEL UP plate, the hotbar (pictures, counts, drawn weapon, unmounted cells), the drawn weapon
// block (picture, name, shots against charge, mode, condition), key hints (Tab Anchor, J Journal, Esc Pause), the Left
// Alt credits, the interaction prompt (key cap split as Unity), the notice plate, the communications feed, the radio
// caption, the salvage and experience toasts, the tracked mission's world mark with its distance (held at the lens edge
// when off screen) and the bark caption (falloff in play, amber plate at benches). Adaptive HUD quiet.
// Layouts: Play, Dialogue (everything gives way to the lower third), Station (lens frame only), Window (pause and
// settings over play: the edges rule), Hidden (start menu), Device (the Anchor workspace is up: the right-hand corner
// and side falloffs, the right column and the prompt go, as Unity's Device state).
#pragma once

#include "CoreMinimal.h"
#include "UI/AshfallWidgetBase.h"
#include "AshfallHudWidget.generated.h"

class UCanvasPanel;
class UTextBlock;
class UAshfallPaint;
class USizeBox;
class UOverlay;
class AAshfallDroid;

enum class EAshfallHudLayout : uint8 { Play, Dialogue, Station, Window, Hidden, Device };

/** One hotbar cell as the HUD draws it (Unity HotbarView). */
struct FAshfallHudSlot
{
	FString Icon;        // item picture class (empty = none)
	FString Kind;        // icons.json glyph when the item has no picture
	FString Name;
	int32 Count = -1;    // -1 = no count (weapons, programs, empty)
	bool bWeapon = false;
	bool bSelected = false;   // the drawn weapon
	bool bUnmounted = false;  // no carry mount holds it: amber key, faded picture
	bool bNamed = false;      // another cell shows the same picture: the name tells them apart
};

/** A mission block row. */
struct FAshfallMissionLineHud
{
	FString Text;
	bool bDone = false;
	bool bCurrent = false;
	bool bNote = false;
};

/**
 * What the HUD shows. Filled each frame from the session core, the combat component and the world; where a system is
 * not ported the defaults are drawn and the HUD says nothing it cannot back.
 */
struct FAshfallHudModel
{
	float Health = 1.f;        // 0..1
	float Nano = 1.f;
	float Water = 1.f;
	float Food = 1.f;
	bool bHasCarry = false;
	float CarryKg = 0.f;
	float CarryMaxKg = 30.f;
	bool bHasLevel = false;
	int32 Level = 1;
	int32 Xp = 0;
	int32 XpNext = 100;
	bool bPointsToSpend = false;
	FString MissionTitle;      // empty: no mission block
	FString MissionNow;
	TArray<FAshfallMissionLineHud> MissionLines;
	int32 MissionMore = 0;
	TArray<FString> Errands;
	FString MissionProgress;
	FString Weather = TEXT("CALM");
	FString Signal = TEXT("QUIET");
	bool bAnchorLinked = true;
	int32 SignalBars = 3;
	TArray<FString> HotbarLabels; // kept for the QA snapshot
	FAshfallHudSlot Slots[10];
	// The drawn weapon (CombatHud).
	bool bArmed = false;
	FString WeaponName;
	FString WeaponIcon;
	int32 Shots = 0;
	int32 ShotsPer = 0;
	float Charge = 1.f;
	bool bAuto = false;
	FString Condition;
	int32 ConditionLevel = 0;  // 0 fine, 1 warn, 2 danger
	// Compass and the tracked mission's mark.
	FString Place;
	bool bHasTarget = false;
	FString TargetLabel;
	FVector TargetUnreal = FVector::ZeroVector;
	float TargetDistance = -1.f;
	float TargetBearing = 0.f;
	// The Device state's numbers.
	float HealthNow = 100.f, HealthMax = 100.f, NanoNow = 100.f, NanoMax = 100.f;
	FString LatticeLine;
	// Radio.
	FString RadioSpeaker;
	FString RadioText;
};

UCLASS()
class ASHFALL_API UAshfallHudWidget : public UAshfallWidgetBase
{
	GENERATED_BODY()

public:
	void SetLayout(EAshfallHudLayout InLayout);
	EAshfallHudLayout GetLayout() const { return Layout; }
	/** A short notice in the right column (session notices outside a counter). */
	void ShowNotice(const FString& Text);
	/** UAshfallBarkDirector::OnCaption: empty Text hides; Side -1 / 0 / +1 = speaker off screen left / on screen / right. */
	void ShowCaption(const FString& Speaker, const FString& Text, int32 Side);
	/** A toast under the communications feed (heading, line, colour); the HUD raises its own for pickups and levels. */
	void ShowToast(const FString& Head, const FString& Line, const FLinearColor& Colour);

	FAshfallHudModel Model;

	/** QA: group opacities and what is shown. */
	void AppendQaState(const TSharedRef<class FJsonObject>& Out) const;
	/** Wakes every adaptive group (as a window, Left Alt or a change does). */
	void WakeAll();

protected:
	virtual void NativeOnInitialized() override;
	virtual void NativeTick(const FGeometry& MyGeometry, float InDeltaTime) override;
	virtual FReply NativeOnMouseButtonDown(const FGeometry& InGeometry, const FPointerEvent& InMouseEvent) override { return FReply::Unhandled(); }
	virtual FReply NativeOnMouseButtonUp(const FGeometry& InGeometry, const FPointerEvent& InMouseEvent) override { return FReply::Unhandled(); }

private:
	/** World map discovery every 0.5 s, the knock-down position and the "map" save section (Unity WorldMap.Update). */
	void TickWorldMap(class FAshfallSessionCore& Core, class AAshfallCharacter* Ch, float DeltaTime);
	float MapClock = 0.f;
	const void* MapCore = nullptr;
	TWeakObjectPtr<class UAshfallPlayerCombat> MapCombat;
	void PaintHud(AshfallDraw::FCtx& C, FVector2f Size) const;
	void PaintFrameLines(AshfallDraw::FCtx& C, FVector2f Size, bool bLens) const;
	void PaintFalloffs(AshfallDraw::FCtx& C, FVector2f Size) const;
	void PaintCompass(AshfallDraw::FCtx& C, FVector2f Size) const;
	void PaintStatus(AshfallDraw::FCtx& C, FVector2f Size) const;
	void PaintVitals(AshfallDraw::FCtx& C, FVector2f Size) const;
	void PaintNeeds(AshfallDraw::FCtx& C, FVector2f Size) const;
	void PaintHotbar(AshfallDraw::FCtx& C, FVector2f Size) const;
	void PaintKeyHints(AshfallDraw::FCtx& C, FVector2f Size) const;
	void PaintMission(AshfallDraw::FCtx& C, FVector2f Size) const;
	void PaintLevel(AshfallDraw::FCtx& C, FVector2f Size) const;
	void PaintWeapon(AshfallDraw::FCtx& C, FVector2f Size) const;
	void PaintComms(AshfallDraw::FCtx& C, FVector2f Size) const;
	void PaintRadio(AshfallDraw::FCtx& C, FVector2f Size) const;
	void PaintWorldMark(AshfallDraw::FCtx& C, FVector2f Size) const;
	void PaintCombatFeedback(AshfallDraw::FCtx& C, FVector2f Size) const;
	/** The Anchor's Device state: the wordmark with the Lattice line, the VITALS block and the needs block (Unity w4). */
	void PaintDevice(AshfallDraw::FCtx& C, FVector2f Size) const;
	void UpdateGroups(float DeltaTime);
	void ReadModel(float DeltaTime);
	bool ResolveTarget(const FString& Key, const FVector& UnityAt, FVector& OutUnreal) const;
	FString PlaceName(const FVector& FeetUnreal) const;

	enum EGroup { GFrame, GCompass, GCompassDetail, GStatus, GVitals, GNeeds, GHotbar, GHints, GActions, GMission, GMissionDetail, GLevel, GWeapon, GCount };
	float Alpha[GCount] = {};
	double WokeAt[GCount] = {};

	EAshfallHudLayout Layout = EAshfallHudLayout::Play;
	float Heading = 0.f;         // degrees clockwise from Unity +Z
	float SunVisibility = 1.f;
	float Hour = 13.f;
	int32 LastHourShown = -1;
	int32 Credits = 0;
	bool bAltHeld = false;
	float Width = 1920.f, Height = 1080.f;
	float GeoScale = 1.f;
	FVector2f TargetScreen = FVector2f::ZeroVector;   // local units
	bool bTargetOnScreen = false;
	int32 TargetSide = 0;

	// Combat HUD feedback (hit/crit/kill marker, targeted droid health bar, XP toast).
	float HitMarkerTimer = 0.f;
	float HitMarkerDuration = 0.22f;
	bool bHitMarkerCrit = false;
	bool bHitMarkerKill = false;
	float LastSeenShotTime = -99.f;
	FString XpToastText;
	float XpToastTimer = 0.f;
	int32 LastSeenCombatXp = 0;
	TWeakObjectPtr<AAshfallDroid> TrackedDroid;
	float TrackedDroidTimer = 0.f;

	UPROPERTY(Transient) TObjectPtr<UCanvasPanel> Root;
	UPROPERTY(Transient) TObjectPtr<UAshfallPaint> Canvas;
	UPROPERTY(Transient) TObjectPtr<UTextBlock> PromptText;
	UPROPERTY(Transient) TObjectPtr<UAshfallPaint> PromptBacking;
	UPROPERTY(Transient) TObjectPtr<UAshfallPaint> PromptCap;
	UPROPERTY(Transient) TObjectPtr<class UHorizontalBox> PromptRow;
	UPROPERTY(Transient) TObjectPtr<class UVerticalBox> NoticeBox;
	UPROPERTY(Transient) TObjectPtr<UTextBlock> NoticeText;
	UPROPERTY(Transient) TObjectPtr<class UVerticalBox> BarkBox;
	UPROPERTY(Transient) TObjectPtr<UTextBlock> BarkSpeaker;
	UPROPERTY(Transient) TObjectPtr<UTextBlock> BarkText;
	UPROPERTY(Transient) TObjectPtr<UAshfallPaint> BarkLeft;
	UPROPERTY(Transient) TObjectPtr<UAshfallPaint> BarkRight;
	UPROPERTY(Transient) TObjectPtr<UTextBlock> RadioText;

	FString Prompt;
	FString PromptKey;
	double NoticeUntil = 0.0;
	float NoticeAlpha = 0.f;
	float BarkAlpha = 0.f;
	bool bBarkShown = false;
	int32 BarkSide = 0;
	float BarkTextWidth = 0.f;
	float PromptAlpha = 0.f;
	float RadioAlpha = 0.f;
	FString NoticeShown;

	struct FComms { FString Text; double At = 0.0; int32 Count = 1; };
	TArray<FComms> Comms;
	int32 LastLogRevision = -1;
	struct FToast { FString Heading; FString Line; FLinearColor Colour = FLinearColor::White; double At = 0.0; };
	TArray<FToast> Toasts;
	TMap<FName, int32> LastCounts;
	bool bCountsPrimed = false;
	int32 LastLevel = -1, LastXp = -1;
	FString LastObjective, LastTracked;
	double NextTargetResolve = 0.0;
	FString TargetKeyCached;
	FVector TargetCached = FVector::ZeroVector;
	bool bTargetCached = false;
	double NextPlace = 0.0;
	int32 Pickups = 0, LevelUps = 0;
};
