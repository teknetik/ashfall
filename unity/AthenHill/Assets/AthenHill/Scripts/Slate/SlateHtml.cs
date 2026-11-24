using System;
using System.Collections.Generic;
using System.Net;
using System.Text;
namespace AthenHill
{
 /// One element or text run of a Field Slate page (crafting depth, 23 Nov 2026).
 public sealed class SlateNode
 {
  /// Lower-case tag; "#text" for a text run.
  public string tag="";
  public string text="";
  public readonly Dictionary<string,string> attrs=new Dictionary<string,string>(StringComparer.OrdinalIgnoreCase);
  public readonly List<SlateNode> children=new List<SlateNode>();
  public bool IsText=>tag=="#text";
  public string Attr(string name)=>attrs.TryGetValue(name,out var v)?v:"";
  /// All text under this node, whitespace collapsed.
  public string InnerText()
  {
   var sb=new StringBuilder();Collect(this,sb);
   return SlateHtml.Collapse(sb.ToString());
  }
  static void Collect(SlateNode n,StringBuilder sb)
  {
   if(n.IsText){sb.Append(n.text);return;}
   if(n.tag=="br")sb.Append(' ');
   foreach(var c in n.children)Collect(c,sb);
   if(SlateHtml.IsBlock(n.tag))sb.Append(' ');
  }
  public IEnumerable<SlateNode> Descendants()
  {
   foreach(var c in children){yield return c;foreach(var d in c.Descendants())yield return d;}
  }
 }

 /// A small, forgiving HTML parser for the Slate's archive pages: the subset the page generator writes (headings,
 /// paragraphs, lists, tables, links, images, b/i/em/strong/code, div/span/section with class names, br, hr). Unknown
 /// tags keep their children; script and style are dropped; entities are decoded. Pure C#, tested in Edit Mode.
 public static class SlateHtml
 {
  static readonly HashSet<string> Void=new HashSet<string>{"br","hr","img","meta","link","input"};
  static readonly HashSet<string> Blocks=new HashSet<string>{"html","body","main","article","section","div","p","h1","h2","h3","h4","ul","ol","li","table","thead","tbody","tr","td","th","header","footer","nav","aside","blockquote","pre","dl","dt","dd","figure","figcaption"};
  public static bool IsBlock(string tag)=>Blocks.Contains(tag);

  public static SlateNode Parse(string html)
  {
   var root=new SlateNode{tag="root"};
   var stack=new List<SlateNode>{root};
   if(string.IsNullOrEmpty(html))return root;
   int i=0,n=html.Length;
   while(i<n)
   {
    int lt=html.IndexOf('<',i);
    if(lt<0){AddText(stack,html.Substring(i));break;}
    if(lt>i)AddText(stack,html.Substring(i,lt-i));
    if(lt+3<n&&string.CompareOrdinal(html,lt,"<!--",0,4)==0){int end=html.IndexOf("-->",lt+4,StringComparison.Ordinal);i=end<0?n:end+3;continue;}
    int gt=FindTagEnd(html,lt+1);
    if(gt<0){AddText(stack,html.Substring(lt));break;}
    string inside=html.Substring(lt+1,gt-lt-1).Trim();
    i=gt+1;
    if(inside.Length==0||inside[0]=='!'||inside[0]=='?')continue;
    if(inside[0]=='/')
    {
     string name=inside.Substring(1).Trim().ToLowerInvariant();
     for(int k=stack.Count-1;k>0;k--)if(stack[k].tag==name){stack.RemoveRange(k,stack.Count-k);break;}
     continue;
    }
    bool selfClose=inside.EndsWith("/");if(selfClose)inside=inside.Substring(0,inside.Length-1).TrimEnd();
    var node=ParseTag(inside);
    if(node.tag=="script"||node.tag=="style")
    {
     int close=html.IndexOf("</"+node.tag,i,StringComparison.OrdinalIgnoreCase);
     if(close<0){i=n;continue;}int cgt=html.IndexOf('>',close);i=cgt<0?n:cgt+1;continue;
    }
    // implied closes: a new li/p/tr/td closes the open one of its kind
    if(node.tag=="li")CloseTo(stack,"li","ul","ol");
    else if(node.tag=="p")CloseTo(stack,"p","div","section","article","body","li","td","blockquote");
    else if(node.tag=="tr")CloseTo(stack,"tr","table","thead","tbody");
    else if(node.tag=="td"||node.tag=="th"){CloseTo(stack,"td","tr");CloseTo(stack,"th","tr");}
    stack[stack.Count-1].children.Add(node);
    if(!selfClose&&!Void.Contains(node.tag))stack.Add(node);
   }
   return root;
  }

  static int FindTagEnd(string html,int from)
  {
   char quote='\0';
   for(int k=from;k<html.Length;k++)
   {
    char c=html[k];
    if(quote!='\0'){if(c==quote)quote='\0';continue;}
    if(c=='"'||c=='\'')quote=c;else if(c=='>')return k;
   }
   return -1;
  }

  static void CloseTo(List<SlateNode> stack,string tag,params string[] stopAt)
  {
   for(int k=stack.Count-1;k>0;k--)
   {
    if(stack[k].tag==tag){stack.RemoveRange(k,stack.Count-k);return;}
    if(Array.IndexOf(stopAt,stack[k].tag)>=0)return;
   }
  }

  static void AddText(List<SlateNode> stack,string raw)
  {
   if(raw.Length==0)return;
   var parent=stack[stack.Count-1];
   string text=WebUtility.HtmlDecode(raw);
   if(parent.tag!="pre")text=Collapse(text,keepEdges:true);
   if(text.Length==0||(text==" "&&IsBlock(parent.tag)&&parent.children.Count==0))return;
   parent.children.Add(new SlateNode{tag="#text",text=text});
  }

  static SlateNode ParseTag(string inside)
  {
   int k=0;while(k<inside.Length&&!char.IsWhiteSpace(inside[k]))k++;
   var node=new SlateNode{tag=inside.Substring(0,k).ToLowerInvariant()};
   while(k<inside.Length)
   {
    while(k<inside.Length&&char.IsWhiteSpace(inside[k]))k++;
    int ns=k;while(k<inside.Length&&inside[k]!='='&&!char.IsWhiteSpace(inside[k]))k++;
    if(k==ns){k++;continue;}
    string name=inside.Substring(ns,k-ns).ToLowerInvariant();string value="";
    while(k<inside.Length&&char.IsWhiteSpace(inside[k]))k++;
    if(k<inside.Length&&inside[k]=='=')
    {
     k++;while(k<inside.Length&&char.IsWhiteSpace(inside[k]))k++;
     if(k<inside.Length&&(inside[k]=='"'||inside[k]=='\''))
     {
      char q=inside[k++];int vs=k;while(k<inside.Length&&inside[k]!=q)k++;
      value=inside.Substring(vs,k-vs);if(k<inside.Length)k++;
     }
     else{int vs=k;while(k<inside.Length&&!char.IsWhiteSpace(inside[k]))k++;value=inside.Substring(vs,k-vs);}
    }
    node.attrs[name]=WebUtility.HtmlDecode(value);
   }
   return node;
  }

  public static string Collapse(string s,bool keepEdges=false)
  {
   if(string.IsNullOrEmpty(s))return "";
   var sb=new StringBuilder(s.Length);bool space=false;
   foreach(char c in s){if(char.IsWhiteSpace(c)){space=true;continue;}if(space&&(sb.Length>0||keepEdges))sb.Append(' ');space=false;sb.Append(c);}
   if(space&&keepEdges)sb.Append(' ');
   return keepEdges?sb.ToString():sb.ToString().Trim();
  }

  /// The page title: <title>, else the first h1.
  public static string Title(SlateNode root)
  {
   foreach(var d in root.Descendants())if(d.tag=="title")return d.InnerText();
   foreach(var d in root.Descendants())if(d.tag=="h1")return d.InnerText();
   return "";
  }
  /// The page body to draw: <body> (or <main>) when present, else the whole tree.
  public static SlateNode Body(SlateNode root)
  {
   foreach(var d in root.Descendants())if(d.tag=="main")return d;
   foreach(var d in root.Descendants())if(d.tag=="body")return d;
   return root;
  }
 }
}
