using System;
using System.Collections.Generic;
using UnityEngine;
using UnityEngine.UIElements;

namespace AthenHill
{
 /// Shared presentation helpers for the Wave 1B trade family (merchant counter, loot, home locker, bunk).
 /// Follows art/ashfall_interface_20261124/boards/RULES.md (rules 1, 2.2, 3, 4, 7) and boards/trade/SPEC.md.
 /// Safe on detached VisualElement trees (Edit Mode tests): no panel, camera or document required.
 public static class TradeStationKit
 {
  public const string TradeModalClass="station-trade";
  public const string CounterModalClass="station-counter";
  public const string OverlayModalClass="station-overlay";
  public const string LootModalClass="station-loot";
  public const string LockerModalClass="station-locker";
  public const string RestModalClass="station-rest";
  public const string ShadeCounterClass="station-counter-shade";
  public const string ShadeOverlayClass="station-overlay-shade";
  public const string CloseHintClass="st-close-hint";

  static readonly string[] AllModalClasses=
  {
   TradeModalClass,CounterModalClass,OverlayModalClass,LootModalClass,LockerModalClass,RestModalClass
  };
  static readonly string[] AllShadeClasses={ShadeCounterClass,ShadeOverlayClass};

  static Texture2D counterShadeTex;

  /// Horizontal gradient behind the merchant counter (SPEC 4.2): dark left behind the display tapering over the trader
  /// on the right. Generated procedurally (RGBA32, bilinear, clamped) so no texture asset or .meta file is needed.
  public static Texture2D CounterShadeTexture()
  {
   if(counterShadeTex)return counterShadeTex;
   const int w=256,h=4;
   var tex=new Texture2D(w,h,TextureFormat.RGBA32,false,false)
   {
    name="Trade counter shade",filterMode=FilterMode.Bilinear,wrapMode=TextureWrapMode.Clamp,hideFlags=HideFlags.DontSave
   };
   var px=new Color32[w*h];
   // Linear-blending equivalent of board 0.62 on left (~0.82) to 0.12 on right (~0.24) in #020809.
   for(int x=0;x<w;x++)
   {
    float u=(x+.5f)/w;
    float t=Mathf.Clamp01((u-.54f)/.20f);
    t=t*t*(3-2*t);
    float a=Mathf.Lerp(.80f,.24f,t);
    byte alpha=(byte)Mathf.RoundToInt(a*255);
    var c=new Color32(2,8,9,alpha);
    for(int y=0;y<h;y++)px[y*w+x]=c;
   }
   tex.SetPixels32(px);tex.Apply(false,true);
   return counterShadeTex=tex;
  }

  /// Day/night tint for a soft dark falloff over the scene (stronger by day, softer at 20:30).
  public static Color SceneFalloffTint(float dayAlpha=.92f,float nightAlpha=.78f)
  {
   var clock=UnityEngine.Object.FindAnyObjectByType<CityTimeOfDay>();
   float sun=clock?Mathf.Clamp01(clock.SunVisibility):1f;
   return new Color(2/255f,8/255f,9/255f,Mathf.Lerp(nightAlpha,dayAlpha,sun));
  }

  /// Soft feathered dark backing behind an overlay column or hint row (RULES 7: no hard edge, >= 24px reach).
  public static VisualElement AddSceneFalloff(VisualElement host,float inset=44f,string name=null)
  {
   if(host==null)return null;
   var bg=new VisualElement{name=name,pickingMode=PickingMode.Ignore};
   bg.AddToClassList("st-falloff");
   bg.style.position=Position.Absolute;
   bg.style.left=-inset;bg.style.top=-inset;bg.style.right=-inset;bg.style.bottom=-inset;
   OcularTextures.ApplySoft(bg,SceneFalloffTint());
   host.Insert(0,bg);
   return bg;
  }

  public static void UpdateSceneFalloff(VisualElement bg,float dayAlpha=.92f,float nightAlpha=.78f)
  {
   if(bg==null)return;
   bg.style.unityBackgroundImageTintColor=SceneFalloffTint(dayAlpha,nightAlpha);
  }

  /// Marks an element and its subtree non-draggable inside HudWindowLayout (VERIFY-1 Q2 default: station screens stay held).
  public static void HoldStation(VisualElement e)
  {
   if(e==null)return;
   e.AddToClassList(HudWindowLayout.NoDragClass);
   e.AddToClassList(HudWindowLayout.CtrlClickClass);
  }

  /// Keeps keyboard focus inside a ScrollView with extra room (margin px) so negative-inset focus brackets (-3 px) are
  /// never clipped by the viewport edge (SPEC 2.1, RULES 4).
  public static void KeepFocusVisible(ScrollView scroll,float margin=5f)
  {
   if(scroll==null)return;
   scroll.RegisterCallback<FocusInEvent>(e=>
   {
    if(e.target is VisualElement target&&target!=scroll&&scroll.contentContainer.Contains(target))
    {
     scroll.schedule.Execute(()=>
     {
      if(target.panel==null||!scroll.contentContainer.Contains(target))return;
      scroll.ScrollTo(target);
      if(margin<=0)return;
      var vp=scroll.contentViewport.worldBound;
      var tb=target.worldBound;
      if(float.IsNaN(vp.height)||float.IsNaN(tb.height)||vp.height<=0)return;
      float dy=0;
      if(tb.yMin<vp.yMin+margin)dy=tb.yMin-(vp.yMin+margin);
      else if(tb.yMax>vp.yMax-margin)dy=tb.yMax-(vp.yMax-margin);
      if(Mathf.Abs(dy)>.5f)
      {
       float max=Mathf.Max(0,scroll.verticalScroller.highValue);
       scroll.scrollOffset=new Vector2(scroll.scrollOffset.x,Mathf.Clamp(scroll.scrollOffset.y+dy,0,max));
      }
     });
    }
   });
  }

  /// Attaches station-trade CSS classes on #modal / #shade, holds modal translation at zero while one of our four states
  /// is active, styles #close as a RULES 1.1/2.2 hint, and cleanly restores everything on leaving these states.
  public sealed class ModalHost
  {
   readonly GameSession session;
   readonly VisualElement modal,shade,modalHeading;
   readonly Button closeButton;
   VisualElement closeHintBox,closeTargetHost;
   Bracket closeBracket;
   bool active,heldTranslate;
   Translate savedTranslate;
   CityState boundState;

   public VisualElement Modal=>modal;
   public VisualElement Shade=>shade;
   public Button CloseButton=>closeButton;

   public ModalHost(VisualElement anyInsideModal,GameSession session)
   {
    this.session=session;
    modal=FindAncestor(anyInsideModal,"modal");
    shade=FindAncestor(anyInsideModal,"shade");
    modalHeading=modal?.Q(className:"modal-heading");
    closeButton=modal?.Q<Button>("close");
    if(modal!=null)AshfallKit.Attach(modal);
    else if(anyInsideModal!=null)AshfallKit.Attach(anyInsideModal);
    if(session!=null)
    {
     session.Changed+=OnSessionChanged;
     anyInsideModal?.RegisterCallback<DetachFromPanelEvent>(_=>Restore());
    }
   }

   void OnSessionChanged()
   {
    if(session==null)return;
    var s=session.State;
    if(s!=CityState.Shop&&s!=CityState.Loot&&s!=CityState.Stash&&s!=CityState.Rest)
     Restore();
    else if(active&&s!=boundState)
     Restore();
   }

   public void Activate(CityState state,VisualElement closeHost=null,bool overScene=false)
   {
    if(modal==null)return;
    boundState=state;
    active=true;
    foreach(var c in AllModalClasses)modal.RemoveFromClassList(c);
    modal.AddToClassList(TradeModalClass);
    if(state==CityState.Shop)modal.AddToClassList(CounterModalClass);
    else
    {
     modal.AddToClassList(OverlayModalClass);
     if(state==CityState.Loot)modal.AddToClassList(LootModalClass);
     else if(state==CityState.Stash)modal.AddToClassList(LockerModalClass);
     else if(state==CityState.Rest)modal.AddToClassList(RestModalClass);
    }

    if(shade!=null)
    {
     foreach(var c in AllShadeClasses)shade.RemoveFromClassList(c);
     if(state==CityState.Shop)
     {
      shade.AddToClassList(ShadeCounterClass);
      shade.style.backgroundImage=new StyleBackground(CounterShadeTexture());
     }
     else
     {
      shade.AddToClassList(ShadeOverlayClass);
      shade.style.backgroundImage=StyleKeyword.Null;
     }
    }

    // Hold station screen in place (VERIFY-1 Q2 default; CityHud will also hold via windowLayout once integrated).
    if(!heldTranslate)
    {
     savedTranslate=modal.style.translate.keyword==StyleKeyword.Undefined?modal.style.translate.value:new Translate(0,0,0);
     heldTranslate=true;
    }
    modal.style.translate=new Translate(0,0,0);

    StyleCloseHint(closeHost,overScene);
   }

   void StyleCloseHint(VisualElement targetHost,bool overScene)
   {
    if(closeButton==null)return;
    EnsureCloseHintVisuals();
    closeButton.AddToClassList(CloseHintClass);
    closeButton.EnableInClassList("st-close-over",overScene);
    if(closeHintBox!=null)closeHintBox.style.display=DisplayStyle.Flex;
    if(closeBracket!=null)closeBracket.Halo=overScene;
    // Reparent #close into bottom hint row for overlays (Loot/Stash/Rest) where Esc Close is the last hint;
    // for Shop, #close stays in .modal-heading (positioned at top-right of the counter head) so GameplayV2FixesTests
    // still sees merchant-tab-buy/sell as the first two buttons in #shop-panel!
    if(targetHost!=null)
    {
     closeTargetHost=targetHost;
     if(closeButton.parent!=targetHost)
     {
      closeButton.RemoveFromHierarchy();
      targetHost.Add(closeButton);
     }
    }
    else if(modalHeading!=null&&closeButton.parent!=modalHeading)
    {
     closeTargetHost=null;
     closeButton.RemoveFromHierarchy();
     modalHeading.Add(closeButton);
    }
   }

   void EnsureCloseHintVisuals()
   {
    if(closeButton==null)return;
    closeHintBox=closeButton.Q("st-close-hint-inner");
    if(closeHintBox!=null)
    {
     closeBracket=closeButton.Q<Bracket>("st-close-bracket");
     return;
    }
    closeHintBox=new VisualElement{name="st-close-hint-inner",pickingMode=PickingMode.Ignore};
    closeHintBox.AddToClassList("st-close-hint-inner");
    var cap=new KeyCap("Esc"){Halo=true};cap.AddToClassList("st-keycap");
    var word=new Label("Close"){pickingMode=PickingMode.Ignore};word.AddToClassList("st-hint-word");
    closeHintBox.Add(cap);closeHintBox.Add(word);
    closeButton.Add(closeHintBox);

    closeBracket=new Bracket{name="st-close-bracket",Length=6,LineWeight=1.5f,Tone="cyan-bright",Inset=0};
    closeBracket.AddToClassList("st-focus-bracket");
    closeButton.Add(closeBracket);

    closeButton.RegisterCallback<FocusInEvent>(_=>
    {
     if(!closeButton.ClassListContains(CloseHintClass))return;
     closeButton.AddToClassList("st-focused");
     closeBracket.PlayLock();
    });
    closeButton.RegisterCallback<FocusOutEvent>(_=>closeButton.RemoveFromClassList("st-focused"));
    closeButton.RegisterCallback<PointerEnterEvent>(_=>{if(closeButton.ClassListContains(CloseHintClass))closeButton.AddToClassList("st-hovered");});
    closeButton.RegisterCallback<PointerLeaveEvent>(_=>closeButton.RemoveFromClassList("st-hovered"));
   }

   public void Restore()
   {
    if(!active)return;
    active=false;
    if(modal!=null)
    {
     foreach(var c in AllModalClasses)modal.RemoveFromClassList(c);
     if(heldTranslate)
     {
      modal.style.translate=savedTranslate;
      heldTranslate=false;
     }
    }
    if(shade!=null)
    {
     foreach(var c in AllShadeClasses)shade.RemoveFromClassList(c);
     shade.style.backgroundImage=StyleKeyword.Null;
    }
    if(closeButton!=null)
    {
     closeButton.RemoveFromClassList(CloseHintClass);
     closeButton.RemoveFromClassList("st-close-over");
     closeButton.RemoveFromClassList("st-focused");
     closeButton.RemoveFromClassList("st-hovered");
     if(closeHintBox!=null)closeHintBox.style.display=DisplayStyle.None;
     if(closeTargetHost!=null&&modalHeading!=null&&closeButton.parent!=modalHeading)
     {
      closeButton.RemoveFromHierarchy();
      modalHeading.Add(closeButton);
     }
     closeTargetHost=null;
    }
   }

   static VisualElement FindAncestor(VisualElement start,string name)
   {
    for(var e=start;e!=null;e=e.parent)if(e.name==name)return e;
    return null;
   }
  }

  /// Station button implementing RULES 2.2 (2.5 px cyan-bright bar + Bracket inset -3 + bg-raised band) and
  /// RULES 3 (0.45 opacity + lock icon + KeyCap removed when disabled). Keeps Button.text intact for tests/tools.
  public sealed class StationButton
  {
   public readonly Button Button;
   readonly CutFrame frame;
   readonly VisualElement bar;
   readonly Bracket bracket;
   readonly KeyCap keyCap;
   readonly AshfallIcon icon;
   readonly Label label;
   readonly bool choiceStyle;
   bool primary,hovered,focused,enabled=true,keepIconWhenDisabled;
   string activeIcon;
   IVisualElementScheduledItem refuseFlash;

   public StationButton(Button button,string keyText=null,string leadingIcon=null,bool primary=false,bool shortBar=false,bool choiceStyle=false,bool halo=false)
   {
    Button=button;
    this.primary=primary;
    this.activeIcon=leadingIcon;
    this.choiceStyle=choiceStyle;
    button.AddToClassList("st-btn");
    if(choiceStyle)button.AddToClassList("st-choice");
    if(shortBar)button.AddToClassList("st-btn-short");
    button.EnableInClassList("st-btn-primary",primary);

    frame=new CutFrame{Cut=6,LineWeight=1.5f,Fill=IdleFill(),Tone=IdleTone(),Halo=halo};
    frame.AddToClassList("st-fill");
    button.Add(frame);

    bar=new VisualElement{pickingMode=PickingMode.Ignore};
    bar.AddToClassList("st-focus-bar");
    if(shortBar)bar.AddToClassList("st-focus-bar-short");
    button.Add(bar);

    bracket=new Bracket{Length=8,LineWeight=1,Tone="cyan",Inset=-3,Halo=halo};
    bracket.AddToClassList("st-focus-bracket");
    button.Add(bracket);

    if(!string.IsNullOrEmpty(keyText))
    {
     keyCap=new KeyCap(keyText){Halo=true};
     keyCap.AddToClassList("st-keycap");
     keyCap.AddToClassList("st-btn-key");
     button.Add(keyCap);
    }

    icon=new AshfallIcon(string.IsNullOrEmpty(leadingIcon)?"lock":leadingIcon){Tone="cyan",Halo=halo};
    icon.AddToClassList(choiceStyle?"st-choice-icon":"st-btn-icon");
    button.Add(icon);

    label=new Label(button.text??""){pickingMode=PickingMode.Ignore};
    label.AddToClassList("af-label");
    label.AddToClassList("st-btn-label");
    button.Add(label);

    button.RegisterCallback<FocusInEvent>(_=>{focused=true;button.AddToClassList("st-focused");bracket.PlayLock();SyncVisuals();});
    button.RegisterCallback<FocusOutEvent>(_=>{focused=false;button.RemoveFromClassList("st-focused");SyncVisuals();});
    button.RegisterCallback<PointerEnterEvent>(_=>{hovered=true;button.AddToClassList("st-hovered");SyncVisuals();});
    button.RegisterCallback<PointerLeaveEvent>(_=>{hovered=false;button.RemoveFromClassList("st-hovered");SyncVisuals();});
    SyncVisuals();
   }

   public void SetText(string rawButtonText,string displayText=null)
   {
    Button.text=rawButtonText??"";
    label.text=displayText??rawButtonText??"";
   }

   public void SyncTextFromButton(string stripSuffix=null)
   {
    string t=Button.text??"";
    if(!string.IsNullOrEmpty(stripSuffix)&&t.EndsWith(stripSuffix,StringComparison.Ordinal))
     label.text=t.Substring(0,t.Length-stripSuffix.Length);
    else label.text=t;
   }

   public void SetState(bool isEnabled,bool? isPrimary=null,string leadingIcon=null,bool keepIconDisabled=false)
   {
    enabled=isEnabled;
    if(isPrimary.HasValue)primary=isPrimary.Value;
    if(leadingIcon!=null)activeIcon=leadingIcon;
    keepIconWhenDisabled=keepIconDisabled;
    Button.SetEnabled(enabled);
    Button.EnableInClassList("st-btn-primary",primary&&enabled);
    Button.EnableInClassList("st-btn-disabled",!enabled);
    if(!enabled){focused=false;hovered=false;Button.RemoveFromClassList("st-focused");Button.RemoveFromClassList("st-hovered");}
    SyncVisuals();
   }

   public void FlashRefused()
   {
    frame.Tone="amber";
    refuseFlash?.Pause();
    if(Button.panel!=null)
     refuseFlash=Button.schedule.Execute(SyncVisuals).StartingIn(60);
    else SyncVisuals();
   }

   string IdleFill()=>primary&&enabled?"cyan-dim/0.55":choiceStyle?"bg-cell":"bg-raised";
   string IdleTone()=>primary&&enabled?"cyan":"cyan-dim";

   void SyncVisuals()
   {
    if(!enabled)
    {
     frame.Tone="cyan-dim";
     frame.Fill=choiceStyle?"bg-cell":"bg-raised";
     if(keyCap!=null)keyCap.style.display=DisplayStyle.None;
     if(keepIconWhenDisabled&&!string.IsNullOrEmpty(activeIcon))
     {
      icon.Icon=activeIcon;icon.Tone="mint";icon.style.display=DisplayStyle.Flex;
     }
     else
     {
      icon.Icon="lock";icon.Tone="white-dim";icon.style.display=DisplayStyle.Flex;
     }
     return;
    }

    if(keyCap!=null)keyCap.style.display=DisplayStyle.Flex;
    if(!string.IsNullOrEmpty(activeIcon))
    {
     icon.Icon=activeIcon;
     icon.Tone=primary?"cyan-bright":"cyan";
     icon.style.display=DisplayStyle.Flex;
    }
    else icon.style.display=DisplayStyle.None;

    if(focused)
    {
     frame.Tone="cyan";
     frame.Fill=primary?"cyan-dim/0.55":"bg-raised";
    }
    else if(hovered)
    {
     frame.Tone="cyan";
     frame.Fill=primary?"cyan-dim/0.55":"bg-raised";
    }
    else
    {
     frame.Tone=IdleTone();
     frame.Fill=IdleFill();
    }
   }
  }

  /// RULES 2.2 tab/chip/search focus bracket (6px, 1.5px cyan-bright on border box).
  public static Bracket AttachFocusBracket(VisualElement target,float length=6f,float lineWeight=1.5f,string tone="cyan-bright",float inset=0f,bool halo=false)
  {
   var brk=new Bracket{Length=length,LineWeight=lineWeight,Tone=tone,Inset=inset,Halo=halo};
   brk.AddToClassList("st-focus-bracket");
   target.Add(brk);
   target.RegisterCallback<FocusInEvent>(_=>{target.AddToClassList("st-focused");brk.PlayLock();});
   target.RegisterCallback<FocusOutEvent>(_=>target.RemoveFromClassList("st-focused"));
   target.RegisterCallback<PointerEnterEvent>(_=>target.AddToClassList("st-hovered"));
   target.RegisterCallback<PointerLeaveEvent>(_=>target.RemoveFromClassList("st-hovered"));
   return brk;
  }

  /// Shared pack readout bar matching Anchor inventory & SPEC §3:
  /// [FIELD PACK]  n / m SLOTS   [back-pack] p / s kg  [LineMeter]   [carry] c / k kg [OVER]
  public sealed class PackReadout
  {
   public readonly VisualElement Root;
   readonly Label title,slots,packWeight,carryWeight;
   readonly LineMeter meter;
   readonly AshfallIcon packIcon,carryIcon;

   public PackReadout(bool showTitle=true,bool overScene=false)
   {
    Root=new VisualElement{pickingMode=PickingMode.Ignore};
    Root.AddToClassList("st-pack");
    if(overScene)Root.AddToClassList("st-over");

    if(showTitle)
    {
     title=new Label("FIELD PACK"){pickingMode=PickingMode.Ignore};
     title.AddToClassList("af-label");title.AddToClassList("st-pack-title");
     Root.Add(title);
    }

    slots=new Label("0 / 0 SLOTS"){pickingMode=PickingMode.Ignore};
    slots.AddToClassList("af-label");slots.AddToClassList("st-pack-val");
    Root.Add(slots);

    packIcon=new AshfallIcon("back-pack"){Tone="cyan",Halo=overScene};
    packIcon.AddToClassList("af-icon--s");packIcon.AddToClassList("st-pack-icon");
    Root.Add(packIcon);

    packWeight=new Label("0.0 / 0 kg"){pickingMode=PickingMode.Ignore};
    packWeight.AddToClassList("af-count");packWeight.AddToClassList("st-pack-val");
    Root.Add(packWeight);

    meter=new LineMeter{Thickness=4,Tick=true,WarnHigh=true,Low=.9f,Critical=1f,LowTone="amber",CriticalTone="amber",Animate=false,Halo=overScene};
    meter.AddToClassList("st-pack-meter");
    Root.Add(meter);

    carryIcon=new AshfallIcon("carry"){Tone="cyan",Halo=overScene};
    carryIcon.AddToClassList("af-icon--s");carryIcon.AddToClassList("st-pack-icon");
    Root.Add(carryIcon);

    carryWeight=new Label("0.0 / 0 kg"){pickingMode=PickingMode.Ignore};
    carryWeight.AddToClassList("af-count");carryWeight.AddToClassList("st-pack-val");carryWeight.AddToClassList("st-pack-carry");
    Root.Add(carryWeight);
   }

   public void Update(GameSession session)
   {
    var c=session?.Character;
    var shop=session?.Shop;
    if(c==null)
    {
     float w=shop!=null?shop.PackWeightKg:0;
     slots.text="PACK";
     slots.EnableInClassList("st-over-limit",false);
     packWeight.text=$"{w:0.0} kg";
     packWeight.EnableInClassList("st-over-limit",false);
     meter.style.display=DisplayStyle.None;
     carryIcon.style.display=DisplayStyle.None;
     carryWeight.style.display=DisplayStyle.None;
     return;
    }

    int used=c.PackSlotsUsed,cap=c.PackSlotCapacity;
    bool slotsOver=cap>0&&used>cap;
    slots.text=slotsOver?$"{used} / {cap} SLOTS OVER":$"{used} / {cap} SLOTS";
    slots.EnableInClassList("st-over-limit",slotsOver);

    float pw=shop!=null?shop.PackWeightKg:0f;
    float sc=c.StorageCapacity;
    bool packOver=sc>0&&pw>sc+.05f;
    packWeight.text=packOver?$"{pw:0.0} / {sc:0.#} kg OVER":$"{pw:0.0} / {sc:0.#} kg";
    packWeight.EnableInClassList("st-over-limit",packOver);

    meter.style.display=DisplayStyle.Flex;
    meter.Value=sc>0?Mathf.Clamp01(pw/sc):0f;

    float cw=c.CarriedWeightKg;
    float cc=c.CarryCapacityKg;
    bool carryOver=cc>0&&cw>cc+.05f;
    carryIcon.style.display=DisplayStyle.Flex;
    carryWeight.style.display=DisplayStyle.Flex;
    carryWeight.text=carryOver?$"{cw:0.0} / {cc:0.#} kg OVER":$"{cw:0.0} / {cc:0.#} kg";
    carryWeight.EnableInClassList("st-over-limit",carryOver);
   }
  }

  /// RULES 3 notice / refusal line: warning 16 amber + amber-text for refusals; info 16 cyan + white for info.
  public sealed class NoticeLine
  {
   public readonly VisualElement Root;
   readonly AshfallIcon icon;
   readonly Label text;

   public NoticeLine(string name=null,bool halo=false)
   {
    Root=new VisualElement{name=name,pickingMode=PickingMode.Ignore};
    Root.AddToClassList("st-notice");
    icon=new AshfallIcon("info"){Tone="cyan",Halo=halo};
    icon.AddToClassList("af-icon--s");icon.AddToClassList("st-notice-icon");
    text=new Label{pickingMode=PickingMode.Ignore};
    text.AddToClassList("af-wrap");text.AddToClassList("st-notice-text");
    Root.Add(icon);Root.Add(text);
    Root.style.display=DisplayStyle.None;
   }

   public void Update(string message,bool? forceRefused=null)
   {
    if(string.IsNullOrEmpty(message))
    {
     Root.style.display=DisplayStyle.None;
     text.text="";
     return;
    }
    bool refused=forceRefused??LooksRefused(message);
    Root.style.display=DisplayStyle.Flex;
    Root.EnableInClassList("st-notice-refused",refused);
    icon.Icon=refused?"warning":"info";
    icon.Tone=refused?"amber":"cyan";
    text.text=message;
   }

   public static bool LooksRefused(string s)
   {
    if(string.IsNullOrEmpty(s))return false;
    string l=s.ToLowerInvariant();
    return l.Contains("not enough")||l.Contains("cannot")||l.Contains("full")||l.Contains("locked")||
     l.Contains("does not")||l.Contains("under attack")||l.Contains("no salvage")||l.Contains("nothing to store")||
     l.Contains("stays in the cache")||l.Contains("exceeds")||l.Contains("refused")||l.Contains("capacity");
   }
  }

  /// RULES 1.1 key hint row: 14px caps KeyCap white glyph, 16px Text-400 hint words, 8px cap-to-word, 24px between hints.
  public static VisualElement HintRow(bool overScene,params Action<VisualElement>[] hints)
  {
   var row=new VisualElement{pickingMode=PickingMode.Ignore};
   row.AddToClassList("st-hints");
   if(overScene)row.AddToClassList("st-over");
   for(int i=0;i<hints.Length;i++)
   {
    var h=new VisualElement{pickingMode=PickingMode.Ignore};
    h.AddToClassList("st-hint");
    if(i==0)h.AddToClassList("st-hint-first");
    hints[i]?.Invoke(h);
    row.Add(h);
   }
   return row;
  }

  public static void AddCap(VisualElement hint,string key,bool pair=false)
  {
   var c=new KeyCap(key){Halo=true};
   c.AddToClassList("st-keycap");
   if(pair)c.AddToClassList("st-keycap-pair");
   hint.Add(c);
  }

  public static void AddMouse(VisualElement hint,string iconName,bool overScene=false)
  {
   var ic=new AshfallIcon(iconName){Tone="white-dim",Halo=overScene};
   ic.AddToClassList("st-hint-mouse");
   hint.Add(ic);
  }

  public static void AddSep(VisualElement hint,string sep)
  {
   var l=new Label(sep){pickingMode=PickingMode.Ignore};
   l.AddToClassList("st-hint-sep");
   hint.Add(l);
  }

  public static void AddWord(VisualElement hint,string word)
  {
   var l=new Label(word){pickingMode=PickingMode.Ignore};
   l.AddToClassList("st-hint-word");
   hint.Add(l);
  }

  /// Decorative section rule for Lattice overlays (64px 2px cyan bar + 1px cyan-dim line).
  public static VisualElement OverlayRule()
  {
   var rule=new VisualElement{pickingMode=PickingMode.Ignore};
   rule.AddToClassList("st-ov-rule");
   var a=new VisualElement{pickingMode=PickingMode.Ignore};a.AddToClassList("st-ov-rule-a");
   var b=new VisualElement{pickingMode=PickingMode.Ignore};b.AddToClassList("st-ov-rule-b");
   rule.Add(a);rule.Add(b);
   return rule;
  }

  /// Projects a world object's renderer bounds into the overlay panel and draws a 28px cyan-bright Bracket
  /// + Elbow LeaderLine to the target point (Loot cache & Bunk, SPEC §5.2 & §7).
  public sealed class WorldBracketAnchor
  {
   public readonly VisualElement Layer;
   readonly Bracket bracket;
   readonly LeaderLine leader;
   readonly Vector3[] corners=new Vector3[8];

   public WorldBracketAnchor(VisualElement host)
   {
    Layer=new VisualElement{name="st-world-anchor",pickingMode=PickingMode.Ignore};
    Layer.AddToClassList("st-world-layer");
    bracket=new Bracket{Length=28,LineWeight=1.5f,Tone="cyan-bright",Halo=true};
    bracket.AddToClassList("st-world-bracket");
    leader=new LeaderLine{Route=LeaderRoute.Elbow,LineWeight=1,Tone="cyan",Dot=2.5f,DotTone="cyan-bright",StartDot=true,Halo=true};
    leader.AddToClassList("st-world-leader");
    Layer.Add(bracket);
    Layer.Add(leader);
    host.Insert(0,Layer);
    Hide();
   }

   public void Hide()
   {
    bracket.style.display=DisplayStyle.None;
    leader.style.display=DisplayStyle.None;
   }

   public void Place(Component target,float maxRightX,Vector2 leaderEnd,bool playLock)
   {
    if(!target||Layer.panel==null){Hide();return;}
    var cam=Camera.main;
    if(!cam){Hide();return;}

    var bounds=ComputeBounds(target);
    var mn=bounds.min;var mx=bounds.max;
    int k=0;
    for(int x=0;x<2;x++)for(int y=0;y<2;y++)for(int z=0;z<2;z++)
     corners[k++]=new Vector3(x==0?mn.x:mx.x,y==0?mn.y:mx.y,z==0?mn.z:mx.z);

    float x0=float.MaxValue,y0=float.MaxValue,x1=float.MinValue,y1=float.MinValue;
    int visible=0;
    foreach(var c in corners)
    {
     if(cam.WorldToViewportPoint(c).z<=.05f)continue;
     var p=RuntimePanelUtils.CameraTransformWorldToPanel(Layer.panel,c,cam);
     if(float.IsNaN(p.x)||float.IsNaN(p.y))continue;
     x0=Mathf.Min(x0,p.x);y0=Mathf.Min(y0,p.y);x1=Mathf.Max(x1,p.x);y1=Mathf.Max(y1,p.y);
     visible++;
    }
    if(visible<2){Hide();return;}

    float pad=16f;
    x0=Mathf.Clamp(x0-pad,32,maxRightX-80);
    x1=Mathf.Clamp(x1+pad,x0+64,maxRightX);
    float panelH=Layer.layout.height>10?Layer.layout.height:1080f;
    y0=Mathf.Clamp(y0-pad,48,panelH-120);
    y1=Mathf.Clamp(y1+pad,y0+64,panelH-48);

    bracket.style.display=DisplayStyle.Flex;
    bracket.style.left=x0;bracket.style.top=y0;
    bracket.style.width=x1-x0;bracket.style.height=y1-y0;
    bracket.style.right=StyleKeyword.Auto;bracket.style.bottom=StyleKeyword.Auto;
    if(playLock)bracket.PlayLock();

    leader.style.display=DisplayStyle.Flex;
    var start=new Vector2(x1,Mathf.Clamp(leaderEnd.y,y0,y1));
    leader.SetPoints(start,leaderEnd);
   }

   static Bounds ComputeBounds(Component target)
   {
    var renderers=target.GetComponentsInChildren<Renderer>(false);
    if(renderers!=null&&renderers.Length>0)
    {
     var b=renderers[0].bounds;
     for(int i=1;i<renderers.Length;i++)b.Encapsulate(renderers[i].bounds);
     return b;
    }
    var col=target.GetComponentInChildren<Collider>(false);
    if(col)return col.bounds;
    return new Bounds(target.transform.position+Vector3.up*.35f,new Vector3(.9f,.7f,.9f));
   }
  }

  /// Syncs icon classes on an art element (clears old icon classes except preserveClass, adds iconClass).
  public static void SetItemArt(VisualElement art,string iconClass,string preserveClass,string fallback="pack-icon")
  {
   if(art==null)return;
   var remove=new List<string>();
   foreach(var c in art.GetClasses())
    if(c!=preserveClass&&c!="st-art-pic"&&c!="details-icon"&&c!="inventory-tile-icon"&&c!="merchant-art"&&c!="merchant-row-icon")
     remove.Add(c);
   foreach(var c in remove)art.RemoveFromClassList(c);
   art.AddToClassList(string.IsNullOrEmpty(iconClass)?fallback:iconClass);
  }
 }
}
