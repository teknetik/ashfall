using System;
using UnityEngine;
using UnityEngine.UIElements;

namespace AthenHill
{
 /// Shared presentation helpers for station benches and machines (Fabricator, Assembly, Lattice Jack).
 /// Implements boards/RULES.md §§1-4 on top of the Ashfall design kit (Tokens.uss, Kit.uss, AshfallDrawn).
 public static class BenchUiKit
 {
  /// RULES 1.1: KeyCap 22x22 (28x28 Larger Text), 14px caps 600 white glyph, 1.5 white-dim border.
  public static KeyCap MakeKeyCap(string key, bool halo = false)
  {
   var cap = new KeyCap(key) { Halo = halo, pickingMode = PickingMode.Ignore };
   cap.AddToClassList("bench-keycap");
   return cap;
  }

  /// RULES 1.1: Hint word in text face 400 at count size 16 (20 Larger Text), sentence case.
  public static Label MakeHintWord(string word)
  {
   var label = new Label(word ?? "") { pickingMode = PickingMode.Ignore };
   label.AddToClassList("bench-hint-word");
   return label;
  }

  /// RULES 1.1: Separator ("/", "+", "–") between keys in one hint.
  public static Label MakeHintSep(string sep)
  {
   var label = new Label(sep ?? "") { pickingMode = PickingMode.Ignore };
   label.AddToClassList("bench-hint-sep");
   return label;
  }

  /// RULES 1.1: Mouse glyph at 20px (25px Larger Text), white-dim, 1.5 stroke.
  public static AshfallIcon MakeMouseIcon(string iconName, string tone = "white-dim", bool halo = false)
  {
   var icon = new AshfallIcon(iconName) { Tone = tone, Halo = halo, LineWeight = AshfallTokens.Line.Regular, pickingMode = PickingMode.Ignore };
   icon.AddToClassList("bench-mouse-icon");
   return icon;
  }

  /// RULES 1.1: One hint with one or more paired keys (e.g. [↑] [↓] Schematic, [Esc] Close).
  public static VisualElement MakeHint(string word, bool halo, params string[] keys)
  {
   var row = new VisualElement { pickingMode = PickingMode.Ignore };
   row.AddToClassList("bench-hint");
   if (keys != null)
   {
    for (int i = 0; i < keys.Length; i++)
    {
     var cap = MakeKeyCap(keys[i], halo);
     if (i < keys.Length - 1) cap.AddToClassList("bench-keycap--pair");
     row.Add(cap);
    }
   }
   if (!string.IsNullOrEmpty(word)) row.Add(MakeHintWord(word));
   return row;
  }

  /// RULES 1.1: One hint with alternative keys separated by "/" (e.g. [R] / [middle mouse]).
  public static VisualElement MakeAltHint(string word, bool halo, params string[] keys)
  {
   var row = new VisualElement { pickingMode = PickingMode.Ignore };
   row.AddToClassList("bench-hint");
   if (keys != null)
   {
    for (int i = 0; i < keys.Length; i++)
    {
     if (i > 0) row.Add(MakeHintSep("/"));
     row.Add(MakeKeyCap(keys[i], halo));
    }
   }
   if (!string.IsNullOrEmpty(word)) row.Add(MakeHintWord(word));
   return row;
  }

  /// RULES 1.1: One hint with a mouse icon instead of a KeyCap.
  public static VisualElement MakeMouseHint(string mouseIcon, string word, bool halo = false)
  {
   var row = new VisualElement { pickingMode = PickingMode.Ignore };
   row.AddToClassList("bench-hint");
   row.Add(MakeMouseIcon(mouseIcon, "white-dim", halo));
   if (!string.IsNullOrEmpty(word)) row.Add(MakeHintWord(word));
   return row;
  }

  /// RULES 4: Configures a ScrollView for vertical-only scrolling with the 3px cyan track.
  public static void StyleScrollView(ScrollView scroll)
  {
   if (scroll == null) return;
   scroll.horizontalScrollerVisibility = ScrollerVisibility.Hidden;
   scroll.verticalScrollerVisibility = ScrollerVisibility.Auto;
   scroll.AddToClassList("bench-scroll");
  }

  /// Maps weapon mod slot id to its kit vector icon name.
  public static string SlotIconFor(string slot)
  {
   return slot switch
   {
    "grip" => "grip",
    "barrel" => "muzzle",
    "cell" => "cell",
    "optic" => "optic",
    _ => "modify"
   };
  }

  /// RULES 2.2: Focus chrome (2.5px cyan-bright bar + Bracket corners) on a focusable station row, button or hint.
  public sealed class FocusChrome
  {
   public readonly VisualElement Target;
   public readonly VisualElement Bar;
   public readonly Bracket Bracket;
   public bool Focused { get; private set; }
   readonly Action<bool> onFocus;

   public FocusChrome(VisualElement target, bool isHint = false, float barLeft = 4f, float bracketLength = 8f, float bracketInset = -3f, Action<bool> onFocus = null)
   {
    Target = target;
    this.onFocus = onFocus;
    if (!isHint)
    {
     Bar = new VisualElement { pickingMode = PickingMode.Ignore };
     Bar.AddToClassList("bench-focus-bar");
     Bar.style.left = barLeft;
     target.Add(Bar);
    }
    Bracket = new Bracket
    {
     Length = isHint ? 6f : bracketLength,
     LineWeight = isHint ? AshfallTokens.Line.Regular : AshfallTokens.Line.Hairline,
     Inset = isHint ? 0f : bracketInset,
     Tone = isHint ? "cyan-bright" : "cyan",
     pickingMode = PickingMode.Ignore
    };
    Bracket.AddToClassList("bench-focus-bracket");
    if (isHint) Bracket.AddToClassList("bench-focus-bracket--hint");
    target.Add(Bracket);

    target.RegisterCallback<FocusInEvent>(_ => SetFocused(true));
    target.RegisterCallback<FocusOutEvent>(_ => SetFocused(false));
   }

   public void SetFocused(bool on)
   {
    if (Focused == on) return;
    Focused = on;
    Target.EnableInClassList("bench-focused", on);
    if (on) Bracket.PlayLock();
    onFocus?.Invoke(on);
   }
  }

  /// Kit-styled station action button that keeps Button.text intact (transparent) for QA/tests while drawing
  /// CutFrame + RULES 2.2 focus (bar + Bracket + band) + RULES 3 disabled (0.45 + lock icon).
  public sealed class StationButton
  {
   public readonly Button Button;
   public readonly CutFrame Frame;
   public readonly FocusChrome Focus;
   public readonly VisualElement Content;
   public readonly AshfallIcon Icon;
   public readonly Label Label;
   readonly string baseCuts;
   bool lastEnabled = true, lastPrimary, lastActive, lastAmber;
   string lastIcon;

   public StationButton(Button button, string cuts = "6 0 6 0", float barLeft = 6f, float iconSize = 18f)
   {
    Button = button;
    baseCuts = cuts;
    button.AddToClassList("bench-btn");

    Frame = new CutFrame
    {
     Cuts = cuts,
     LineWeight = AshfallTokens.Line.Regular,
     Tone = "cyan-dim",
     Fill = "bg-cell",
     pickingMode = PickingMode.Ignore
    };
    Frame.AddToClassList("bench-btn-frame");
    button.Add(Frame);

    Content = new VisualElement { pickingMode = PickingMode.Ignore };
    Content.AddToClassList("bench-btn-content");
    button.Add(Content);

    Icon = new AshfallIcon("lock") { Tone = "cyan", LineWeight = AshfallTokens.Line.Regular, pickingMode = PickingMode.Ignore };
    Icon.AddToClassList("bench-btn-icon");
    Icon.style.width = iconSize;
    Icon.style.height = iconSize;
    Content.Add(Icon);

    Label = new Label(button.text ?? "") { pickingMode = PickingMode.Ignore };
    Label.AddToClassList("af-label");
    Label.AddToClassList("bench-btn-label");
    Content.Add(Label);

    Focus = new FocusChrome(button, false, barLeft, 8f, -3f, _ => ApplyVisualState());
   }

   public void Sync(string text, string activeIcon, bool enabled, bool primary = false, bool active = false, bool amber = false)
   {
    if (Label.text != (text ?? "")) Label.text = text ?? "";
    lastIcon = activeIcon;
    lastEnabled = enabled;
    lastPrimary = primary;
    lastActive = active;
    lastAmber = amber;
    ApplyVisualState();
   }

   void ApplyVisualState()
   {
    bool focused = Focus.Focused && lastEnabled;
    Button.EnableInClassList("bench-btn--disabled", !lastEnabled);
    Button.EnableInClassList("bench-btn--primary", lastPrimary && lastEnabled);
    Button.EnableInClassList("bench-btn--active", lastActive && lastEnabled);
    Button.EnableInClassList("bench-btn--amber", lastAmber && lastEnabled);

    if (!lastEnabled)
    {
     // RULES 3: 0.45 opacity, leading icon replaced by lock (16px) even when button normally has no icon.
     Icon.Icon = "lock";
     Icon.Tone = "white-dim";
     Icon.style.display = DisplayStyle.Flex;
     Frame.Tone = "cyan-dim";
     Frame.Fill = "bg-cell";
     Frame.LineWeight = AshfallTokens.Line.Hairline;
     return;
    }

    if (!string.IsNullOrEmpty(lastIcon))
    {
     Icon.Icon = lastIcon;
     Icon.Tone = focused ? "white" : lastAmber ? "amber-text" : lastPrimary ? "cyan-bright" : lastActive ? "cyan" : "white-dim";
     Icon.style.display = DisplayStyle.Flex;
    }
    else
    {
     Icon.style.display = DisplayStyle.None;
    }

    if (lastAmber)
    {
     Frame.Tone = focused ? "amber" : "amber-dim";
     Frame.Fill = focused ? "bg-raised" : "bg-cell";
     Frame.LineWeight = AshfallTokens.Line.Regular;
    }
    else if (lastPrimary)
    {
     Frame.Tone = "cyan";
     Frame.Fill = "cyan-faint/0.9";
     Frame.LineWeight = AshfallTokens.Line.Regular;
    }
    else if (lastActive)
    {
     Frame.Tone = "cyan";
     Frame.Fill = focused ? "bg-raised" : "cyan-faint/0.8";
     Frame.LineWeight = AshfallTokens.Line.Regular;
    }
    else
    {
     Frame.Tone = focused ? "cyan" : "cyan-dim";
     Frame.Fill = focused ? "bg-raised" : "bg-cell";
     Frame.LineWeight = AshfallTokens.Line.Regular;
    }
   }
  }
 }
}
