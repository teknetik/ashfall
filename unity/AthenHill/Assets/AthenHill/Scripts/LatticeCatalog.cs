using System;
using UnityEngine;

namespace AthenHill
{
 public enum LatticeCapability { None, Minimap, ThreatAnalysis, LegacySignal }
 public enum LatticeModuleKind { Module, Program }

 [Serializable]
 public sealed class LatticeModule
 {
  public string id,label,description,chipItemId;
  public LatticeModuleKind kind;
  public LatticeCapability capability;
  [Min(0)] public int capacityCost;
  [Min(0)] public int tier;
  public int priority;
  public bool starter;
  public string requiredModule,requiredDiscovery;
 }

 [CreateAssetMenu(menuName="Athen Hill/Lattice Catalog")]
 public sealed class LatticeCatalog:ScriptableObject
 {
  public LatticeModule[] modules=Array.Empty<LatticeModule>();
 }
}
