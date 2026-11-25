using System.Collections.Generic;
using UnityEngine;

namespace AthenHill
{
 /// Pictures the ocular HUD derives once, at run time, from the game's own art (review-2, 24 Nov 2026): the drawn weapon
 /// as a cyan line drawing traced from the item's own picture (concept 2 A12, hud-6), and the survey picture remapped
 /// into the palette with its edges as cyan lines (concept 1's survey disc, hud-13). Each result is cached by its source.
 /// The sources are imported compressed and unreadable, so their pixels are read back through a temporary render target.
 public static class OcularArt
 {
  static readonly Dictionary<Texture,Texture2D> outlines=new Dictionary<Texture,Texture2D>();
  static readonly Dictionary<Texture,Texture2D> surveys=new Dictionary<Texture,Texture2D>();

  /// The pixels of any texture (sRGB bytes) at width x height, or null when it cannot be read.
  public static Color32[] Read(Texture src,int width,int height)
  {
   if(!src||width<1||height<1)return null;
   RenderTexture rt=null;var previous=RenderTexture.active;
   try
   {
    rt=RenderTexture.GetTemporary(width,height,0,RenderTextureFormat.ARGB32,RenderTextureReadWrite.sRGB);
    Graphics.Blit(src,rt);
    RenderTexture.active=rt;
    var tex=new Texture2D(width,height,TextureFormat.RGBA32,false,false);
    tex.ReadPixels(new Rect(0,0,width,height),0,0,false);tex.Apply(false,false);
    var px=tex.GetPixels32();
    Destroy(tex);
    return px;
   }
   catch(System.Exception e){Debug.LogWarning("Ocular art: could not read "+src.name+": "+e.Message);return null;}
   finally{RenderTexture.active=previous;if(rt)RenderTexture.ReleaseTemporary(rt);}
  }
  static void Destroy(Object o){if(!o)return;if(Application.isPlaying)Object.Destroy(o);else Object.DestroyImmediate(o);}
  static Texture2D New(string name,int w,int h)=>new Texture2D(w,h,TextureFormat.RGBA32,false,false)
  {
   name=name,filterMode=FilterMode.Bilinear,wrapMode=TextureWrapMode.Clamp,hideFlags=HideFlags.DontSave
  };
  static float Luma(Color32 c)=>(.2126f*c.r+.7152f*c.g+.0722f*c.b)/255f;

  // ------------------------------------------------------------------ the weapon line drawing
  /// Output height of the line drawing in texels (about twice the 50-unit block it is shown in, so the 1-texel lines
  /// land near one unit thick).
  public const int OutlineHeight=112,OutlineMaxWidth=360,OutlinePad=4;

  /// The item's picture traced as a line drawing: its silhouette's edge and its inner edges in cyan, a faint cyan body,
  /// a soft dark halo round the lines, cropped to the picture's own bounds. Null when the picture cannot be read.
  public static Texture2D WeaponOutline(Texture src)
  {
   if(!src)return null;
   var id=src;
   if(outlines.TryGetValue(id,out var cached)&&cached)return cached;
   int sw=Mathf.Clamp(src.width,1,1024),sh=Mathf.Clamp(src.height,1,1024);
   var px=Read(src,sw,sh);
   if(px==null)return null;
   // the picture's own bounds (its alpha), rows counted from the top (the read rows run bottom-up)
   int x0=sw,y0=sh,x1=-1,y1=-1;
   for(int r=0;r<sh;r++)for(int x=0;x<sw;x++)if(px[r*sw+x].a>24){int y=sh-1-r;if(x<x0)x0=x;if(x>x1)x1=x;if(y<y0)y0=y;if(y>y1)y1=y;}
   if(x1<x0||y1<y0)return null;
   int bw=x1-x0+1,bh=y1-y0+1;
   float s=Mathf.Min(1.6f,Mathf.Min((float)OutlineHeight/bh,(float)OutlineMaxWidth/bw));
   int w=Mathf.Max(8,Mathf.RoundToInt(bw*s))+OutlinePad*2,h=Mathf.Max(8,Mathf.RoundToInt(bh*s))+OutlinePad*2;
   var a=new float[w*h];var l=new float[w*h];
   for(int y=0;y<h;y++)for(int x=0;x<w;x++)
   {
    float u=x0+(x-OutlinePad+.5f)/s-.5f,v=y0+(y-OutlinePad+.5f)/s-.5f;
    Sample(px,sw,sh,u,v,out float aa,out float ll);
    a[y*w+x]=aa;l[y*w+x]=ll*aa;
   }
   var line=new float[w*h];
   for(int y=1;y<h-1;y++)for(int x=1;x<w-1;x++)
   {
    float ea=Mathf.Clamp01(Sobel(a,w,x,y)*.9f);
    float inner=a[y*w+x]>.5f?Mathf.Clamp01((Sobel(l,w,x,y)-.22f)*2.2f)*.75f:0;
    line[y*w+x]=Mathf.Max(ea,inner);
   }
   var outPx=new Color32[w*h];
   Color lineC=AshfallTokens.Palette.Cyan,fillC=AshfallTokens.Palette.CyanDim,haloC=AshfallTokens.Palette.Halo;
   for(int y=0;y<h;y++)for(int x=0;x<w;x++)
   {
    int i=y*w+x;
    // halo: the lines blurred over 2 texels
    float sum=0;int n=0;
    for(int dy=-2;dy<=2;dy++)for(int dx=-2;dx<=2;dx++){int xx=x+dx,yy=y+dy;if(xx<0||yy<0||xx>=w||yy>=h)continue;sum+=line[yy*w+xx];n++;}
    float halo=Mathf.Clamp01(sum/Mathf.Max(1,n)*2.4f)*.85f;
    float fill=a[i]*.14f,ln=line[i];
    // halo, then the body, then the line, each over the last
    Color c=haloC;float A=halo;
    c=Color.Lerp(c,fillC,A+fill>0?fill/(fill+A*(1-fill)):0);A=fill+A*(1-fill);
    float A2=ln+A*(1-ln);
    if(A2>0)c=(lineC*ln+c*A*(1-ln))/A2;
    c.a=A2;
    outPx[(h-1-y)*w+x]=c;   // texture rows run bottom-up
   }
   var t=New("Ocular weapon outline "+src.name,w,h);
   t.SetPixels32(outPx);t.Apply(false,true);
   outlines[id]=t;
   return t;
  }
  /// Bilinear sample of a top-down picture read bottom-up (Read returns rows bottom-up): alpha and luma.
  static void Sample(Color32[] px,int w,int h,float u,float v,out float a,out float l)
  {
   // v counts from the top of the picture; the pixel rows count from its bottom
   float fy=h-1-v;
   int xa=Mathf.FloorToInt(u),ya=Mathf.FloorToInt(fy);float tx=u-xa,ty=fy-ya;
   a=0;l=0;
   for(int j=0;j<2;j++)for(int k=0;k<2;k++)
   {
    int xx=xa+k,yy=ya+j;float wgt=(k==0?1-tx:tx)*(j==0?1-ty:ty);
    if(xx<0||yy<0||xx>=w||yy>=h||wgt<=0)continue;
    var c=px[yy*w+xx];a+=c.a/255f*wgt;l+=Luma(c)*wgt;
   }
  }
  static float Sobel(float[] f,int w,int x,int y)
  {
   float tl=f[(y-1)*w+x-1],t=f[(y-1)*w+x],tr=f[(y-1)*w+x+1];
   float ml=f[y*w+x-1],mr=f[y*w+x+1];
   float bl=f[(y+1)*w+x-1],b=f[(y+1)*w+x],br=f[(y+1)*w+x+1];
   float gx=(tr+2*mr+br)-(tl+2*ml+bl),gy=(bl+2*b+br)-(tl+2*t+tr);
   return Mathf.Sqrt(gx*gx+gy*gy)*.25f;
  }

  // ------------------------------------------------------------------ the survey picture in the palette
  /// The palette ramp's two ends: the dark teal floor of concept 1's disc and the kit's cyan-dim.
  public static readonly Color SurveyDark=new Color32(0x04,0x13,0x15,255);
  public const int SurveyMaxSize=2048;
  /// How far up the ramp toward cyan-dim the brightest ground goes (was 0.85).
  public const float SurveyRamp=.32f;

  /// Luminance remapped (stretched between its 4th and 96th percentiles) from SurveyDark to cyan-dim, with the
  /// strongest edges (the top tenth of the gradient) drawn as cyan lines: streets, walls and ridges.
  public static Texture2D SurveyPalette(Texture src)
  {
   if(!src)return null;
   var id=src;
   if(surveys.TryGetValue(id,out var cached)&&cached)return cached;
   int w=src.width,h=src.height;
   if(w>SurveyMaxSize||h>SurveyMaxSize){float k=(float)SurveyMaxSize/Mathf.Max(w,h);w=Mathf.Max(1,Mathf.RoundToInt(w*k));h=Mathf.Max(1,Mathf.RoundToInt(h*k));}
   var px=Read(src,w,h);
   if(px==null)return null;
   var lum=new float[w*h];var hist=new int[256];
   for(int i=0;i<lum.Length;i++){lum[i]=Luma(px[i]);hist[Mathf.Clamp((int)(lum[i]*255),0,255)]++;}
   float lo=Percentile(hist,lum.Length,.04f),hi=Mathf.Max(lo+.05f,Percentile(hist,lum.Length,.96f));
   var grad=new float[w*h];var gh=new int[256];
   for(int y=1;y<h-1;y++)for(int x=1;x<w-1;x++){float g=Mathf.Clamp01(Sobel(lum,w,x,y)*2f);grad[y*w+x]=g;gh[(int)(g*255)]++;}
   float g0=Percentile(gh,w*h,.88f),g1=Mathf.Max(g0+.02f,Percentile(gh,w*h,.975f));
   Color dark=SurveyDark,mid=AshfallTokens.Palette.CyanDim,lineC=AshfallTokens.Palette.Cyan;
   var outPx=new Color32[w*h];
   for(int i=0;i<outPx.Length;i++)
   {
    // near black with the ground's shape as a faint teal (a3-hud, verify-1 #6: the ramp to 0.85 of cyan-dim read as a
    // light opaque disc; concept 1's is near-black with cyan street lines)
    float t=Mathf.Clamp01((lum[i]-lo)/(hi-lo));t=Mathf.Pow(t,1.6f);
    var c=Color.Lerp(dark,mid,t*SurveyRamp);
    float e=Mathf.Clamp01((grad[i]-g0)/(g1-g0));e=e*e*(3-2*e)*.9f;
    c=Color.Lerp(c,lineC,e);c.a=1;
    outPx[i]=c;
   }
   var tex=New("Ocular survey "+src.name,w,h);
   tex.SetPixels32(outPx);tex.Apply(false,true);
   surveys[id]=tex;
   return tex;
  }
  static float Percentile(int[] hist,int total,float p)
  {
   int want=Mathf.RoundToInt(total*p),run=0;
   for(int i=0;i<hist.Length;i++){run+=hist[i];if(run>=want)return i/255f;}
   return 1;
  }
 }

 /// The scan card's picture of what is scanned (a3-hud, concept 2's portrait): stills made in the running game, one per
 /// colonist (by definition id) and one per droid kind (by display name), kept under Resources/Interface/ScanStills (how
 /// they were made: the README there). A target with no still keeps the card's icon. Pure keys; Load caches misses too.
 public static class OcularStills
 {
  public const string Folder="Interface/ScanStills/";
  static readonly Dictionary<string,Texture2D> cache=new Dictionary<string,Texture2D>();
  /// "npc_mira" for the definition id "npc_mira" (or "mira").
  public static string ColonistKey(string id)
  {
   if(string.IsNullOrEmpty(id))return null;
   var s=Slug(id);
   return s.StartsWith("npc_",System.StringComparison.Ordinal)?s:"npc_"+s;
  }
  public static string DroidKey(string name)=>string.IsNullOrEmpty(name)?null:"droid_"+Slug(name);
  /// Lower case letters and digits, every other run of characters one underscore ("Feral gunner droid" → feral_gunner_droid).
  public static string Slug(string s)
  {
   if(string.IsNullOrEmpty(s))return "";
   var sb=new System.Text.StringBuilder(s.Length);bool gap=false;
   foreach(char ch in s.ToLowerInvariant())
   {
    if(ch>='a'&&ch<='z'||ch>='0'&&ch<='9'){if(gap&&sb.Length>0)sb.Append('_');sb.Append(ch);gap=false;}
    else gap=true;
   }
   return sb.ToString();
  }
  /// The still for a key, or null (no key, or no file).
  public static Texture2D Load(string key)
  {
   if(string.IsNullOrEmpty(key))return null;
   if(cache.TryGetValue(key,out var t))return t;
   t=Resources.Load<Texture2D>(Folder+key);
   cache[key]=t;
   return t;
  }
 }
}
