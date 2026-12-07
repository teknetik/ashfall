#include "Effects/AshfallNiagaraTools.h"

#include "Core/AshfallUnitySpace.h"
#include "Curves/RichCurve.h"
#include "Engine/World.h"
#include "Materials/MaterialInterface.h"
#include "Materials/MaterialParameterCollection.h"
#include "Materials/MaterialParameterCollectionInstance.h"
#include "NiagaraCommon.h"
#include "NiagaraComponent.h"
#include "NiagaraEmitter.h"
#include "NiagaraEmitterBase.h"
#include "NiagaraEmitterHandle.h"
#include "NiagaraParameterStore.h"
#include "NiagaraRibbonRendererProperties.h"
#include "NiagaraSpriteRendererProperties.h"
#include "NiagaraSystem.h"
#include "NiagaraTypes.h"
#include "Stateless/NiagaraStatelessDistribution.h"
#include "UI/AshfallSettings.h"
#include "UObject/UnrealType.h"
#include "Weather/AshfallWeatherModel.h"

#include UE_INLINE_GENERATED_CPP_BY_NAME(AshfallNiagaraTools)

namespace AshfallNiagaraLocal
{
	const TCHAR* MpcWardPath = TEXT("/Game/Ashfall/Materials/MPC_Ward.MPC_Ward");

	bool ReadMpcWind(const UWorld* World, FVector& OutDir, float& OutStrength)
	{
		if (!World)
		{
			return false;
		}
		static TWeakObjectPtr<UMaterialParameterCollection> CachedMpc;
		if (!CachedMpc.IsValid())
		{
			CachedMpc = LoadObject<UMaterialParameterCollection>(nullptr, MpcWardPath, nullptr, LOAD_NoWarn | LOAD_Quiet);
		}
		if (!CachedMpc.IsValid())
		{
			return false;
		}
		if (UMaterialParameterCollectionInstance* Inst = World->GetParameterCollectionInstance(CachedMpc.Get()))
		{
			FLinearColor WindVal = FLinearColor::Black;
			if (Inst->GetVectorParameterValue(TEXT("Wind"), WindVal))
			{
				OutDir = FVector(WindVal.R, WindVal.G, WindVal.B).GetSafeNormal();
				OutStrength = WindVal.A;
				return true;
			}
		}
		return false;
	}

#if WITH_EDITOR
	struct FRichSystemConfig
	{
		UMaterialInterface* Material = nullptr;
		FBox FixedBounds = FBox(FVector(-200.0), FVector(200.0));
		float SpawnRateOrBurst = 10.f;
		float LifeMin = 0.5f;
		float LifeMax = 1.0f;
		float SizeMin = 10.f;
		float SizeMax = 20.f;
		float SpriteAspect = 1.f;
		FString ShapeKind = TEXT("Box");
		FVector ShapeBoxCm = FVector(40.0);
		float ShapeRadiusCm = 18.f;
		float ShapeHeightCm = 14.f;
		FLinearColor DefaultColor = FLinearColor::White;
		bool bBindUserColor = false;
		float GravityZMin = 0.f;
		float GravityZMax = 0.f;
		float DragAmount = 0.f;
		float CurlNoiseStrength = 0.f;
		float CurlNoiseFrequency = 25.f;
		float RotationRateDeg = 0.f;
		bool bLooping = true;
		FString VelocityMode = TEXT("Wind");
		FVector VelocityMinOrDir = FVector::ZeroVector;
		FVector VelocityMaxOrConeParams = FVector::ZeroVector;
		bool bVelocityAligned = false;
		bool bRibbonRenderer = false;
		int32 ParticleCap = 64;
		TArray<float> ColorTimes;
		TArray<FLinearColor> ColorKeys;
		TArray<float> SizeTimes;
		TArray<float> SizeKeys;
	};

	void EnsureExposedParam(FNiagaraUserRedirectionParameterStore& Store, const FNiagaraVariable& Var)
	{
		if (Store.IndexOf(Var) == INDEX_NONE)
		{
			Store.AddParameter(Var, true, true, nullptr);
		}
	}

	template <typename TVal>
	void EnsureExposedValue(FNiagaraUserRedirectionParameterStore& Store, const FName Name, const FNiagaraTypeDefinition& TypeDef, const TVal& DefaultVal)
	{
		FNiagaraVariable Var(TypeDef, Name);
		EnsureExposedParam(Store, Var);
		Store.SetParameterValue(DefaultVal, Var, false);
	}

	void BindDistribution(void* StructPtr, const FNiagaraTypeDefinition& TypeDef, const FName ParamName)
	{
		if (!StructPtr)
		{
			return;
		}
		FNiagaraDistributionBase* Dist = static_cast<FNiagaraDistributionBase*>(StructPtr);
		Dist->Mode = ENiagaraDistributionMode::Binding;
		Dist->ParameterBinding = FNiagaraVariableBase(TypeDef, ParamName);
	}

	template <typename TStruct>
	TStruct* FindStructProp(UObject* Obj, const TCHAR* PropName)
	{
		if (!Obj)
		{
			return nullptr;
		}
		if (FStructProperty* Prop = FindFProperty<FStructProperty>(Obj->GetClass(), PropName))
		{
			return Prop->ContainerPtrToValuePtr<TStruct>(Obj);
		}
		return nullptr;
	}

	void SetModuleEnabled(UObject* Mod, bool bEnabled)
	{
		if (!Mod)
		{
			return;
		}
		if (FBoolProperty* EnabledProp = FindFProperty<FBoolProperty>(Mod->GetClass(), TEXT("bModuleEnabled")))
		{
			EnabledProp->SetPropertyValue_InContainer(Mod, bEnabled);
		}
	}

	void SetEnumProp(UObject* Obj, const TCHAR* PropName, int64 Value)
	{
		if (!Obj)
		{
			return;
		}
		if (FEnumProperty* EnumProp = FindFProperty<FEnumProperty>(Obj->GetClass(), PropName))
		{
			EnumProp->GetUnderlyingProperty()->SetIntPropertyValue(EnumProp->ContainerPtrToValuePtr<void>(Obj), Value);
		}
		else if (FByteProperty* ByteProp = FindFProperty<FByteProperty>(Obj->GetClass(), PropName))
		{
			ByteProp->SetPropertyValue_InContainer(Obj, static_cast<uint8>(Value));
		}
	}

	void SetFloatDistRange(FNiagaraDistributionRangeFloat* Dist, float Mn, float Mx)
	{
		if (!Dist)
		{
			return;
		}
		if (FMath::IsNearlyEqual(Mn, Mx))
		{
			Dist->InitConstant(Mn);
		}
		else
		{
			Dist->InitRange(Mn, Mx);
		}
	}

	void SetVec2DistRange(FNiagaraDistributionRangeVector2* Dist, const FVector2f& Mn, const FVector2f& Mx)
	{
		if (!Dist)
		{
			return;
		}
		Dist->Mode = ENiagaraDistributionMode::NonUniformRange;
		Dist->Min = Mn;
		Dist->Max = Mx;
		Dist->ChannelConstantsAndRanges = { Mn.X, Mn.Y, Mx.X, Mx.Y };
	}

	void SetColorGradient(FNiagaraDistributionColor* Dist, const TArray<float>& Times, const TArray<FLinearColor>& Keys)
	{
		if (!Dist || Times.Num() == 0 || Times.Num() != Keys.Num())
		{
			return;
		}
		Dist->Mode = ENiagaraDistributionMode::ColorGradient;
		Dist->ChannelCurves.Reset(4);
		Dist->ChannelCurves.AddDefaulted(4);
		for (int32 i = 0; i < Times.Num(); ++i)
		{
			const float T = FMath::Clamp(Times[i], 0.f, 1.f);
			const FLinearColor& C = Keys[i];
			Dist->ChannelCurves[0].AddKey(T, C.R);
			Dist->ChannelCurves[1].AddKey(T, C.G);
			Dist->ChannelCurves[2].AddKey(T, C.B);
			Dist->ChannelCurves[3].AddKey(T, C.A);
		}
		Dist->UpdateValuesFromDistribution();
	}

	void SetVec2UniformCurve(FNiagaraDistributionVector2* Dist, const TArray<float>& Times, const TArray<float>& Values)
	{
		if (!Dist || Times.Num() == 0 || Times.Num() != Values.Num())
		{
			return;
		}
		Dist->Mode = ENiagaraDistributionMode::UniformCurve;
		Dist->ChannelCurves.Reset(1);
		Dist->ChannelCurves.AddDefaulted(1);
		for (int32 i = 0; i < Times.Num(); ++i)
		{
			Dist->ChannelCurves[0].AddKey(FMath::Clamp(Times[i], 0.f, 1.f), Values[i]);
		}
		Dist->UpdateValuesFromDistribution();
	}

	void ConfigureStatelessModule(UObject* Mod, const FRichSystemConfig& Cfg, TArray<FString>& OutConfiguredMods)
	{
		if (!Mod)
		{
			return;
		}
		const FString ClassName = Mod->GetClass()->GetName();

		if (ClassName.Contains(TEXT("InitializeParticle")))
		{
			if (FNiagaraDistributionRangeFloat* Life = FindStructProp<FNiagaraDistributionRangeFloat>(Mod, TEXT("LifetimeDistribution")))
			{
				SetFloatDistRange(Life, Cfg.LifeMin, Cfg.LifeMax);
			}
			if (FNiagaraDistributionColor* Col = FindStructProp<FNiagaraDistributionColor>(Mod, TEXT("ColorDistribution")))
			{
				if (Cfg.bBindUserColor)
				{
					BindDistribution(Col, FNiagaraTypeDefinition::GetColorDef(), AshfallNiagara::ParamColor);
				}
				else
				{
					Col->InitConstant(Cfg.DefaultColor);
				}
			}
			if (FNiagaraDistributionRangeVector2* Spr = FindStructProp<FNiagaraDistributionRangeVector2>(Mod, TEXT("SpriteSizeDistribution")))
			{
				const float Aspect = FMath::Max(0.25f, Cfg.SpriteAspect);
				SetVec2DistRange(Spr, FVector2f(Cfg.SizeMin, Cfg.SizeMin * Aspect), FVector2f(Cfg.SizeMax, Cfg.SizeMax * Aspect));
			}
			if (FNiagaraDistributionRangeFloat* SprRot = FindStructProp<FNiagaraDistributionRangeFloat>(Mod, TEXT("SpriteRotationDistribution")))
			{
				if (Cfg.bVelocityAligned || Cfg.bRibbonRenderer)
				{
					SprRot->InitConstant(0.f);
				}
				else
				{
					SprRot->InitRange(0.f, 360.f);
				}
			}
			if (Cfg.bRibbonRenderer)
			{
				if (FBoolProperty* WriteRibbonProp = FindFProperty<FBoolProperty>(Mod->GetClass(), TEXT("bWriteRibbonWidth")))
				{
					WriteRibbonProp->SetPropertyValue_InContainer(Mod, true);
				}
				if (FNiagaraDistributionRangeFloat* RibW = FindStructProp<FNiagaraDistributionRangeFloat>(Mod, TEXT("RibbonWidthDistribution")))
				{
					SetFloatDistRange(RibW, FMath::Max(0.5f, Cfg.SizeMin), FMath::Max(1.0f, Cfg.SizeMax));
				}
			}
			OutConfiguredMods.Add(TEXT("Init"));
		}
		else if (ClassName.Contains(TEXT("ShapeLocation")))
		{
			SetModuleEnabled(Mod, true);
			if (Cfg.ShapeKind.Equals(TEXT("Cylinder"), ESearchCase::IgnoreCase))
			{
				// ENSM_ShapePrimitive::Cylinder == 1
				SetEnumProp(Mod, TEXT("ShapePrimitive"), 1);
				if (FNiagaraDistributionRangeFloat* CylR = FindStructProp<FNiagaraDistributionRangeFloat>(Mod, TEXT("CylinderRadius")))
				{
					CylR->InitConstant(FMath::Max(1.f, Cfg.ShapeRadiusCm));
				}
				if (FNiagaraDistributionRangeFloat* CylH = FindStructProp<FNiagaraDistributionRangeFloat>(Mod, TEXT("CylinderHeight")))
				{
					CylH->InitConstant(FMath::Max(1.f, Cfg.ShapeHeightCm));
				}
				if (FBoolProperty* SurfProp = FindFProperty<FBoolProperty>(Mod->GetClass(), TEXT("bCylinderSurfaceOnly")))
				{
					SurfProp->SetPropertyValue_InContainer(Mod, false);
				}
			}
			else if (Cfg.ShapeKind.Equals(TEXT("Sphere"), ESearchCase::IgnoreCase))
			{
				// ENSM_ShapePrimitive::Sphere == 4
				SetEnumProp(Mod, TEXT("ShapePrimitive"), 4);
				if (FNiagaraDistributionRangeFloat* SphR = FindStructProp<FNiagaraDistributionRangeFloat>(Mod, TEXT("SphereRadius")))
				{
					SphR->InitConstant(FMath::Max(1.f, Cfg.ShapeRadiusCm));
				}
			}
			else
			{
				// ENSM_ShapePrimitive::Box == 0
				SetEnumProp(Mod, TEXT("ShapePrimitive"), 0);
				if (FNiagaraDistributionRangeVector3* BoxProp = FindStructProp<FNiagaraDistributionRangeVector3>(Mod, TEXT("BoxSize")))
				{
					BoxProp->InitConstant(FVector3f(float(Cfg.ShapeBoxCm.X), float(Cfg.ShapeBoxCm.Y), float(Cfg.ShapeBoxCm.Z)));
				}
			}
			OutConfiguredMods.Add(Cfg.ShapeKind);
		}
		else if (ClassName.Contains(TEXT("AddVelocity")))
		{
			if (Cfg.VelocityMode.Equals(TEXT("None"), ESearchCase::IgnoreCase))
			{
				SetModuleEnabled(Mod, false);
				return;
			}
			SetModuleEnabled(Mod, true);

			if (Cfg.VelocityMode.Equals(TEXT("Wind"), ESearchCase::IgnoreCase))
			{
				// ENSM_VelocityType::Linear == 0, World coordinate space == 1
				SetEnumProp(Mod, TEXT("VelocityType"), 0);
				SetEnumProp(Mod, TEXT("CoordinateSpace"), int64(ENiagaraCoordinateSpace::World));
				if (FNiagaraDistributionRangeVector3* LinVel = FindStructProp<FNiagaraDistributionRangeVector3>(Mod, TEXT("LinearVelocityDistribution")))
				{
					BindDistribution(LinVel, FNiagaraTypeDefinition::GetVec3Def(), AshfallNiagara::ParamWindVector);
				}
				OutConfiguredMods.Add(TEXT("Vel:Wind"));
			}
			else if (Cfg.VelocityMode.Equals(TEXT("Cone"), ESearchCase::IgnoreCase))
			{
				// ENSM_VelocityType::InCone == 2, ENSM_ConeRotationType::Direction == 1, Local == 2
				SetEnumProp(Mod, TEXT("VelocityType"), 2);
				SetEnumProp(Mod, TEXT("ConeRotationType"), 1);
				SetEnumProp(Mod, TEXT("CoordinateSpace"), int64(ENiagaraCoordinateSpace::Local));
				if (FNiagaraDistributionRangeVector3* ConeDir = FindStructProp<FNiagaraDistributionRangeVector3>(Mod, TEXT("ConeDirection")))
				{
					const FVector Dir = Cfg.VelocityMinOrDir.GetSafeNormal();
					ConeDir->InitConstant(Dir.IsNearlyZero() ? FVector3f::ZAxisVector : FVector3f(float(Dir.X), float(Dir.Y), float(Dir.Z)));
				}
				if (FNiagaraDistributionRangeFloat* ConeVel = FindStructProp<FNiagaraDistributionRangeFloat>(Mod, TEXT("ConeVelocityDistribution")))
				{
					SetFloatDistRange(ConeVel, float(Cfg.VelocityMaxOrConeParams.X), float(Cfg.VelocityMaxOrConeParams.Y));
				}
				if (FFloatProperty* AngleProp = FindFProperty<FFloatProperty>(Mod->GetClass(), TEXT("ConeAngle")))
				{
					AngleProp->SetPropertyValue_InContainer(Mod, FMath::Clamp(float(Cfg.VelocityMaxOrConeParams.Z), 1.f, 360.f));
				}
				OutConfiguredMods.Add(TEXT("Vel:Cone"));
			}
			else if (Cfg.VelocityMode.Equals(TEXT("Point"), ESearchCase::IgnoreCase))
			{
				// ENSM_VelocityType::FromPoint == 1, Local == 2
				SetEnumProp(Mod, TEXT("VelocityType"), 1);
				SetEnumProp(Mod, TEXT("CoordinateSpace"), int64(ENiagaraCoordinateSpace::Local));
				if (FNiagaraDistributionRangeFloat* PtVel = FindStructProp<FNiagaraDistributionRangeFloat>(Mod, TEXT("PointVelocityDistribution")))
				{
					SetFloatDistRange(PtVel, float(Cfg.VelocityMaxOrConeParams.X), float(Cfg.VelocityMaxOrConeParams.Y));
				}
				if (FStructProperty* OriginProp = FindFProperty<FStructProperty>(Mod->GetClass(), TEXT("PointOrigin")))
				{
					*OriginProp->ContainerPtrToValuePtr<FVector3f>(Mod) = FVector3f::ZeroVector;
				}
				OutConfiguredMods.Add(TEXT("Vel:Point"));
			}
			else if (Cfg.VelocityMode.Equals(TEXT("Ribbon"), ESearchCase::IgnoreCase))
			{
				SetEnumProp(Mod, TEXT("VelocityType"), 0);
				SetEnumProp(Mod, TEXT("CoordinateSpace"), int64(ENiagaraCoordinateSpace::Local));
				if (FNiagaraDistributionRangeVector3* LinVel = FindStructProp<FNiagaraDistributionRangeVector3>(Mod, TEXT("LinearVelocityDistribution")))
				{
					const FVector3f Mn(float(Cfg.VelocityMinOrDir.X), float(Cfg.VelocityMinOrDir.Y), float(Cfg.VelocityMinOrDir.Z));
					const FVector3f Mx(float(Cfg.VelocityMaxOrConeParams.X), float(Cfg.VelocityMaxOrConeParams.Y), float(Cfg.VelocityMaxOrConeParams.Z));
					LinVel->InitRange(Mn, Mx);
				}
				OutConfiguredMods.Add(TEXT("Vel:Ribbon"));
			}
		}
		else if (ClassName.Contains(TEXT("GravityForce")))
		{
			const bool bUseGrav = !FMath::IsNearlyZero(Cfg.GravityZMin) || !FMath::IsNearlyZero(Cfg.GravityZMax);
			SetModuleEnabled(Mod, bUseGrav);
			if (bUseGrav)
			{
				if (FNiagaraDistributionRangeVector3* Grav = FindStructProp<FNiagaraDistributionRangeVector3>(Mod, TEXT("GravityDistribution")))
				{
					if (FMath::IsNearlyEqual(Cfg.GravityZMin, Cfg.GravityZMax))
					{
						Grav->InitConstant(FVector3f(0.f, 0.f, Cfg.GravityZMin));
					}
					else
					{
						Grav->InitRange(FVector3f(0.f, 0.f, Cfg.GravityZMin), FVector3f(0.f, 0.f, Cfg.GravityZMax));
					}
				}
				OutConfiguredMods.Add(TEXT("Grav"));
			}
		}
		else if (ClassName.Contains(TEXT("Drag")))
		{
			const bool bUseDrag = Cfg.DragAmount > KINDA_SMALL_NUMBER;
			SetModuleEnabled(Mod, bUseDrag);
			if (bUseDrag)
			{
				if (FNiagaraDistributionRangeFloat* DragDist = FindStructProp<FNiagaraDistributionRangeFloat>(Mod, TEXT("DragDistribution")))
				{
					DragDist->InitConstant(Cfg.DragAmount);
				}
				OutConfiguredMods.Add(TEXT("Drag"));
			}
		}
		else if (ClassName.Contains(TEXT("CurlNoiseForce")))
		{
			const bool bUseCurl = Cfg.CurlNoiseStrength > KINDA_SMALL_NUMBER;
			SetModuleEnabled(Mod, bUseCurl);
			if (bUseCurl)
			{
				if (FFloatProperty* StrProp = FindFProperty<FFloatProperty>(Mod->GetClass(), TEXT("NoiseStrength")))
				{
					StrProp->SetPropertyValue_InContainer(Mod, Cfg.CurlNoiseStrength);
				}
				if (FFloatProperty* FreqProp = FindFProperty<FFloatProperty>(Mod->GetClass(), TEXT("NoiseFrequency")))
				{
					FreqProp->SetPropertyValue_InContainer(Mod, FMath::Max(1.f, Cfg.CurlNoiseFrequency));
				}
				OutConfiguredMods.Add(TEXT("Curl"));
			}
		}
		else if (ClassName.Contains(TEXT("ScaleColor")))
		{
			if (Cfg.ColorTimes.Num() >= 2 && Cfg.ColorTimes.Num() == Cfg.ColorKeys.Num())
			{
				SetModuleEnabled(Mod, true);
				if (FNiagaraDistributionColor* ScaleCol = FindStructProp<FNiagaraDistributionColor>(Mod, TEXT("ScaleDistribution")))
				{
					SetColorGradient(ScaleCol, Cfg.ColorTimes, Cfg.ColorKeys);
				}
				OutConfiguredMods.Add(TEXT("ScaleColor"));
			}
			else
			{
				SetModuleEnabled(Mod, false);
			}
		}
		else if (ClassName.Contains(TEXT("ScaleSpriteSize")) && !ClassName.Contains(TEXT("BySpeed")))
		{
			if (Cfg.SizeTimes.Num() >= 2 && Cfg.SizeTimes.Num() == Cfg.SizeKeys.Num())
			{
				SetModuleEnabled(Mod, true);
				if (FNiagaraDistributionVector2* ScaleSz = FindStructProp<FNiagaraDistributionVector2>(Mod, TEXT("ScaleDistribution")))
				{
					SetVec2UniformCurve(ScaleSz, Cfg.SizeTimes, Cfg.SizeKeys);
				}
				OutConfiguredMods.Add(TEXT("ScaleSize"));
			}
			else
			{
				SetModuleEnabled(Mod, false);
			}
		}
		else if (ClassName.Contains(TEXT("SpriteRotationRate")))
		{
			const bool bUseRot = Cfg.RotationRateDeg > KINDA_SMALL_NUMBER && !Cfg.bVelocityAligned && !Cfg.bRibbonRenderer;
			SetModuleEnabled(Mod, bUseRot);
			if (bUseRot)
			{
				if (FNiagaraDistributionRangeFloat* RateDist = FindStructProp<FNiagaraDistributionRangeFloat>(Mod, TEXT("RotationRateDistribution")))
				{
					RateDist->InitRange(-Cfg.RotationRateDeg, Cfg.RotationRateDeg);
				}
				OutConfiguredMods.Add(TEXT("RotRate"));
			}
		}
		else if (ClassName.Contains(TEXT("DynamicMaterialParameters")))
		{
			SetModuleEnabled(Mod, true);
			if (FBoolProperty* P0 = FindFProperty<FBoolProperty>(Mod->GetClass(), TEXT("bParameter0Enabled")))
			{
				P0->SetPropertyValue_InContainer(Mod, true);
			}
			if (FStructProperty* Set0Prop = FindFProperty<FStructProperty>(Mod->GetClass(), TEXT("Parameter0")))
			{
				void* Set0 = Set0Prop->ContainerPtrToValuePtr<void>(Mod);
				if (FBoolProperty* BX = FindFProperty<FBoolProperty>(Set0Prop->Struct, TEXT("bXChannelEnabled")))
				{
					BX->SetPropertyValue_InContainer(Set0, true);
				}
				if (FBoolProperty* BY = FindFProperty<FBoolProperty>(Set0Prop->Struct, TEXT("bYChannelEnabled")))
				{
					BY->SetPropertyValue_InContainer(Set0, true);
				}
				if (FBoolProperty* BZ = FindFProperty<FBoolProperty>(Set0Prop->Struct, TEXT("bZChannelEnabled")))
				{
					BZ->SetPropertyValue_InContainer(Set0, false);
				}
				if (FBoolProperty* BW = FindFProperty<FBoolProperty>(Set0Prop->Struct, TEXT("bWChannelEnabled")))
				{
					BW->SetPropertyValue_InContainer(Set0, false);
				}
				if (FStructProperty* XProp = FindFProperty<FStructProperty>(Set0Prop->Struct, TEXT("XChannelDistribution")))
				{
					// Keep X=1.0 so low storm visibility never dims fires or dust sheets.
					FNiagaraDistributionFloat* XDist = XProp->ContainerPtrToValuePtr<FNiagaraDistributionFloat>(Set0);
					XDist->InitConstant(1.0f);
				}
				if (FStructProperty* YProp = FindFProperty<FStructProperty>(Set0Prop->Struct, TEXT("YChannelDistribution")))
				{
					BindDistribution(YProp->ContainerPtrToValuePtr<void>(Set0), FNiagaraTypeDefinition::GetFloatDef(), AshfallNiagara::ParamIntensity);
				}
			}
			OutConfiguredMods.Add(TEXT("DynParam"));
		}
	}

	void ConfigureStatelessEmitter(
		UNiagaraEmitterBase* EmitterBase,
		const FRichSystemConfig& Cfg,
		FString& OutSummary)
	{
		if (!EmitterBase)
		{
			return;
		}
		UClass* EClass = EmitterBase->GetClass();

		if (FStructProperty* BoundsProp = FindFProperty<FStructProperty>(EClass, TEXT("FixedBounds")))
		{
			*BoundsProp->ContainerPtrToValuePtr<FBox>(EmitterBase) = Cfg.FixedBounds;
		}

		// Loop mode & duration on EmitterState (FNiagaraEmitterStateData via reflection to avoid Internal/ header)
		if (FStructProperty* StateProp = FindFProperty<FStructProperty>(EClass, TEXT("EmitterState")))
		{
			void* State = StateProp->ContainerPtrToValuePtr<void>(EmitterBase);
			if (State && StateProp->Struct)
			{
				if (FEnumProperty* LoopProp = FindFProperty<FEnumProperty>(StateProp->Struct, TEXT("LoopBehavior")))
				{
					// ENiagaraLoopBehavior: 0 = Infinite, 1 = Multiple, 2 = Once
					LoopProp->GetUnderlyingProperty()->SetIntPropertyValue(LoopProp->ContainerPtrToValuePtr<void>(State), int64(Cfg.bLooping ? 0 : 2));
				}
				if (FStructProperty* DurProp = FindFProperty<FStructProperty>(StateProp->Struct, TEXT("LoopDuration")))
				{
					if (FNiagaraDistributionRangeFloat* DurDist = DurProp->ContainerPtrToValuePtr<FNiagaraDistributionRangeFloat>(State))
					{
						DurDist->InitConstant(Cfg.bLooping ? FMath::Max(4.f, Cfg.LifeMax) : FMath::Max(0.2f, Cfg.LifeMax));
					}
				}
			}
		}

		// Cap spawn rate / burst in SpawnInfos for strict RTX 3060 VRAM/compute discipline
		if (FArrayProperty* SpawnArrProp = FindFProperty<FArrayProperty>(EClass, TEXT("SpawnInfos")))
		{
			FScriptArrayHelper Helper(SpawnArrProp, SpawnArrProp->ContainerPtrToValuePtr<void>(EmitterBase));
			FStructProperty* ElemStruct = CastField<FStructProperty>(SpawnArrProp->Inner);
			if (Helper.Num() > 0 && ElemStruct)
			{
				void* Elem = Helper.GetRawPtr(0);
				if (FEnumProperty* TypeProp = FindFProperty<FEnumProperty>(ElemStruct->Struct, TEXT("Type")))
				{
					// ENiagaraStatelessSpawnInfoType: 0 = Burst, 1 = Rate
					const int64 ModeVal = Cfg.bLooping ? 1 : 0;
					TypeProp->GetUnderlyingProperty()->SetIntPropertyValue(TypeProp->ContainerPtrToValuePtr<void>(Elem), ModeVal);
				}
				if (Cfg.bLooping)
				{
					if (FStructProperty* RateProp = FindFProperty<FStructProperty>(ElemStruct->Struct, TEXT("Rate")))
					{
						FNiagaraDistributionRangeFloat* RateDist = RateProp->ContainerPtrToValuePtr<FNiagaraDistributionRangeFloat>(Elem);
						const float SafeRate = FMath::Clamp(Cfg.SpawnRateOrBurst, 1.f, float(FMath::Max(4, Cfg.ParticleCap)) / FMath::Max(0.25f, Cfg.LifeMax));
						RateDist->InitConstant(SafeRate);
					}
				}
				else
				{
					if (FStructProperty* AmtProp = FindFProperty<FStructProperty>(ElemStruct->Struct, TEXT("Amount")))
					{
						FNiagaraDistributionRangeInt* AmtDist = AmtProp->ContainerPtrToValuePtr<FNiagaraDistributionRangeInt>(Elem);
						AmtDist->InitConstant(FMath::Clamp(FMath::RoundToInt(Cfg.SpawnRateOrBurst), 1, FMath::Max(4, Cfg.ParticleCap)));
					}
				}
			}
		}

		// Configure Modules
		TArray<FString> ConfiguredMods;
		if (FArrayProperty* ModArrProp = FindFProperty<FArrayProperty>(EClass, TEXT("Modules")))
		{
			FScriptArrayHelper Helper(ModArrProp, ModArrProp->ContainerPtrToValuePtr<void>(EmitterBase));
			for (int32 i = 0; i < Helper.Num(); ++i)
			{
				UObject** ModPtr = reinterpret_cast<UObject**>(Helper.GetRawPtr(i));
				if (ModPtr && *ModPtr)
				{
					ConfigureStatelessModule(*ModPtr, Cfg, ConfiguredMods);
				}
			}
		}

		// Configure RendererProperties (Sprite or Ribbon)
		if (FArrayProperty* RendArrProp = FindFProperty<FArrayProperty>(EClass, TEXT("RendererProperties")))
		{
			FScriptArrayHelper Helper(RendArrProp, RendArrProp->ContainerPtrToValuePtr<void>(EmitterBase));
			bool bHaveRibbon = false;
			for (int32 i = 0; i < Helper.Num(); ++i)
			{
				UObject** RendPtr = reinterpret_cast<UObject**>(Helper.GetRawPtr(i));
				if (!RendPtr || !*RendPtr)
				{
					continue;
				}
				if (UNiagaraSpriteRendererProperties* Sprite = Cast<UNiagaraSpriteRendererProperties>(*RendPtr))
				{
					if (Cfg.bRibbonRenderer)
					{
						Sprite->SetIsEnabled(false);
					}
					else
					{
						Sprite->SetIsEnabled(true);
						if (Cfg.Material)
						{
							Sprite->Material = Cfg.Material;
						}
						Sprite->Alignment = Cfg.bVelocityAligned ? ENiagaraSpriteAlignment::VelocityAligned : ENiagaraSpriteAlignment::Unaligned;
						Sprite->FacingMode = ENiagaraSpriteFacingMode::FaceCamera;
						Sprite->bCastShadows = false;
					}
				}
				else if (UNiagaraRibbonRendererProperties* Ribbon = Cast<UNiagaraRibbonRendererProperties>(*RendPtr))
				{
					bHaveRibbon = true;
					if (Cfg.Material)
					{
						Ribbon->Material = Cfg.Material;
					}
					Ribbon->FacingMode = ENiagaraRibbonFacingMode::Screen;
					Ribbon->bCastShadows = false;
				}
			}
			if (Cfg.bRibbonRenderer && !bHaveRibbon)
			{
				UNiagaraRibbonRendererProperties* Ribbon = NewObject<UNiagaraRibbonRendererProperties>(EmitterBase, TEXT("BoltRibbonRenderer"), RF_Transactional | RF_Public);
				if (Ribbon)
				{
					Ribbon->Material = Cfg.Material;
					Ribbon->FacingMode = ENiagaraRibbonFacingMode::Screen;
					Ribbon->bCastShadows = false;
					const int32 Idx = Helper.AddValue();
					UObject** Slot = reinterpret_cast<UObject**>(Helper.GetRawPtr(Idx));
					*Slot = Ribbon;
				}
			}
		}

		EmitterBase->PostEditChange();
		OutSummary += FString::Printf(TEXT("Stateless(%s, cap=%d, mods=[%s])"), *EClass->GetName(), Cfg.ParticleCap, *FString::Join(ConfiguredMods, TEXT(",")));
	}
#endif
}

AshfallNiagara::EEmitterRole AshfallNiagara::ClassifyAmbientEmitter(const FString& EmitterName, bool bIsSand)
{
	if (bIsSand)
	{
		return EEmitterRole::BlowingSand;
	}
	if (EmitterName.Contains(TEXT("flame"), ESearchCase::IgnoreCase))
	{
		return EEmitterRole::Flames;
	}
	if (EmitterName.Contains(TEXT("ember"), ESearchCase::IgnoreCase))
	{
		return EEmitterRole::Embers;
	}
	if (EmitterName.Contains(TEXT("smoke"), ESearchCase::IgnoreCase)
		|| EmitterName.Contains(TEXT("steam"), ESearchCase::IgnoreCase)
		|| EmitterName.Contains(TEXT("haze"), ESearchCase::IgnoreCase))
	{
		return EEmitterRole::Smoke;
	}
	return EEmitterRole::AmbientDust;
}

FVector AshfallNiagara::ComputeEmitterVelocity(EEmitterRole Role, const FVector& LiveWindCmPerSec)
{
	const FVector HorizWind(LiveWindCmPerSec.X, LiveWindCmPerSec.Y, 0.0);
	switch (Role)
	{
	case EEmitterRole::Flames:
	{
		// Tight barrel-mouth buoyancy (+45..70 cm/s) with tiny capped wind lean (<= 15 cm/s).
		const FVector Lean = (HorizWind * 0.03).GetClampedToMaxSize(15.0);
		return FVector(Lean.X, Lean.Y, 58.0);
	}
	case EEmitterRole::Embers:
	{
		// Crisp rising sparks (+70..115 cm/s) with modest capped wind drift (<= 65 cm/s).
		const FVector Drift = (HorizWind * 0.10).GetClampedToMaxSize(65.0);
		return FVector(Drift.X, Drift.Y, 92.5);
	}
	case EEmitterRole::Smoke:
	{
		// Soft rising smoke/steam/exhaust plume (+45..85 cm/s) with mild capped wind drift (<= 110 cm/s).
		const FVector Drift = (HorizWind * 0.14).GetClampedToMaxSize(110.0);
		return FVector(Drift.X, Drift.Y, 65.0);
	}
	case EEmitterRole::CombatImpact:
	{
		const FVector Drift = (HorizWind * 0.12).GetClampedToMaxSize(80.0);
		return FVector(Drift.X, Drift.Y, 0.0);
	}
	case EEmitterRole::AmbientDust:
	case EEmitterRole::BlowingSand:
	default:
		return LiveWindCmPerSec;
	}
}

UNiagaraSystem* AshfallNiagara::LoadSystem(const TCHAR* AssetPath)
{
	if (!AssetPath || !*AssetPath)
	{
		return nullptr;
	}
	return LoadObject<UNiagaraSystem>(nullptr, AssetPath, nullptr, LOAD_NoWarn | LOAD_Quiet);
}

void AshfallNiagara::SampleWeatherAndMpc(
	const UWorld* World,
	FVector& OutWindCmPerSec,
	float& OutVisibility,
	float& OutWindStrength,
	float& OutDustEmission)
{
	const bool bReduced = FAshfallSettings::Get().bReducedMotion;
	if (FAshfallWeatherConditions::IsActive())
	{
		OutVisibility = FAshfallWeatherConditions::Visibility();
		OutWindStrength = bReduced ? 0.f : FAshfallWeatherConditions::WindStrength();
		OutDustEmission = FAshfallWeatherConditions::DustEmission();
		OutWindCmPerSec = bReduced ? FVector::ZeroVector : FAshfallUnitySpace::DirectionToUnreal(FAshfallWeatherConditions::Wind()) * 100.0;
		return;
	}

	OutVisibility = 1.f;
	OutDustEmission = 1.f;
	FVector MpcDir = FVector::ForwardVector;
	float MpcStrength = 0.f;
	if (AshfallNiagaraLocal::ReadMpcWind(World, MpcDir, MpcStrength))
	{
		OutWindStrength = bReduced ? 0.f : MpcStrength;
		OutWindCmPerSec = bReduced ? FVector::ZeroVector : MpcDir * (MpcStrength * 500.0);
	}
	else
	{
		OutWindStrength = 0.f;
		OutWindCmPerSec = FVector::ZeroVector;
	}
}

void AshfallNiagara::ApplyWeatherParams(
	UNiagaraComponent* Component,
	const FVector& WindCmPerSec,
	float Visibility,
	float Intensity)
{
	if (!Component)
	{
		return;
	}
	Component->SetVariableVec3(ParamWindVector, WindCmPerSec);
	Component->SetVariableFloat(ParamVisibility, FMath::Clamp(Visibility, 0.f, 1.f));
	Component->SetVariableFloat(ParamIntensity, FMath::Max(0.f, Intensity));
}

void AshfallNiagara::ApplyLiveWeather(UNiagaraComponent* Component, const UWorld* World, float Intensity, EEmitterRole Role)
{
	FVector WindCm = FVector::ZeroVector;
	float Visibility = 1.f;
	float WindStrength = 0.f;
	float DustEmission = 1.f;
	SampleWeatherAndMpc(World, WindCm, Visibility, WindStrength, DustEmission);
	const FVector RoleVelocity = ComputeEmitterVelocity(Role, WindCm);
	ApplyWeatherParams(Component, RoleVelocity, Visibility, Intensity);
}

#if WITH_EDITOR
bool UAshfallNiagaraSetupLibrary::ConfigureSystemAssets(
	UNiagaraSystem* System,
	UMaterialInterface* Material,
	FVector BoundsMinCm,
	FVector BoundsMaxCm,
	float WarmupSeconds,
	float SpawnRateOrBurst,
	float LifeMin,
	float LifeMax,
	float SizeMin,
	float SizeMax,
	FVector ShapeBoxCm,
	FLinearColor DefaultColor,
	float GravityZ,
	bool bLooping,
	bool bAddWindBinding,
	bool bRibbonRenderer,
	int32 ParticleCap,
	FString& OutSummary)
{
	const FString VelMode = bAddWindBinding ? TEXT("Wind") : (bRibbonRenderer ? TEXT("Ribbon") : TEXT("None"));
	const FVector VelMin = bRibbonRenderer ? FVector(1200.0, 0.0, 0.0) : FVector::ZeroVector;
	const FVector VelMax = bRibbonRenderer ? FVector(4800.0, 0.0, 0.0) : FVector::ZeroVector;
	TArray<float> EmptyTimes;
	TArray<FLinearColor> EmptyColors;
	TArray<float> EmptySizes;
	return ConfigureSystemRich(
		System,
		Material,
		BoundsMinCm,
		BoundsMaxCm,
		WarmupSeconds,
		SpawnRateOrBurst,
		LifeMin,
		LifeMax,
		SizeMin,
		SizeMax,
		1.0f,
		TEXT("Box"),
		ShapeBoxCm,
		20.0f,
		16.0f,
		DefaultColor,
		false,
		GravityZ,
		GravityZ,
		0.0f,
		0.0f,
		25.0f,
		0.0f,
		bLooping,
		VelMode,
		VelMin,
		VelMax,
		false,
		bRibbonRenderer,
		ParticleCap,
		EmptyTimes,
		EmptyColors,
		EmptyTimes,
		EmptySizes,
		OutSummary);
}

bool UAshfallNiagaraSetupLibrary::ConfigureSystemRich(
	UNiagaraSystem* System,
	UMaterialInterface* Material,
	FVector BoundsMinCm,
	FVector BoundsMaxCm,
	float WarmupSeconds,
	float SpawnRateOrBurst,
	float LifeMin,
	float LifeMax,
	float SizeMin,
	float SizeMax,
	float SpriteAspect,
	FString ShapeKind,
	FVector ShapeBoxCm,
	float ShapeRadiusCm,
	float ShapeHeightCm,
	FLinearColor DefaultColor,
	bool bBindUserColor,
	float GravityZMin,
	float GravityZMax,
	float DragAmount,
	float CurlNoiseStrength,
	float CurlNoiseFrequency,
	float RotationRateDeg,
	bool bLooping,
	FString VelocityMode,
	FVector VelocityMinOrDir,
	FVector VelocityMaxOrConeParams,
	bool bVelocityAligned,
	bool bRibbonRenderer,
	int32 ParticleCap,
	const TArray<float>& ColorTimes,
	const TArray<FLinearColor>& ColorKeys,
	const TArray<float>& SizeTimes,
	const TArray<float>& SizeKeys,
	FString& OutSummary)
{
	if (!System)
	{
		OutSummary = TEXT("null system");
		return false;
	}

	using namespace AshfallNiagaraLocal;
	FNiagaraUserRedirectionParameterStore& Store = System->GetExposedParameters();
	EnsureExposedValue(Store, AshfallNiagara::ParamWindVector, FNiagaraTypeDefinition::GetVec3Def(), FVector3f::ZeroVector);
	EnsureExposedValue(Store, AshfallNiagara::ParamVisibility, FNiagaraTypeDefinition::GetFloatDef(), 1.0f);
	EnsureExposedValue(Store, AshfallNiagara::ParamIntensity, FNiagaraTypeDefinition::GetFloatDef(), 1.0f);
	EnsureExposedValue(Store, AshfallNiagara::ParamColor, FNiagaraTypeDefinition::GetColorDef(), DefaultColor);
	EnsureExposedValue(Store, AshfallNiagara::ParamSize, FNiagaraTypeDefinition::GetFloatDef(), FMath::Max(1.0f, SizeMax));
	EnsureExposedValue(Store, AshfallNiagara::ParamEndPoint, FNiagaraTypeDefinition::GetVec3Def(), FVector3f(100.f, 0.f, 0.f));

	const FBox FixedBounds(BoundsMinCm, BoundsMaxCm);
	System->bFixedBounds = true;
	System->SetFixedBounds(FixedBounds);

	if (FFloatProperty* WarmupProp = FindFProperty<FFloatProperty>(UNiagaraSystem::StaticClass(), TEXT("WarmupTime")))
	{
		WarmupProp->SetPropertyValue_InContainer(System, FMath::Max(0.f, WarmupSeconds));
	}

	FRichSystemConfig Cfg;
	Cfg.Material = Material;
	Cfg.FixedBounds = FixedBounds;
	Cfg.SpawnRateOrBurst = SpawnRateOrBurst;
	Cfg.LifeMin = LifeMin;
	Cfg.LifeMax = LifeMax;
	Cfg.SizeMin = SizeMin;
	Cfg.SizeMax = SizeMax;
	Cfg.SpriteAspect = SpriteAspect;
	Cfg.ShapeKind = ShapeKind;
	Cfg.ShapeBoxCm = ShapeBoxCm;
	Cfg.ShapeRadiusCm = ShapeRadiusCm;
	Cfg.ShapeHeightCm = ShapeHeightCm;
	Cfg.DefaultColor = DefaultColor;
	Cfg.bBindUserColor = bBindUserColor;
	Cfg.GravityZMin = GravityZMin;
	Cfg.GravityZMax = GravityZMax;
	Cfg.DragAmount = DragAmount;
	Cfg.CurlNoiseStrength = CurlNoiseStrength;
	Cfg.CurlNoiseFrequency = CurlNoiseFrequency;
	Cfg.RotationRateDeg = RotationRateDeg;
	Cfg.bLooping = bLooping;
	Cfg.VelocityMode = VelocityMode;
	Cfg.VelocityMinOrDir = VelocityMinOrDir;
	Cfg.VelocityMaxOrConeParams = VelocityMaxOrConeParams;
	Cfg.bVelocityAligned = bVelocityAligned;
	Cfg.bRibbonRenderer = bRibbonRenderer;
	Cfg.ParticleCap = ParticleCap;
	Cfg.ColorTimes = ColorTimes;
	Cfg.ColorKeys = ColorKeys;
	Cfg.SizeTimes = SizeTimes;
	Cfg.SizeKeys = SizeKeys;

	OutSummary.Reset();
	for (FNiagaraEmitterHandle& Handle : System->GetEmitterHandles())
	{
		if (Handle.GetEmitterMode() == ENiagaraEmitterMode::Stateless)
		{
			ConfigureStatelessEmitter(Handle.GetEmitterBase(), Cfg, OutSummary);
		}
		else if (FVersionedNiagaraEmitterData* Data = Handle.GetEmitterData())
		{
			Data->SimTarget = ENiagaraSimTarget::GPUComputeSim;
			Data->CalculateBoundsMode = ENiagaraEmitterCalculateBoundMode::Fixed;
			Data->FixedBounds = FixedBounds;
			Data->AllocationMode = EParticleAllocationMode::FixedCount;
			Data->PreAllocationCount = FMath::Clamp(ParticleCap, 4, 256);
			for (UNiagaraRendererProperties* Renderer : Data->GetRenderers())
			{
				if (UNiagaraSpriteRendererProperties* Sprite = Cast<UNiagaraSpriteRendererProperties>(Renderer))
				{
					if (Material)
					{
						Sprite->Material = Material;
					}
					Sprite->Alignment = bVelocityAligned ? ENiagaraSpriteAlignment::VelocityAligned : ENiagaraSpriteAlignment::Unaligned;
					Sprite->bCastShadows = false;
				}
				else if (UNiagaraRibbonRendererProperties* Ribbon = Cast<UNiagaraRibbonRendererProperties>(Renderer))
				{
					if (Material)
					{
						Ribbon->Material = Material;
					}
					Ribbon->bCastShadows = false;
				}
			}
			OutSummary += FString::Printf(TEXT("GPUStandard(cap=%d)"), Data->PreAllocationCount);
		}
	}

	System->MarkPackageDirty();
	System->PostEditChange();
	System->RequestCompile(true);
	System->WaitForCompilationComplete(true, false);
	return System->IsValid();
}
#endif
