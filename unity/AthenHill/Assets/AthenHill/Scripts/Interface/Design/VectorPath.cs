using System;
using System.Collections.Generic;
using System.Globalization;
using UnityEngine;
using UnityEngine.UIElements;

namespace AthenHill
{
 /// SVG path data in the subset the vector kit uses (design/vector/README.md): absolute M, L, H, V, A, C, Q and Z,
 /// numbers separated by spaces or commas. Parsed once into a command list (elliptical arcs become cubic curves), then
 /// drawn with Painter2D at any size and offset, as a stroke or a fill, any number of times without parsing again.
 ///
 /// Strokes follow the kit's rules: mitre joins with limit 4, square caps (each open sub-path is extended by half the
 /// stroke width and drawn with butt caps, because Painter2D has no square cap). Malformed data throws FormatException
 /// from Parse; TryParse returns the reason instead.
 public sealed class VectorPath
 {
  public enum Command:byte{Move,Line,Cubic,Quad,Close}

  struct SubPath{public int first,end,point;public bool closed;public Vector2 start,startDir,last,endDir;}

  readonly Command[] commands;
  readonly Vector2[] points;     // Move, Line: 1 point; Cubic: 3; Quad: 2; Close: 0
  readonly SubPath[] subPaths;

  /// The path data it was parsed from.
  public string Source{get;}
  /// Bounds of the geometry (curves sampled), without any stroke width.
  public Rect Bounds{get;}
  public int CommandCount=>commands.Length;
  public Command GetCommand(int i)=>commands[i];
  public int SubPathCount=>subPaths.Length;
  public bool IsClosed(int subPath)=>subPaths[subPath].closed;

  VectorPath(string source,Command[] c,Vector2[] p)
  {
   Source=source;commands=c;points=p;
   subPaths=BuildSubPaths(c,p);
   Bounds=ComputeBounds();
  }

  public static VectorPath Parse(string d)
  {
   if(!TryParse(d,out var path,out var error))throw new FormatException(error);
   return path;
  }

  public static bool TryParse(string d,out VectorPath path,out string error)
  {
   path=null;
   if(string.IsNullOrWhiteSpace(d)){error="empty path data";return false;}
   var cmds=new List<Command>();var pts=new List<Vector2>();
   int i=0;char cmd='\0';bool have=false;
   Vector2 cur=Vector2.zero,subStart=Vector2.zero;
   var nums=new double[7];
   while(true)
   {
    SkipSeparators(d,ref i);
    if(i>=d.Length)break;
    char c=d[i];
    if(char.IsLetter(c)&&c!='e'&&c!='E')
    {
     if("MLHVACQZ".IndexOf(c)<0)
     {
      error=("mlhvacqzst".IndexOf(c)>=0?"relative or unsupported command '":"unknown command '")+c+"' at "+i;
      return false;
     }
     cmd=c;i++;
     if(cmd=='Z')
     {
      if(!have){error="Z before any M at "+(i-1);return false;}
      cmds.Add(Command.Close);cur=subStart;cmd='\0';
      continue;
     }
    }
    else if(cmd=='\0'){error="number without a command at "+i+" (path data must start with M; after Z a command is needed)";return false;}
    if(cmd!='M'&&!have){error="path data must start with M";return false;}
    int count=cmd=='M'||cmd=='L'?2:cmd=='H'||cmd=='V'?1:cmd=='C'?6:cmd=='Q'?4:7;
    for(int k=0;k<count;k++)
    {
     SkipSeparators(d,ref i);
     if(!ReadNumber(d,ref i,out nums[k])){error="expected "+count+" numbers after '"+cmd+"', found "+k+" at "+i;return false;}
    }
    switch(cmd)
    {
     case 'M':cur=subStart=V(nums[0],nums[1]);cmds.Add(Command.Move);pts.Add(cur);have=true;cmd='L';break;
     case 'L':cur=V(nums[0],nums[1]);cmds.Add(Command.Line);pts.Add(cur);break;
     case 'H':cur=new Vector2((float)nums[0],cur.y);cmds.Add(Command.Line);pts.Add(cur);break;
     case 'V':cur=new Vector2(cur.x,(float)nums[0]);cmds.Add(Command.Line);pts.Add(cur);break;
     case 'C':cmds.Add(Command.Cubic);pts.Add(V(nums[0],nums[1]));pts.Add(V(nums[2],nums[3]));cur=V(nums[4],nums[5]);pts.Add(cur);break;
     case 'Q':cmds.Add(Command.Quad);pts.Add(V(nums[0],nums[1]));cur=V(nums[2],nums[3]);pts.Add(cur);break;
     case 'A':
     {
      double fa=nums[3],fs=nums[4];
      if((fa!=0&&fa!=1)||(fs!=0&&fs!=1)){error="arc flags must be 0 or 1 at "+i;return false;}
      var end=V(nums[5],nums[6]);
      ArcToCubics(cmds,pts,cur,nums[0],nums[1],nums[2],fa==1,fs==1,end);
      cur=end;break;
     }
    }
   }
   if(cmds.Count==0){error="no commands";return false;}
   path=new VectorPath(d,cmds.ToArray(),pts.ToArray());
   error=null;return true;
  }

  static Vector2 V(double x,double y)=>new Vector2((float)x,(float)y);

  static void SkipSeparators(string d,ref int i){while(i<d.Length&&(char.IsWhiteSpace(d[i])||d[i]==','))i++;}

  static bool ReadNumber(string d,ref int i,out double value)
  {
   value=0;int s=i;
   if(i<d.Length&&(d[i]=='+'||d[i]=='-'))i++;
   int digits=0;
   while(i<d.Length&&char.IsDigit(d[i])){i++;digits++;}
   if(i<d.Length&&d[i]=='.'){i++;while(i<d.Length&&char.IsDigit(d[i])){i++;digits++;}}
   if(digits==0){i=s;return false;}
   if(i<d.Length&&(d[i]=='e'||d[i]=='E'))
   {
    int e=i;i++;
    if(i<d.Length&&(d[i]=='+'||d[i]=='-'))i++;
    int ed=0;while(i<d.Length&&char.IsDigit(d[i])){i++;ed++;}
    if(ed==0)i=e;
   }
   if(!double.TryParse(d.Substring(s,i-s),NumberStyles.Float,CultureInfo.InvariantCulture,out value)||double.IsNaN(value)||double.IsInfinity(value))
   {i=s;return false;}
   return true;
  }

  /// SVG elliptical arc (endpoint parameterisation, SVG 1.1 F.6.5) as cubic curves of at most 90 degrees each.
  static void ArcToCubics(List<Command> cmds,List<Vector2> pts,Vector2 p0,double rx,double ry,double rotDeg,bool large,bool sweep,Vector2 p1)
  {
   if(p0==p1)return;                                       // SVG: an arc to its own start draws nothing
   rx=Math.Abs(rx);ry=Math.Abs(ry);
   if(rx<1e-9||ry<1e-9){cmds.Add(Command.Line);pts.Add(p1);return;}
   double phi=rotDeg*Math.PI/180,cos=Math.Cos(phi),sin=Math.Sin(phi);
   double dx2=(p0.x-p1.x)/2.0,dy2=(p0.y-p1.y)/2.0;
   double x1=cos*dx2+sin*dy2,y1=-sin*dx2+cos*dy2;
   double lambda=x1*x1/(rx*rx)+y1*y1/(ry*ry);
   if(lambda>1){double s=Math.Sqrt(lambda);rx*=s;ry*=s;}
   double num=rx*rx*ry*ry-rx*rx*y1*y1-ry*ry*x1*x1,den=rx*rx*y1*y1+ry*ry*x1*x1;
   double coef=(large!=sweep?1:-1)*Math.Sqrt(Math.Max(0,den<=0?0:num/den));
   double cxp=coef*rx*y1/ry,cyp=-coef*ry*x1/rx;
   double cx=cos*cxp-sin*cyp+(p0.x+p1.x)/2.0,cy=sin*cxp+cos*cyp+(p0.y+p1.y)/2.0;
   double ux=(x1-cxp)/rx,uy=(y1-cyp)/ry,vx=(-x1-cxp)/rx,vy=(-y1-cyp)/ry;
   double theta=Math.Atan2(uy,ux);
   double delta=Math.Atan2(ux*vy-uy*vx,ux*vx+uy*vy);
   if(!sweep&&delta>0)delta-=2*Math.PI;else if(sweep&&delta<0)delta+=2*Math.PI;
   int n=Math.Max(1,(int)Math.Ceiling(Math.Abs(delta)/(Math.PI/2)-1e-9));
   double seg=delta/n,k=4.0/3.0*Math.Tan(seg/4);
   Vector2 Map(double u,double v)=>new Vector2((float)(cx+cos*rx*u-sin*ry*v),(float)(cy+sin*rx*u+cos*ry*v));
   for(int s=0;s<n;s++)
   {
    double a0=theta+seg*s,a1=a0+seg;
    double c0=Math.Cos(a0),s0=Math.Sin(a0),c1=Math.Cos(a1),s1=Math.Sin(a1);
    cmds.Add(Command.Cubic);
    pts.Add(Map(c0-k*s0,s0+k*c0));
    pts.Add(Map(c1+k*s1,s1-k*c1));
    pts.Add(s==n-1?p1:Map(c1,s1));
   }
  }

  static SubPath[] BuildSubPaths(Command[] c,Vector2[] p)
  {
   var list=new List<SubPath>();
   int pi=0;SubPath sp=default;bool open=false;Vector2 prev=Vector2.zero;
   void Finish(int end,bool closed)
   {
    if(!open)return;
    sp.end=end;sp.closed=closed;open=false;
    if(sp.startDir==Vector2.zero)return;                       // a lone M: nothing to draw
    list.Add(sp);
   }
   void Seg(Vector2 a,Vector2 b,Vector2 to)
   {
    // a: the first point after prev that differs from it (start tangent); b: the last control point before 'to' that
    // differs from it (end tangent).
    if(sp.startDir==Vector2.zero){var d=a-sp.start;if(d.sqrMagnitude<1e-12f)d=to-sp.start;if(d.sqrMagnitude>1e-12f)sp.startDir=d.normalized;}
    var e=to-b;if(e.sqrMagnitude<1e-12f)e=to-prev;if(e.sqrMagnitude>1e-12f)sp.endDir=e.normalized;
    sp.last=to;prev=to;
   }
   void Begin(int i,int point,Vector2 start){sp=new SubPath{first=i,point=point,start=start,last=start};open=true;}
   for(int i=0;i<c.Length;i++)
   {
    switch(c[i])
    {
     case Command.Move:Finish(i,false);Begin(i,pi,p[pi]);prev=p[pi];pi++;break;
     case Command.Line:if(!open)Begin(i,pi,prev);Seg(p[pi],prev,p[pi]);pi++;break;
     case Command.Cubic:if(!open)Begin(i,pi,prev);Seg(p[pi],p[pi+1],p[pi+2]);pi+=3;break;
     case Command.Quad:if(!open)Begin(i,pi,prev);Seg(p[pi],p[pi],p[pi+1]);pi+=2;break;
     case Command.Close:Finish(i+1,true);prev=sp.start;break;
    }
   }
   Finish(c.Length,false);
   return list.ToArray();
  }

  Rect ComputeBounds()
  {
   var pts=new List<Vector2>();Flatten(pts,null,16);
   if(pts.Count==0)return Rect.zero;
   Vector2 min=pts[0],max=pts[0];
   foreach(var q in pts){min=Vector2.Min(min,q);max=Vector2.Max(max,q);}
   return Rect.MinMaxRect(min.x,min.y,max.x,max.y);
  }

  /// The geometry as polylines: every vertex in order, curves sampled with steps segments each. starts (optional)
  /// receives the index in pts where each sub-path begins.
  public void Flatten(List<Vector2> pts,List<int> starts,int steps=16)
  {
   int pi=0;Vector2 cur=Vector2.zero,start=Vector2.zero;
   for(int i=0;i<commands.Length;i++)
   {
    switch(commands[i])
    {
     case Command.Move:cur=start=points[pi++];starts?.Add(pts.Count);pts.Add(cur);break;
     case Command.Line:cur=points[pi++];pts.Add(cur);break;
     case Command.Cubic:
     {
      Vector2 a=cur,b=points[pi],c=points[pi+1],d=points[pi+2];pi+=3;
      for(int s=1;s<=steps;s++){float t=(float)s/steps,u=1-t;pts.Add(u*u*u*a+3*u*u*t*b+3*u*t*t*c+t*t*t*d);}
      cur=d;break;
     }
     case Command.Quad:
     {
      Vector2 a=cur,b=points[pi],c=points[pi+1];pi+=2;
      for(int s=1;s<=steps;s++){float t=(float)s/steps,u=1-t;pts.Add(u*u*a+2*u*t*b+t*t*c);}
      cur=c;break;
     }
     case Command.Close:cur=start;pts.Add(start);break;
    }
   }
  }

  /// Add the path's sub-paths to the painter's current path, mapped by offset + point x scale. capExtension (in
  /// output pixels) lengthens both ends of every open sub-path along its end tangents (square caps). Does not begin,
  /// stroke or fill: the caller does.
  public void Emit(Painter2D p,Vector2 offset,float scale,float capExtension=0)
  {
   for(int s=0;s<subPaths.Length;s++)
   {
    var sp=subPaths[s];
    int pi=sp.point,i=sp.first;
    bool ext=capExtension>0&&!sp.closed;
    if(commands[i]==Command.Move){pi++;i++;}
    var first=offset+sp.start*scale;
    if(ext){p.MoveTo(first-sp.startDir*capExtension);p.LineTo(first);}
    else p.MoveTo(first);
    for(;i<sp.end;i++)
    {
     switch(commands[i])
     {
      case Command.Line:p.LineTo(offset+points[pi]*scale);pi++;break;
      case Command.Cubic:p.BezierCurveTo(offset+points[pi]*scale,offset+points[pi+1]*scale,offset+points[pi+2]*scale);pi+=3;break;
      case Command.Quad:p.QuadraticCurveTo(offset+points[pi]*scale,offset+points[pi+1]*scale);pi+=2;break;
      case Command.Close:p.ClosePath();break;
     }
    }
    if(ext)p.LineTo(offset+sp.last*scale+sp.endDir*capExtension);
   }
  }

  /// Stroke the path: width in output pixels, square caps, mitre joins (limit 4).
  public void Stroke(Painter2D p,Vector2 offset,float scale,float width,Color colour,bool squareCaps=true)
  {
   if(width<=0||colour.a<=0)return;
   AshfallDraw.StrokeStyle(p,width,colour);
   p.BeginPath();
   Emit(p,offset,scale,squareCaps?width*.5f:0);
   p.Stroke();
  }

  /// Fill the path (nonzero by default; the kit's solids with holes use OddEven).
  public void Fill(Painter2D p,Vector2 offset,float scale,Color colour,FillRule rule=FillRule.NonZero)
  {
   if(colour.a<=0)return;
   p.fillColor=colour;
   p.BeginPath();
   Emit(p,offset,scale);
   p.Fill(rule);
  }
 }
}
