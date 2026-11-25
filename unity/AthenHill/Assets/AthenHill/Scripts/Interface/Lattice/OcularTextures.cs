using UnityEngine;
using UnityEngine.UIElements;

namespace AthenHill
{
 /// Small textures the ocular HUD generates at start and stretches (ARCHITECTURE 4.2: no plates; a soft dark falloff in
 /// the corners where readouts cluster, read as lens vignette). Made in code so there is no import setting to get wrong
 /// (no compression banding, no mip seams): RGBA32, bilinear, clamped, black with the falloff in alpha.
 public static class OcularTextures
 {
  public enum Corner{TopLeft,TopRight,BottomLeft,BottomRight}
  static Texture2D[] corners;
  static Texture2D edge;
  const int Size=128;

  /// The falloff for a corner: alpha 1 at the corner, easing to 0 along an elliptical radius (pure; tested).
  /// u, v are 0..1 across the texture measured from that corner.
  public static float CornerAlpha(float u,float v)
  {
   float d=Mathf.Sqrt(u*u+v*v);
   float t=Mathf.Clamp01(1-d);
   // smooth start and a long soft tail: no visible edge
   return t*t*(3-2*t)*Mathf.Lerp(.55f,1,t);
  }

  /// The side band (concept 2's lens darkening down the left and right edges, CONTENT-v2 H3): alpha 1 at the screen
  /// edge easing to 0 across the band (u from the edge), with a soft fade over the top and bottom tenth (v down the
  /// band) so it meets the corner falloff without a seam (pure).
  public static float SideAlpha(float u,float v)
  {
   float t=Mathf.Clamp01(1-u);t=t*t*(3-2*t);
   float ends=Mathf.Clamp01(Mathf.Min(v,1-v)/.1f);
   return t*Mathf.Lerp(.5f,1,ends);
  }
  static Texture2D[] sides;
  /// The left (or mirrored right) side band.
  public static Texture2D SideTexture(bool left)
  {
   sides??=new Texture2D[2];
   int i=left?0:1;
   if(sides[i])return sides[i];
   var t=New(left?"Ocular side left":"Ocular side right");
   var px=new Color32[Size*Size];
   for(int y=0;y<Size;y++)
   for(int x=0;x<Size;x++)
   {
    float fromLeft=(x+.5f)/Size;
    float u=left?fromLeft:1-fromLeft,v=1-(y+.5f)/Size;
    px[y*Size+x]=new Color32(0,0,0,(byte)Mathf.RoundToInt(SideAlpha(u,v)*255));
   }
   t.SetPixels32(px);t.Apply(false,true);
   return sides[i]=t;
  }

  /// The screen-edge warning texture: clear in the middle, rising to the edges (pure; tested).
  public static float EdgeAlpha(float u,float v)
  {
   float dx=Mathf.Abs(u-.5f)*2,dy=Mathf.Abs(v-.5f)*2;
   float d=Mathf.Max(Mathf.Pow(dx,6)+Mathf.Pow(dy,6),0);
   d=Mathf.Pow(d,1/6f);
   float t=Mathf.Clamp01((d-.62f)/.38f);
   return t*t*(3-2*t);
  }

  public static Texture2D CornerTexture(Corner c)
  {
   corners??=new Texture2D[4];
   int i=(int)c;
   if(corners[i])return corners[i];
   var t=New("Ocular corner "+c);
   var px=new Color32[Size*Size];
   for(int y=0;y<Size;y++)
   for(int x=0;x<Size;x++)
   {
    // texture rows run bottom-up; UI draws row Size-1 at the top
    float fromLeft=(x+.5f)/Size,fromTop=1-(y+.5f)/Size;
    float u=c==Corner.TopLeft||c==Corner.BottomLeft?fromLeft:1-fromLeft;
    float v=c==Corner.TopLeft||c==Corner.TopRight?fromTop:1-fromTop;
    px[y*Size+x]=new Color32(0,0,0,(byte)Mathf.RoundToInt(CornerAlpha(u,v)*255));
   }
   t.SetPixels32(px);t.Apply(false,true);
   return corners[i]=t;
  }

  public static Texture2D EdgeTexture()
  {
   if(edge)return edge;
   var t=New("Ocular edge");
   var px=new Color32[Size*Size];
   for(int y=0;y<Size;y++)
   for(int x=0;x<Size;x++)
    px[y*Size+x]=new Color32(255,255,255,(byte)Mathf.RoundToInt(EdgeAlpha((x+.5f)/Size,(y+.5f)/Size)*255));
   t.SetPixels32(px);t.Apply(false,true);
   return edge=t;
  }

  static Texture2D New(string name,int size=Size)=>new Texture2D(size,size,TextureFormat.RGBA32,false,false)
  {
   name=name,filterMode=FilterMode.Bilinear,wrapMode=TextureWrapMode.Clamp,hideFlags=HideFlags.DontSave
  };

  // ------------------------------------------------------------------ soft backings (review-2 hud-4, hud-5)
  /// The soft backing's texture size and its feather (texels). The texture is 9-sliced at SoftFeather on every side, so
  /// the feather keeps its width in panel units at any box size and the box has no hard edge.
  public const int SoftSize=48,SoftFeather=20;
  /// Alpha of the soft backing at a texel ex, ey texels in from the nearest vertical and horizontal edge (pure; tested):
  /// 1 inside the feather, easing to 0 at the edge, the corners rounded so they fade the same way.
  public static float SoftAlpha(float ex,float ey)
  {
   float qx=Mathf.Max(0,SoftFeather-ex),qy=Mathf.Max(0,SoftFeather-ey);
   float d=SoftFeather-Mathf.Sqrt(qx*qx+qy*qy);
   float t=Mathf.Clamp01(d/SoftFeather);
   return t*t*(3-2*t);
  }
  static Texture2D soft;
  /// White with the soft rectangle in alpha: tinted by the element (background tint), so one texture serves every
  /// backing and lozenge.
  public static Texture2D SoftTexture()
  {
   if(soft)return soft;
   var t=New("Ocular soft backing",SoftSize);
   var px=new Color32[SoftSize*SoftSize];
   for(int y=0;y<SoftSize;y++)
   for(int x=0;x<SoftSize;x++)
   {
    float ex=Mathf.Min(x+.5f,SoftSize-x-.5f),ey=Mathf.Min(y+.5f,SoftSize-y-.5f);
    px[y*SoftSize+x]=new Color32(255,255,255,(byte)Mathf.RoundToInt(SoftAlpha(ex,ey)*255));
   }
   t.SetPixels32(px);t.Apply(false,true);
   return soft=t;
  }
  /// Gives e the soft texture as its 9-sliced background, tinted (a feathered backing or a lozenge behind lettering). The
  /// element's class should carry "-unity-background-scale-mode: stretch-to-fill" (Ocular.uss .oc-soft).
  public static void ApplySoft(VisualElement e,Color tint)
  {
   if(e==null)return;
   e.AddToClassList("oc-soft");
   e.style.backgroundImage=new StyleBackground(SoftTexture());
   e.style.unitySliceLeft=SoftFeather;e.style.unitySliceRight=SoftFeather;e.style.unitySliceTop=SoftFeather;e.style.unitySliceBottom=SoftFeather;
   e.style.unityBackgroundImageTintColor=tint;
  }
  /// A feathered backing behind a HUD block: the first child, absolute, reaching inset units past the block on every
  /// side, tinted with the kit's panel backing (review-2 hud-4: at least 70 % darkening over 13:00 sand, no hard edge).
  public static VisualElement AddBacking(VisualElement block,float inset=16,string name=null)
  {
   if(block==null)return null;
   var b=new VisualElement{name=name,pickingMode=PickingMode.Ignore};
   b.AddToClassList("oc-backing");
   b.style.position=Position.Absolute;b.style.left=-inset;b.style.top=-inset;b.style.right=-inset;b.style.bottom=-inset;
   ApplySoft(b,AshfallTokens.Backing.Panel);
   block.Insert(0,b);
   return b;
  }
  /// The lozenge behind single lines of lettering over the scene (the prompt, nametags, the world mark's label): the
  /// kit's halo is clipped by the fonts' SDF padding, so over sand it does nothing (review-2 hud-5). Alpha by daylight.
  public static float LozengeAlpha(float sunVisibility)=>Mathf.Lerp(LozengeNight,LozengeDay,Mathf.Clamp01(sunVisibility));
  /// 0.86 by day (a3-hud task 5; was 0.72, which left the amber world-mark label at 2.4-2.7:1 against the brightest sand
  /// behind it: on lozenges as short as one line the 9-sliced feather never reaches full strength). 0.6 gave the prompt
  /// about 4:1 and looked faint beside the blocks' backings.
  public const float LozengeDay=.86f,LozengeNight=.40f;

  // ------------------------------------------------------------------ the screen-edge band (review-2 hud-24)
  /// The edge warning's band in panel units and its texture size: the tint keeps to the outer EdgeBand units (9-sliced at
  /// EdgeBand), never the middle of the frame.
  public const int EdgeBand=150,EdgeBandSize=EdgeBand*2+4;
  /// Alpha at d units in from one edge: 1 at the edge, falling steeply to 0 at EdgeBand (pure; tested).
  public static float EdgeBandAlpha(float d)
  {
   float t=Mathf.Clamp01(1-d/EdgeBand);
   return Mathf.Pow(t,2.2f);
  }
  static Texture2D edgeBand;
  public static Texture2D EdgeBandTexture()
  {
   if(edgeBand)return edgeBand;
   var t=New("Ocular edge band",EdgeBandSize);
   var px=new Color32[EdgeBandSize*EdgeBandSize];
   for(int y=0;y<EdgeBandSize;y++)
   for(int x=0;x<EdgeBandSize;x++)
   {
    float ex=Mathf.Min(x+.5f,EdgeBandSize-x-.5f),ey=Mathf.Min(y+.5f,EdgeBandSize-y-.5f);
    float a=1-(1-EdgeBandAlpha(ex))*(1-EdgeBandAlpha(ey));
    px[y*EdgeBandSize+x]=new Color32(255,255,255,(byte)Mathf.RoundToInt(a*255));
   }
   t.SetPixels32(px);t.Apply(false,true);
   return edgeBand=t;
  }
  /// The edge band as e's 9-sliced background (the hurt flash and the low-vitality and need edges).
  public static void ApplyEdgeBand(VisualElement e)
  {
   if(e==null)return;
   e.style.backgroundImage=new StyleBackground(EdgeBandTexture());
   e.style.unitySliceLeft=EdgeBand;e.style.unitySliceRight=EdgeBand;e.style.unitySliceTop=EdgeBand;e.style.unitySliceBottom=EdgeBand;
  }

  /// Corner falloff strength by daylight: SunVisibility 0..1 (the day clock) between the night and day opacities.
  public static float CornerOpacity(float sunVisibility,bool interior=false)
  {
   float a=Mathf.Lerp(AshfallTokens.Alpha.VignetteNight,AshfallTokens.Alpha.VignetteDay,Mathf.Clamp01(sunVisibility));
   return interior?a*.6f:a;
  }
 }
}
