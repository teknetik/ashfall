using UnityEngine;
using UnityEngine.UIElements;

namespace AthenHill
{
 /// Base of the design kit's drawn elements. Draws with Painter2D in generateVisualContent, into PaintRect (the content
 /// box by default; containers such as CutFrame use the border box, so their padding keeps children clear of the
 /// line); repaints only when a property, the size or the custom style changes.
 ///
 /// Colour: each element has a tone (a palette token name or a hex colour, AshfallColour). Without one set in UXML or
 /// code it takes --af-tone from USS (a colour), and without that its default token. --af-tone must be declared by a
 /// rule that matches the element itself (customStyle does not inherit): the .af-tone-* classes in Kit.uss do that for
 /// .af-drawn elements below them and on them. Elements are not pickable.
 /// PaintInto draws the same picture into any Painter2D (tests use a detached one).
 public abstract class AshfallDrawn : VisualElement
 {
  static readonly CustomStyleProperty<Color> ToneStyle=new CustomStyleProperty<Color>("--af-tone");

  Color? styleTone;
  string tone;
  Color toneColour;
  bool toneSet;

  protected AshfallDrawn(string className)
  {
   pickingMode=PickingMode.Ignore;
   AddToClassList("af-drawn");
   if(!string.IsNullOrEmpty(className))AddToClassList(className);
   generateVisualContent+=OnGenerate;
   RegisterCallback<CustomStyleResolvedEvent>(OnCustomStyle);
  }

  void OnGenerate(MeshGenerationContext ctx)
  {
   var r=PaintRect;
   if(!(r.width>=.5f&&r.height>=.5f))return;   // also false for NaN (no layout yet)
   Paint(ctx.painter2D,r);
  }

  void OnCustomStyle(CustomStyleResolvedEvent e)=>ApplyCustomStyle(e.customStyle);

  /// Read --af-tone from a resolved custom style (the CustomStyleResolvedEvent handler; tests call it directly).
  public void ApplyCustomStyle(ICustomStyle custom)
  {
   Color? next=custom!=null&&custom.TryGetValue(ToneStyle,out var c)?c:(Color?)null;
   if(next!=styleTone){styleTone=next;if(!toneSet)MarkDirtyRepaint();}
  }

  /// The rectangle generateVisualContent paints into, in the element's own space: the content box by default.
  public virtual Rect PaintRect=>contentRect;

  /// Draw this element's picture into p, in rectangle r of the element's space.
  public void PaintInto(Painter2D p,Rect r){if(r.width>0&&r.height>0)Paint(p,r);}

  /// The element's border box in its own space (for containers that draw round their padding).
  protected Rect BorderBox=>new Rect(Vector2.zero,layout.size);

  protected abstract void Paint(Painter2D p,Rect r);

  /// The default tone, when neither the tone attribute nor --af-tone is set.
  protected abstract Color DefaultTone{get;}

  /// The tone spec as set in UXML or code (null when unset).
  protected string ToneSpec
  {
   get=>tone;
   set
   {
    if(tone==value)return;
    tone=value;toneSet=AshfallColour.TryParse(value,out toneColour);
    if(!toneSet)AshfallColour.Warn(value,GetType().Name+" tone");
    MarkDirtyRepaint();
   }
  }

  /// The resolved tone: attribute, then --af-tone, then the default.
  public Color ToneColour=>toneSet?toneColour:styleTone??DefaultTone;

  /// Set a field and repaint if it changed.
  protected bool Change<T>(ref T field,T value)
  {
   if(System.Collections.Generic.EqualityComparer<T>.Default.Equals(field,value))return false;
   field=value;MarkDirtyRepaint();return true;
  }

  /// Set a secondary colour attribute (fill, track, marks) and repaint if it changed.
  protected void ChangeTone(ref AshfallTone field,string spec){if(field.Assign(spec))MarkDirtyRepaint();}
 }
}
