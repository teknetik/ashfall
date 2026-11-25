using System;
using System.Collections.Generic;
using UnityEngine;
using UnityEngine.UIElements;

namespace AthenHill
{
 /// One-line set-up for a panel root that uses the design kit, and the kit's two game-wide switches.
 ///
 /// AshfallKit.Attach(root) adds Tokens.uss and Kit.uss (once), the class af-tokens (so every var() resolves whether
 /// or not the root matches :root) and keeps the root's af-larger-text class in step with LargerText. Call it for every
 /// panel root that shows kit elements: the HUD document, the Anchor's render-texture panel, stations, system screens.
 ///
 /// The owner of the game's settings sets both switches when the settings load and change:
 ///   AshfallKit.LargerText = settings.largeText;          // Settings > Interface text: Larger
 ///   AshfallMotion.ReducedMotion = settings.reducedMotion; // Settings > Reduced Motion
 /// (Not wired yet: KIT.md names the owner.)
 public static class AshfallKit
 {
  public const string TokensResource="Interface/Tokens",KitResource="Interface/Kit";
  public const string LargerTextClass="af-larger-text",TokensClass="af-tokens";

  static bool largerText;
  static readonly List<WeakReference<VisualElement>> roots=new List<WeakReference<VisualElement>>();
  static StyleSheet tokens,kit;
  static bool warned;

  /// Larger Text for every attached root (type steps x type.larger-text-scale).
  public static bool LargerText
  {
   get=>largerText;
   set
   {
    if(largerText==value)return;
    largerText=value;
    for(int i=roots.Count-1;i>=0;i--)
    {
     if(roots[i].TryGetTarget(out var r))r.EnableInClassList(LargerTextClass,value);
     else roots.RemoveAt(i);
    }
   }
  }

  /// The kit's two style sheets (loaded once; null if missing, which is logged once).
  public static StyleSheet Tokens{get{Load();return tokens;}}
  public static StyleSheet Kit{get{Load();return kit;}}

  static void Load()
  {
   if(tokens!=null&&kit!=null)return;
   tokens=tokens!=null?tokens:Resources.Load<StyleSheet>(TokensResource);
   kit=kit!=null?kit:Resources.Load<StyleSheet>(KitResource);
   if((tokens==null||kit==null)&&!warned)
   {
    warned=true;
    Debug.LogWarning("Ashfall kit: Resources/"+TokensResource+".uss or "+KitResource+".uss is missing; kit screens are unstyled.");
   }
  }

  /// Prepare a panel root for kit elements (see the class note). Safe to call more than once.
  public static void Attach(VisualElement root)
  {
   if(root==null)return;
   Load();
   if(tokens!=null&&!root.styleSheets.Contains(tokens))root.styleSheets.Add(tokens);
   if(kit!=null&&!root.styleSheets.Contains(kit))root.styleSheets.Add(kit);
   root.AddToClassList(TokensClass);
   root.EnableInClassList(LargerTextClass,largerText);
   foreach(var w in roots)if(w.TryGetTarget(out var r)&&r==root)return;
   roots.RemoveAll(w=>!w.TryGetTarget(out _));
   roots.Add(new WeakReference<VisualElement>(root));
  }

  /// Stop keeping root's Larger Text class in step (its sheets and classes stay).
  public static void Detach(VisualElement root)
  {
   roots.RemoveAll(w=>!w.TryGetTarget(out var r)||r==root);
  }
 }
}
