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

  // ------------------------------------------------------------------ conversation & bark falloffs and reply band
  // Linear-light alpha compensation (KIT.md "Linear blending", design/tools/gen_tokens.py unity_alpha) against the
  // reference sunlit sand (#A88462), so UI Toolkit linear blending matches the HTML boards' sRGB luminance.
  static readonly Color32 RefSand=new Color32(168,132,98,255);
  static readonly Color32 HaloRgb=new Color32(2,8,9,255);
  static readonly Color32 RaisedRgb=new Color32(11,38,43,255);

  static float SrgbToLinear(float c)
  {
   c/=255f;
   return c<=.04045f?c/12.92f:Mathf.Pow((c+.055f)/1.055f,2.4f);
  }
  static float Lum(float r,float g,float b)=>0.2126f*SrgbToLinear(r)+0.7152f*SrgbToLinear(g)+0.0722f*SrgbToLinear(b);

  /// The alpha that, blended in linear light over reference sand, gives the same luminance as sRGB boardAlpha.
  public static float UnityAlpha(Color32 fg,float boardAlpha)
  {
   boardAlpha=Mathf.Clamp01(boardAlpha);
   if(boardAlpha<=0)return 0;
   if(boardAlpha>=1)return 1;
   float target=Lum(boardAlpha*fg.r+(1-boardAlpha)*RefSand.r,boardAlpha*fg.g+(1-boardAlpha)*RefSand.g,boardAlpha*fg.b+(1-boardAlpha)*RefSand.b);
   float yb=Lum(RefSand.r,RefSand.g,RefSand.b),yf=Lum(fg.r,fg.g,fg.b);
   if(Mathf.Abs(yb-yf)<1e-6f)return boardAlpha;
   return Mathf.Clamp((yb-target)/(yb-yf),boardAlpha,1f);
  }

  /// Elliptical falloff behind the conversation block (conversation SPEC 1.4, centre 50% x 52%): board sRGB alpha.
  public static float ConversationFalloffAlpha(float u,float v)
  {
   float dx=(u-.5f)*2f,dy=(v-.52f)*2f;
   float r=Mathf.Sqrt(dx*dx+dy*dy);
   if(r>=1f)return 0f;
   if(r<=.56f)return Mathf.Lerp(.72f,.66f,r/.56f);
   if(r<=.78f)return Mathf.Lerp(.66f,.50f,(r-.56f)/.22f);
   return Mathf.Lerp(.50f,0f,(r-.78f)/.22f);
  }

  /// Elliptical falloff behind the in-play bark caption (RULES 5, conversation SPEC 2.2): board sRGB alpha.
  public static float BarkFalloffAlpha(float u,float v)
  {
   float dx=(u-.5f)*2f,dy=(v-.5f)*2f;
   float r=Mathf.Sqrt(dx*dx+dy*dy);
   if(r>=1f)return 0f;
   if(r<=.50f)return Mathf.Lerp(.72f,.70f,r/.50f);
   if(r<=.72f)return Mathf.Lerp(.70f,.60f,(r-.50f)/.22f);
   return Mathf.Lerp(.60f,0f,(r-.72f)/.28f);
  }

  /// Horizontal focus/hover band behind a conversation reply row (conversation SPEC 1.4): board sRGB alpha.
  public static float ConversationBandAlpha(float u)
  {
   u=Mathf.Clamp01(u);
   if(u<=.62f)return Mathf.Lerp(.82f,.60f,u/.62f);
   return Mathf.Lerp(.60f,0f,(u-.62f)/.38f);
  }

  static Texture2D cvFalloff,barkFalloff,cvBand,compassMist;

  /// Soft edge-less elliptical mist behind the top compass tape (ARCHITECTURE 4.2: no rectangular plate by day).
  public static float CompassMistAlpha(float u,float v)
  {
   float dx=(u-.5f)*2f,dy=(v-.28f)*2f;
   float r=Mathf.Sqrt(dx*dx+dy*dy);
   float t=Mathf.Clamp01(1f-r);
   return t*t*(3f-2f*t)*.46f;
  }

  public static Texture2D CompassMistTexture()
  {
   if(compassMist)return compassMist;
   var t=New("Ocular compass mist");
   var px=new Color32[Size*Size];
   for(int y=0;y<Size;y++)
   for(int x=0;x<Size;x++)
   {
    float u=(x+.5f)/Size,v=1f-(y+.5f)/Size;
    float a=UnityAlpha(HaloRgb,CompassMistAlpha(u,v));
    px[y*Size+x]=new Color32(HaloRgb.r,HaloRgb.g,HaloRgb.b,(byte)Mathf.RoundToInt(a*255));
   }
   t.SetPixels32(px);t.Apply(false,true);
   return compassMist=t;
  }

  public static Texture2D ConversationFalloffTexture()
  {
   if(cvFalloff)return cvFalloff;
   var t=New("Conversation falloff");
   var px=new Color32[Size*Size];
   for(int y=0;y<Size;y++)
   for(int x=0;x<Size;x++)
   {
    float u=(x+.5f)/Size,v=1f-(y+.5f)/Size;
    float a=UnityAlpha(HaloRgb,ConversationFalloffAlpha(u,v));
    px[y*Size+x]=new Color32(HaloRgb.r,HaloRgb.g,HaloRgb.b,(byte)Mathf.RoundToInt(a*255));
   }
   t.SetPixels32(px);t.Apply(false,true);
   return cvFalloff=t;
  }

  public static Texture2D BarkFalloffTexture()
  {
   if(barkFalloff)return barkFalloff;
   var t=New("Bark falloff");
   var px=new Color32[Size*Size];
   for(int y=0;y<Size;y++)
   for(int x=0;x<Size;x++)
   {
    float u=(x+.5f)/Size,v=1f-(y+.5f)/Size;
    float a=UnityAlpha(HaloRgb,BarkFalloffAlpha(u,v));
    px[y*Size+x]=new Color32(HaloRgb.r,HaloRgb.g,HaloRgb.b,(byte)Mathf.RoundToInt(a*255));
   }
   t.SetPixels32(px);t.Apply(false,true);
   return barkFalloff=t;
  }

  public static Texture2D ConversationBandTexture()
  {
   if(cvBand)return cvBand;
   const int w=128,h=4;
   var t=new Texture2D(w,h,TextureFormat.RGBA32,false,false){name="Conversation reply band",filterMode=FilterMode.Bilinear,wrapMode=TextureWrapMode.Clamp,hideFlags=HideFlags.DontSave};
   var px=new Color32[w*h];
   for(int x=0;x<w;x++)
   {
    float u=(x+.5f)/w;
    float a=UnityAlpha(RaisedRgb,ConversationBandAlpha(u));
    var c=new Color32(RaisedRgb.r,RaisedRgb.g,RaisedRgb.b,(byte)Mathf.RoundToInt(a*255));
    for(int y=0;y<h;y++)px[y*w+x]=c;
   }
   t.SetPixels32(px);t.Apply(false,true);
   return cvBand=t;
  }

  /// Day/night opacity multiplier for the conversation falloff (day 0.72, night 0.50).
  public static float ConversationFalloffOpacity(float sunVisibility)=>Mathf.Lerp(.50f/.72f,1f,Mathf.Clamp01(sunVisibility));
  /// Day/night opacity multiplier for the bark falloff (day 0.72, night 0.46).
  public static float BarkFalloffOpacity(float sunVisibility)=>Mathf.Lerp(.46f/.72f,1f,Mathf.Clamp01(sunVisibility));
 }
}
