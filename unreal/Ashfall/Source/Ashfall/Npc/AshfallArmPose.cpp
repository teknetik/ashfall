#include "Npc/AshfallArmPose.h"

#include "Dom/JsonObject.h"
#include "ReferenceSkeleton.h"

// ---- profiles -----------------------------------------------------------------------------------------------------

void FAshfallArmPoseProfile::Lerp(const FAshfallArmPoseProfile& A, const FAshfallArmPoseProfile& B, float T, FAshfallArmPoseProfile& R)
{
	auto L = [T](float X, float Y) { return X + (Y - X) * T; };
	R.ShoulderLiftMax = L(A.ShoulderLiftMax, B.ShoulderLiftMax);
	R.AbductionTarget = L(A.AbductionTarget, B.AbductionTarget);
	R.AbductionPull = L(A.AbductionPull, B.AbductionPull);
	R.AbductionMin = L(A.AbductionMin, B.AbductionMin);
	R.ForwardMax = L(A.ForwardMax, B.ForwardMax);
	R.ForwardKeep = L(A.ForwardKeep, B.ForwardKeep);
	R.ElbowOutTarget = L(A.ElbowOutTarget, B.ElbowOutTarget);
	R.ElbowOutPull = L(A.ElbowOutPull, B.ElbowOutPull);
	R.ElbowFlexMin = L(A.ElbowFlexMin, B.ElbowFlexMin);
	R.ElbowFlexMax = L(A.ElbowFlexMax, B.ElbowFlexMax);
	R.HandReachMax = L(A.HandReachMax, B.HandReachMax);
	R.PalmTarget = L(A.PalmTarget, B.PalmTarget);
	R.PalmPull = L(A.PalmPull, B.PalmPull);
	R.TwistOnForearm = L(A.TwistOnForearm, B.TwistOnForearm);
	R.WristKeep = L(A.WristKeep, B.WristKeep);
	R.WristMaxBend = L(A.WristMaxBend, B.WristMaxBend);
	R.FingerCurl = L(A.FingerCurl, B.FingerCurl);
	R.ThumbCurl = L(A.ThumbCurl, B.ThumbCurl);
	R.SpreadPull = L(A.SpreadPull, B.SpreadPull);
}

void FAshfallArmPoseProfile::ReadJson(const FJsonObject& O)
{
	auto F = [&O](const TCHAR* Name, float& Out)
	{
		double V;
		if (O.TryGetNumberField(Name, V)) { Out = float(V); }
	};
	F(TEXT("shoulderLiftMax"), ShoulderLiftMax); F(TEXT("abductionTarget"), AbductionTarget); F(TEXT("abductionPull"), AbductionPull);
	F(TEXT("abductionMin"), AbductionMin); F(TEXT("forwardMax"), ForwardMax); F(TEXT("forwardKeep"), ForwardKeep);
	F(TEXT("elbowOutTarget"), ElbowOutTarget); F(TEXT("elbowOutPull"), ElbowOutPull); F(TEXT("elbowFlexMin"), ElbowFlexMin);
	F(TEXT("elbowFlexMax"), ElbowFlexMax); F(TEXT("handReachMax"), HandReachMax); F(TEXT("palmTarget"), PalmTarget);
	F(TEXT("palmPull"), PalmPull); F(TEXT("twistOnForearm"), TwistOnForearm); F(TEXT("wristKeep"), WristKeep);
	F(TEXT("wristMaxBend"), WristMaxBend); F(TEXT("fingerCurl"), FingerCurl); F(TEXT("thumbCurl"), ThumbCurl);
	F(TEXT("spreadPull"), SpreadPull);
}

const FAshfallArmPoseProfile& FAshfallArmPoseSet::ForState(uint8 State) const
{
	switch (State)
	{
	case 1: return Walk;
	case 2: return Run;
	case 3: return Talk;
	case 4: return Air;
	default: return Idle;
	}
}

bool FAshfallArmPoseSet::ReadJson(const FJsonObject& O)
{
	const TSharedPtr<FJsonObject>* S;
	if (O.TryGetObjectField(TEXT("idle"), S)) { Idle.ReadJson(**S); }
	if (O.TryGetObjectField(TEXT("walk"), S)) { Walk.ReadJson(**S); }
	if (O.TryGetObjectField(TEXT("run"), S)) { Run.ReadJson(**S); }
	if (O.TryGetObjectField(TEXT("talk"), S)) { Talk.ReadJson(**S); }
	if (O.TryGetObjectField(TEXT("air"), S)) { Air.ReadJson(**S); }
	double V;
	if (O.TryGetNumberField(TEXT("weight"), V)) { Weight = float(V); }
	if (O.TryGetNumberField(TEXT("blendSeconds"), V)) { BlendSeconds = float(V); }
	if (O.TryGetNumberField(TEXT("activeDistance"), V)) { ActiveDistance = float(V); }
	O.TryGetBoolField(TEXT("fingers"), bFingers);
	bEnabled = true;
	return true;
}

// ---- math (Unity ArmPoseMath) -------------------------------------------------------------------------------------

namespace
{
	FVector Norm(const FVector& V) { return V.GetSafeNormal(); }
	float Clamp1(float V) { return FMath::Clamp(V, -1.f, 1.f); }
	FQuat AngleAxis(float Degrees, const FVector& Axis) { return FQuat(Axis.GetSafeNormal(), FMath::DegreesToRadians(Degrees)); }
	FQuat FromTo(const FVector& A, const FVector& B) { return FQuat::FindBetweenVectors(A, B); }
}

float FAshfallArmPoseMath::Angle(const FVector& A, const FVector& B)
{
	const double D = FMath::Sqrt(A.SizeSquared() * B.SizeSquared());
	if (D < 1e-15) { return 0.f; }
	return FMath::RadiansToDegrees(FMath::Acos(Clamp1(float(FVector::DotProduct(A, B) / D))));
}

float FAshfallArmPoseMath::DeltaAngle(float Current, float Target)
{
	float D = FMath::Fmod(Target - Current, 360.f);
	if (D < 0.f) { D += 360.f; }
	if (D > 180.f) { D -= 360.f; }
	return D;
}

float FAshfallArmPoseMath::Abduction(const FVector& U, const FVector& L) { return FMath::RadiansToDegrees(FMath::Asin(Clamp1(float(FVector::DotProduct(Norm(U), Norm(L)))))); }
float FAshfallArmPoseMath::Forward(const FVector& U, const FVector& F) { return FMath::RadiansToDegrees(FMath::Asin(Clamp1(float(FVector::DotProduct(Norm(U), Norm(F)))))); }
float FAshfallArmPoseMath::ElbowFlex(const FVector& U, const FVector& F) { return Angle(U, F); }

FVector FAshfallArmPoseMath::BendDirection(const FVector& UpperDir, const FVector& ForeDir)
{
	const FVector U = Norm(UpperDir);
	const FVector B = ForeDir - FVector::DotProduct(ForeDir, U) * U;
	return B.SizeSquared() < 1e-8 ? FVector::ZeroVector : B.GetUnsafeNormal();
}

FVector FAshfallArmPoseMath::Front(const FVector& UpperDir, const FVector& Fwd, const FVector& Up)
{
	const FVector U = Norm(UpperDir);
	const float Theta = FMath::Atan2(float(FVector::DotProduct(U, Fwd)), float(-FVector::DotProduct(U, Up)));
	return Fwd * FMath::Cos(Theta) + Up * FMath::Sin(Theta);
}

float FAshfallArmPoseMath::ElbowOut(const FVector& UpperDir, const FVector& BendDir, const FVector& Fwd, const FVector& Up, const FVector& Lateral)
{
	const FVector U = Norm(UpperDir);
	const FVector Fr = Front(U, Fwd, Up);
	FVector F = Fr - FVector::DotProduct(Fr, U) * U;
	FVector M = -Lateral - FVector::DotProduct(-Lateral, U) * U;
	if (F.SizeSquared() < 1e-8 || BendDir.SizeSquared() < 1e-8) { return 0.f; }
	F.Normalize();
	M = M - FVector::DotProduct(M, F) * F;
	if (M.SizeSquared() < 1e-8) { return 0.f; }
	M.Normalize();
	return FMath::RadiansToDegrees(FMath::Atan2(float(FVector::DotProduct(BendDir, M)), float(FVector::DotProduct(BendDir, F))));
}

float FAshfallArmPoseMath::PalmFacing(const FVector& ForeDir, const FVector& PalmNormal, const FVector& Lateral, float Side)
{
	const FVector F = Norm(ForeDir);
	FVector M = -Lateral - FVector::DotProduct(-Lateral, F) * F;
	if (M.SizeSquared() < 1e-6) { return 0.f; }
	M.Normalize();
	const FVector Back = Side * FVector::CrossProduct(F, M);
	const FVector P = PalmNormal - FVector::DotProduct(PalmNormal, F) * F;
	return FMath::RadiansToDegrees(FMath::Atan2(float(FVector::DotProduct(P, Back)), float(FVector::DotProduct(P, M))));
}

float FAshfallArmPoseMath::PullDown(float V, float T, float Pull) { return V > T ? T + (V - T) * (1.f - FMath::Clamp(Pull, 0.f, 1.f)) : V; }
float FAshfallArmPoseMath::SoftMax(float V, float Limit, float Keep) { return V > Limit ? Limit + (V - Limit) * FMath::Clamp(Keep, 0.f, 1.f) : V; }

FVector FAshfallArmPoseMath::WithAbduction(const FVector& Dir, const FVector& Lateral, float AbductionDeg)
{
	const FVector L = Norm(Lateral);
	FVector S = Dir - FVector::DotProduct(Dir, L) * L;
	if (S.SizeSquared() < 1e-8) { return Norm(Dir); }
	S.Normalize();
	const float A = FMath::DegreesToRadians(AbductionDeg);
	return Norm(S * FMath::Cos(A) + L * FMath::Sin(A));
}

FVector FAshfallArmPoseMath::WithForward(FVector Dir, const FVector& Forward, const FVector& Up, float ForwardDeg)
{
	const FVector F = Norm(Forward);
	const FVector U = Norm(Up - FVector::DotProduct(Up, F) * F);
	Dir.Normalize();
	const float Fd = float(FVector::DotProduct(Dir, F)), Ud = float(FVector::DotProduct(Dir, U));
	const FVector Side = Dir - Fd * F - Ud * U;
	const float S2 = float(Side.SizeSquared());
	float F2 = FMath::Sin(FMath::DegreesToRadians(ForwardDeg));
	const float Rest = FMath::Max(0.f, 1.f - S2);
	F2 = FMath::Clamp(F2, -FMath::Sqrt(Rest), FMath::Sqrt(Rest));
	const float U2 = FMath::Sqrt(FMath::Max(0.f, Rest - F2 * F2)) * (Ud > 0.f ? 1.f : -1.f);
	return Norm(Side + F * F2 + U * U2);
}

// ---- chain ----------------------------------------------------------------------------------------------------------

void FAshfallBoneChain::Reset()
{
	PoseIndex.Reset(); Parent.Reset(); External.Reset(); Local.Reset(); Component.Reset();
}

int32 FAshfallBoneChain::Add(int32 InPoseIndex, int32 ParentEntry, const FTransform& InLocal, const FTransform& ExternalParentCS)
{
	PoseIndex.Add(InPoseIndex); Parent.Add(ParentEntry); External.Add(ExternalParentCS); Local.Add(InLocal);
	Component.Add(InLocal * (ParentEntry == INDEX_NONE ? ExternalParentCS : Component[ParentEntry]));
	return Local.Num() - 1;
}

void FAshfallBoneChain::SetRot(int32 I, const FQuat& ComponentRotation)
{
	FTransform C = Component[I];
	C.SetRotation(ComponentRotation.GetNormalized());
	const FTransform& P = Parent[I] == INDEX_NONE ? External[I] : Component[Parent[I]];
	FTransform L = C.GetRelativeTransform(P);
	L.SetTranslation(Local[I].GetTranslation());   // rotation only, as Unity Transform.rotation
	L.SetScale3D(Local[I].GetScale3D());
	Local[I] = L;
	Refresh(I);
}

void FAshfallBoneChain::Refresh(int32 From)
{
	for (int32 I = From; I < Local.Num(); ++I)
	{
		Component[I] = Local[I] * (Parent[I] == INDEX_NONE ? External[I] : Component[Parent[I]]);
	}
}

// ---- rig --------------------------------------------------------------------------------------------------------------

FAshfallArmRig::FBones::FBones()
{
	for (int32 S = 0; S < 2; ++S) { for (int32 I = 0; I < 15; ++I) { Fingers[S][I] = INDEX_NONE; } }
}

bool FAshfallArmRig::Bind(const FReferenceSkeleton& Ref, const FVector& InForward, const FVector& InUp, const FVector& InRight)
{
	bBound = false;
	ComponentForward = InForward; ComponentUp = InUp; ComponentRight = InRight;
	Bones = FBones();
	auto Find = [&Ref](std::initializer_list<const TCHAR*> Names)
	{
		for (const TCHAR* N : Names)
		{
			const int32 I = Ref.FindBoneIndex(FName(N));
			if (I != INDEX_NONE) { return I; }
		}
		return int32(INDEX_NONE);
	};
	const TCHAR* SideName[2] = { TEXT("Left"), TEXT("Right") };
	static const TCHAR* Digits[5] = { TEXT("Thumb"), TEXT("Index"), TEXT("Middle"), TEXT("Ring"), TEXT("Pinky") };
	for (int32 S = 0; S < 2; ++S)
	{
		const FString P = SideName[S];
		Bones.Shoulder[S] = Ref.FindBoneIndex(FName(*(P + TEXT("Shoulder"))));
		Bones.Arm[S] = Ref.FindBoneIndex(FName(*(P + TEXT("Arm"))));
		Bones.ForeArm[S] = Ref.FindBoneIndex(FName(*(P + TEXT("ForeArm"))));
		Bones.Hand[S] = Ref.FindBoneIndex(FName(*(P + TEXT("Hand"))));
		bool bAll = true;
		for (int32 D = 0; D < 5; ++D)
		{
			for (int32 J = 0; J < 3; ++J)
			{
				const int32 I = Ref.FindBoneIndex(FName(*FString::Printf(TEXT("%sHand%s%d"), *P, Digits[D], J + 1)));
				Bones.Fingers[S][D * 3 + J] = I;
				bAll &= I != INDEX_NONE;
			}
		}
		Bones.bFingers[S] = bAll;
	}
	Bones.Neck = Find({ TEXT("neck"), TEXT("Neck") });
	Bones.Head = Find({ TEXT("Head"), TEXT("head") });
	if (Bones.Shoulder[0] != INDEX_NONE)
	{
		Bones.Chest = Ref.GetParentIndex(Bones.Shoulder[0]);
	}
	else if (Bones.Arm[0] != INDEX_NONE)
	{
		Bones.Chest = Ref.GetParentIndex(Bones.Arm[0]);
	}

	// reference pose in component space
	const TArray<FTransform>& Pose = Ref.GetRefBonePose();
	TArray<FTransform> CS; CS.SetNum(Pose.Num());
	for (int32 I = 0; I < Pose.Num(); ++I)
	{
		const int32 P = Ref.GetParentIndex(I);
		CS[I] = P == INDEX_NONE ? Pose[I] : Pose[I] * CS[P];
	}
	auto R = [&CS](int32 I) { return CS[I].GetRotation(); };
	auto Pos = [&CS](int32 I) { return CS[I].GetLocation(); };

	if (Bones.Head != INDEX_NONE)
	{
		HeadFace = R(Bones.Head).Inverse().RotateVector(ComponentForward);
		HeadUp = R(Bones.Head).Inverse().RotateVector(ComponentUp);
	}
	if (Bones.Neck != INDEX_NONE)
	{
		NeckFace = R(Bones.Neck).Inverse().RotateVector(ComponentForward);
		NeckUp = R(Bones.Neck).Inverse().RotateVector(ComponentUp);
	}
	if (Bones.Chest == INDEX_NONE) { return false; }
	for (int32 S = 0; S < 2; ++S)
	{
		if (Bones.Arm[S] == INDEX_NONE || Bones.ForeArm[S] == INDEX_NONE || Bones.Hand[S] == INDEX_NONE) { return false; }
	}
	const FQuat ChestInv = R(Bones.Chest).Inverse();
	ChestRight = ChestInv.RotateVector(ComponentRight);
	ChestUp = ChestInv.RotateVector(ComponentUp);
	ChestForward = ChestInv.RotateVector(ComponentForward);
	for (int32 S = 0; S < 2; ++S)
	{
		const float Side = S == 1 ? 1.f : -1.f;
		const FQuat Inv = R(Bones.Hand[S]).Inverse();
		const int32 Index = Bones.Fingers[S][3], Middle = Bones.Fingers[S][6], Pinky = Bones.Fingers[S][12];
		if (Index != INDEX_NONE && Middle != INDEX_NONE && Pinky != INDEX_NONE)
		{
			const FVector D = (Pos(Middle) - Pos(Bones.Hand[S])).GetSafeNormal();
			const FVector Across = Pos(Index) - Pos(Pinky);
			const FVector N = (Side * FVector::CrossProduct(D, Across)).GetSafeNormal();
			HandDir[S] = Inv.RotateVector(D);
			Palm[S] = Inv.RotateVector(N);
		}
		else
		{
			const FVector Fd = (Pos(Bones.Hand[S]) - Pos(Bones.ForeArm[S])).GetSafeNormal();
			const FVector Down = -ComponentUp;
			const FVector Pd = (Down - FVector::DotProduct(Down, Fd) * Fd).GetSafeNormal();
			HandDir[S] = Inv.RotateVector(Fd);
			Palm[S] = Inv.RotateVector(Pd);
		}
		LiftBind[S] = float(FVector::DotProduct(Pos(Bones.Arm[S]) - Pos(Bones.Chest), ComponentUp));
	}
	bBound = true;
	return true;
}

void FAshfallArmRig::AimBone(FAshfallBoneChain& Chain, int32 Bone, int32 Child, const FVector& Desired)
{
	const FVector Cur = Chain.Pos(Child) - Chain.Pos(Bone);
	if (Cur.SizeSquared() < 1e-10 || Desired.SizeSquared() < 1e-10) { return; }
	const float Before = FAshfallArmPoseMath::Angle(Cur, Desired);
	if (Before < .01f) { return; }
	const FQuat Q0 = Chain.Rot(Bone);
	const FQuat Q = FromTo(Cur, Desired);
	Chain.SetRot(Bone, Q * Q0);
	if (FAshfallArmPoseMath::Angle(Chain.Pos(Child) - Chain.Pos(Bone), Desired) > Before * .5f)
	{
		Chain.SetRot(Bone, Q.Inverse() * Q0);
		if (FAshfallArmPoseMath::Angle(Chain.Pos(Child) - Chain.Pos(Bone), Desired) > Before) { Chain.SetRot(Bone, Q0); }
	}
}

void FAshfallArmRig::TurnBest(FAshfallBoneChain& Chain, int32 Bone, const FVector& Axis, float Magnitude, TFunctionRef<float()> Cost) const
{
	if (FMath::Abs(Magnitude) < .01f || Axis.SizeSquared() < 1e-10) { return; }
	const FQuat Q0 = Chain.Rot(Bone);
	const float C0 = Cost();
	Chain.SetRot(Bone, AngleAxis(Magnitude, Axis) * Q0); const float A = Cost();
	Chain.SetRot(Bone, AngleAxis(-Magnitude, Axis) * Q0); const float B = Cost();
	Chain.SetRot(Bone, A <= B && A < C0 ? AngleAxis(Magnitude, Axis) * Q0 : (B < C0 ? AngleAxis(-Magnitude, Axis) * Q0 : Q0));
}

void FAshfallArmRig::ApplyArm(FAshfallBoneChain& C, int32 Clav, int32 Upper, int32 Fore, int32 Hand, const int32* FingerE, int32 S,
	const FTransform& ChestCS, const FAshfallArmPoseProfile& P, float W, float ScaleToCm) const
{
	using M = FAshfallArmPoseMath;
	const float Side = S == 1 ? 1.f : -1.f;
	const FQuat ChestRot = ChestCS.GetRotation();
	const FVector ChestPos = ChestCS.GetLocation();
	const FVector Right = ChestRot.RotateVector(ChestRight), Up = ChestRot.RotateVector(ChestUp), Fwd = ChestRot.RotateVector(ChestForward);
	const FVector Lat = Side * Right;
	const FVector HandDirLocal = HandDir[S], PalmLocal = Palm[S];
	const float Scale = FMath::Max(ScaleToCm, 1e-3f);

	const FVector D0 = (C.Pos(Fore) - C.Pos(Upper)).GetSafeNormal();
	const float Abd = M::Abduction(D0, Lat), Fw = M::Forward(D0, Fwd);
	// 1. collarbone: a raised shoulder joint comes down to the allowed lift (cm)
	if (Clav != INDEX_NONE)
	{
		const float Lift = (float(FVector::DotProduct(C.Pos(Upper) - ChestPos, Up)) - LiftBind[S]) * Scale;
		if (Lift > P.ShoulderLiftMax)
		{
			const FVector Arm = C.Pos(Upper) - C.Pos(Clav);
			const float Len = float(Arm.Size()) * Scale;
			if (Len > 1.f)
			{
				const float Want = FMath::Lerp(Lift, P.ShoulderLiftMax, W);
				const float Drop = FMath::RadiansToDegrees(FMath::Asin(FMath::Clamp((Lift - Want) / Len, 0.f, 1.f)));
				TurnBest(C, Clav, FVector::CrossProduct(Arm, Up), Drop, [&]()
				{
					return FMath::Abs((float(FVector::DotProduct(C.Pos(Upper) - ChestPos, Up)) - LiftBind[S]) * Scale - Want);
				});
			}
		}
	}
	// 2. upper arm: lean out of the body and forward reach
	float Abd2 = M::PullDown(Abd, P.AbductionTarget, P.AbductionPull);
	if (Abd2 < P.AbductionMin) { Abd2 = FMath::Min(Abd, P.AbductionMin); }
	const float Fw2 = M::SoftMax(Fw, P.ForwardMax, P.ForwardKeep);
	const FVector D2 = M::WithForward(M::WithAbduction(D0, Lat, FMath::Lerp(Abd, Abd2, W)), Fwd, Up, FMath::Lerp(Fw, Fw2, W));
	AimBone(C, Upper, Fore, D2);
	FVector D = (C.Pos(Fore) - C.Pos(Upper)).GetSafeNormal();
	// 3. elbow turned out: twist the upper arm about its own axis once the elbow is bent enough to show it
	FVector Fd = (C.Pos(Hand) - C.Pos(Fore)).GetSafeNormal();
	float Flex = M::ElbowFlex(D, Fd);
	const float FlexWeight = FMath::Clamp((Flex - 10.f) / 20.f, 0.f, 1.f);
	if (FlexWeight > 0.f)
	{
		const float OutNow = M::ElbowOut(D, M::BendDirection(D, Fd), Fwd, Up, Lat);
		float OutWant = M::PullDown(OutNow, P.ElbowOutTarget, P.ElbowOutPull);
		if (OutNow < -P.ElbowOutTarget) { OutWant = OutNow + (-P.ElbowOutTarget - OutNow) * P.ElbowOutPull; }
		const float Mag = FMath::Abs(M::DeltaAngle(OutNow, OutWant)) * W * FlexWeight;
		const FVector U = D;
		TurnBest(C, Upper, U, Mag, [&]()
		{
			const FVector Dd = (C.Pos(Fore) - C.Pos(Upper)).GetSafeNormal();
			return FMath::Abs(M::DeltaAngle(M::ElbowOut(Dd, M::BendDirection(Dd, (C.Pos(Hand) - C.Pos(Fore)).GetSafeNormal()), Fwd, Up, Lat), OutWant));
		});
	}
	// 4. elbow bend: a slight bend at least, never past the max (forward when the arm is straight)
	Fd = (C.Pos(Hand) - C.Pos(Fore)).GetSafeNormal();
	Flex = M::ElbowFlex(D, Fd);
	{
		const FVector Front = M::Front(D, Fwd, Up);
		const FVector FrontPerp = (Front - FVector::DotProduct(Front, D) * D).GetSafeNormal();
		FVector Bend = M::BendDirection(D, Fd);
		const bool bBackward = !Bend.IsZero() && FVector::DotProduct(Bend, FrontPerp) < -.2f && Flex < 40.f;
		if (Bend.IsZero() || Flex < 6.f || bBackward)
		{
			Bend = FrontPerp;
			if (bBackward) { Flex = -Flex; }
		}
		const float FlexWant = FMath::Lerp(Flex, FMath::Clamp(Flex, P.ElbowFlexMin, P.ElbowFlexMax), W);
		if (FMath::Abs(FlexWant - Flex) > .01f)
		{
			const FVector Axis = FVector::CrossProduct(D, Bend);
			AimBone(C, Fore, Hand, AngleAxis(FlexWant, Axis).RotateVector(D));
			const FVector Nb = M::BendDirection(D, (C.Pos(Hand) - C.Pos(Fore)).GetSafeNormal());
			if (FVector::DotProduct(Nb, Bend) < 0.f) { AimBone(C, Fore, Hand, AngleAxis(-FlexWant, Axis).RotateVector(D)); }
		}
	}
	// 4b. reach: a hand far ahead of the shoulder swings down about the shoulder (elbow bend kept)
	{
		const float Reach = float(FVector::DotProduct(C.Pos(Hand) - C.Pos(Upper), Fwd)) * Scale;
		const float ReachMax = P.HandReachMax * 100.f;
		if (Reach > ReachMax)
		{
			const float Target = FMath::Lerp(Reach, ReachMax, W);
			const float Len = float((C.Pos(Hand) - C.Pos(Upper)).Size()) * Scale;
			const float Ang = FMath::RadiansToDegrees(FMath::Asin(FMath::Clamp((Reach - Target) / FMath::Max(1.f, Len), 0.f, 1.f)));
			TurnBest(C, Upper, Right, Ang, [&]() { return FMath::Abs(float(FVector::DotProduct(C.Pos(Hand) - C.Pos(Upper), Fwd)) * Scale - Target); });
			D = (C.Pos(Fore) - C.Pos(Upper)).GetSafeNormal();
		}
	}
	// 5. forearm twist: palm toward the thigh (split between forearm and hand)
	Fd = (C.Pos(Hand) - C.Pos(Fore)).GetSafeNormal();
	const float Pf = M::PalmFacing(Fd, C.Rot(Hand).RotateVector(PalmLocal), Lat, Side);
	float PfWant = Pf;
	if (Pf > P.PalmTarget) { PfWant = Pf - (Pf - P.PalmTarget) * P.PalmPull; }
	else if (Pf < P.PalmTarget - 45.f) { PfWant = Pf + (P.PalmTarget - 45.f - Pf) * P.PalmPull; }
	const float Twist = FMath::Abs(M::DeltaAngle(Pf, PfWant)) * W;
	if (Twist > .01f)
	{
		auto Cost = [&]()
		{
			const FVector F2 = (C.Pos(Hand) - C.Pos(Fore)).GetSafeNormal();
			return FMath::Abs(M::DeltaAngle(M::PalmFacing(F2, C.Rot(Hand).RotateVector(PalmLocal), Lat, Side), PfWant));
		};
		const FQuat H0 = C.Rot(Hand), Fo0 = C.Rot(Fore);
		float Best = TNumericLimits<float>::Max(); float Sign = 1.f;
		for (const float Sg : { 1.f, -1.f })
		{
			C.SetRot(Fore, AngleAxis(Sg * Twist * P.TwistOnForearm, Fd) * Fo0);
			C.SetRot(Hand, AngleAxis(Sg * Twist, Fd) * H0);
			const float Cv = Cost();
			if (Cv < Best) { Best = Cv; Sign = Sg; }
		}
		C.SetRot(Fore, AngleAxis(Sign * Twist * P.TwistOnForearm, Fd) * Fo0);
		C.SetRot(Hand, AngleAxis(Sign * Twist, Fd) * H0);
	}
	// 6. wrist bend
	Fd = (C.Pos(Hand) - C.Pos(Fore)).GetSafeNormal();
	const FVector Hd = C.Rot(Hand).RotateVector(HandDirLocal);
	const float BendNow = M::Angle(Fd, Hd);
	const float BendWant = FMath::Lerp(BendNow, FMath::Min(BendNow * P.WristKeep, P.WristMaxBend), W);
	if (BendNow > .5f && BendWant < BendNow)
	{
		C.SetRot(Hand, FQuat::Slerp(FQuat::Identity, FromTo(Hd, Fd), 1.f - BendWant / BendNow) * C.Rot(Hand));
	}
}

void FAshfallArmRig::ApplyFingers(FAshfallBoneChain& C, int32 Hand, const int32* F, int32 S, const FAshfallArmPoseProfile& P, float W) const
{
	if (!F || (P.FingerCurl <= 0.f && P.ThumbCurl <= 0.f && P.SpreadPull <= 0.f)) { return; }
	for (int32 I = 0; I < 15; ++I) { if (F[I] == INDEX_NONE) { return; } }
	const FVector PalmN = C.Rot(Hand).RotateVector(Palm[S]);
	const FVector MidDir = (C.Pos(F[7]) - C.Pos(F[6])).GetSafeNormal();
	for (int32 Digit = 0; Digit < 5; ++Digit)
	{
		const float Curl = (Digit == 0 ? P.ThumbCurl : P.FingerCurl) * W;
		for (int32 J = 0; J < 3; ++J)
		{
			const int32 B = F[Digit * 3 + J];
			const int32 Next = J < 2 ? F[Digit * 3 + J + 1] : INDEX_NONE;
			const int32 Prev = J > 0 ? F[Digit * 3 + J - 1] : INDEX_NONE;
			FVector Dir = Next != INDEX_NONE ? C.Pos(Next) - C.Pos(B) : (Prev != INDEX_NONE ? C.Pos(B) - C.Pos(Prev) : FVector::ZeroVector);
			if (Dir.SizeSquared() < 1e-10) { continue; }
			Dir.Normalize();
			if (J == 0 && Digit > 0 && Digit != 2 && P.SpreadPull > 0.f)
			{
				const FVector A = Dir - FVector::DotProduct(Dir, PalmN) * PalmN;
				const FVector Mv = MidDir - FVector::DotProduct(MidDir, PalmN) * PalmN;
				if (A.SizeSquared() > 1e-8 && Mv.SizeSquared() > 1e-8)
				{
					const FQuat Sq = FQuat::Slerp(FQuat::Identity, FromTo(A, Mv), P.SpreadPull * W * .6f);
					C.SetRot(B, Sq * C.Rot(B));
					Dir = Sq.RotateVector(Dir);
				}
			}
			if (Curl <= 0.f) { continue; }
			const FVector Perp = PalmN - FVector::DotProduct(PalmN, Dir) * Dir;
			if (Perp.SizeSquared() < 1e-8) { continue; }
			const FQuat ToPalm = FromTo(Dir, Perp.GetUnsafeNormal());
			C.SetRot(B, FQuat::Slerp(FQuat::Identity, ToPalm, FMath::Clamp(Curl / 90.f, 0.f, 1.f)) * C.Rot(B));
		}
	}
}

void FAshfallArmRig::AimHead(FAshfallBoneChain& C, int32 NeckE, int32 HeadE, const FVector& DesiredFace, const FVector& DesiredUp, float Weight, float NeckShare) const
{
	if (Weight <= .001f) { return; }
	const FQuat Desired = FRotationMatrix::MakeFromXZ(DesiredFace, DesiredUp).ToQuat();
	auto Aim = [&](int32 E, const FVector& Face, const FVector& UpL, float W)
	{
		const FQuat R = C.Rot(E);
		const FQuat Current = FRotationMatrix::MakeFromXZ(R.RotateVector(Face), R.RotateVector(UpL)).ToQuat();
		C.SetRot(E, FQuat::Slerp(FQuat::Identity, Desired * Current.Inverse(), W) * R);
	};
	if (NeckE != INDEX_NONE) { Aim(NeckE, NeckFace, NeckUp, Weight * NeckShare); }
	if (HeadE != INDEX_NONE) { Aim(HeadE, HeadFace, HeadUp, Weight); }
}
