#if UNITY_EDITOR
using System;
using System.Collections.Generic;
using UnityEngine;
using UnityEngine.Rendering;

namespace AthenHill.Editor
{
    /// <summary>
    /// Pure static-mesh derivation: no assets, scene assignments, colliders or input mutations.
    /// Adapted from WardAreaFour20261128.ClipMesh's sequential half-plane partition.
    /// Cut coordinates are world X/Z; the returned mesh remains in source-local space.
    /// </summary>
    public static class WardDistrictTerrain20261128
    {
        // World units. Exact half-plane signs partition the boundary without epsilon bands.
        const double MinimumEdgeLength = 1e-7;
        const double MinimumDoubleArea = 1e-10;
        const double DuplicateDistanceSquared = 1e-20;

        struct Vertex
        {
            public double x, y, z;
            public Vector3 normal;
            public Vector4 tangent;
            public Color color;
            public Vector4 u0, u1, u2, u3, u4, u5, u6, u7;

            public Vector3 Position => new Vector3((float)x, (float)y, (float)z);

            public Vector4 UV(int channel)
            {
                switch (channel)
                {
                    case 0: return u0; case 1: return u1; case 2: return u2; case 3: return u3;
                    case 4: return u4; case 5: return u5; case 6: return u6; default: return u7;
                }
            }

            public static Vertex Mix(Vertex a, Vertex b, double t)
            {
                if (t<=0) return a;
                if (t>=1) return b;
                // Keep all fields affine through successive cuts; no path-dependent normal
                // normalization, tangent regeneration, color clamping or UV projection.
                return new Vertex {
                    x = a.x + (b.x - a.x) * t,
                    y = a.y + (b.y - a.y) * t,
                    z = a.z + (b.z - a.z) * t,
                    normal = new Vector3(Value(a.normal.x,b.normal.x,t),Value(a.normal.y,b.normal.y,t),Value(a.normal.z,b.normal.z,t)),
                    tangent = Mix4(a.tangent,b.tangent,t),
                    color = new Color(Value(a.color.r,b.color.r,t),Value(a.color.g,b.color.g,t),Value(a.color.b,b.color.b,t),Value(a.color.a,b.color.a,t)),
                    u0 = Mix4(a.u0,b.u0,t), u1 = Mix4(a.u1,b.u1,t),
                    u2 = Mix4(a.u2,b.u2,t), u3 = Mix4(a.u3,b.u3,t),
                    u4 = Mix4(a.u4,b.u4,t), u5 = Mix4(a.u5,b.u5,t),
                    u6 = Mix4(a.u6,b.u6,t), u7 = Mix4(a.u7,b.u7,t)
                };
            }

            static float Value(float a,float b,double t) => (float)((double)a+((double)b-a)*t);
            static Vector4 Mix4(Vector4 a,Vector4 b,double t) => new Vector4(
                Value(a.x,b.x,t),Value(a.y,b.y,t),Value(a.z,b.z,t),Value(a.w,b.w,t));
        }

        struct Edge
        {
            public double x, z, nx, nz;
            public double Distance(Vertex v, Matrix4x4 m)
            {
                double wx = (double)m.m00*v.x + (double)m.m01*v.y + (double)m.m02*v.z + m.m03;
                double wz = (double)m.m20*v.x + (double)m.m21*v.y + (double)m.m22*v.z + m.m23;
                return (wx-x)*nx + (wz-z)*nz;
            }
        }

        sealed class Channels
        {
            public bool normals, tangents;
            public int colors;
            public readonly int[] uvDimensions = new int[8];
            public Vertex[] vertices;
            public int[][] triangles;
        }

        /// <summary>
        /// Returns only triangles/pieces outside a finite, simple convex world-X/Z polygon.
        /// Clockwise input and an optional repeated closing point are normalized on a copy.
        /// A boundary-coplanar face belongs to the inside, preventing duplicate vertical faces.
        /// Caller owns the returned transient Mesh and any asset/recovery/collider decisions.
        /// </summary>
        public static Mesh Outside(Mesh source, Transform transform, Vector2[] polygon)
        {
            return Derive(source, transform, MakeEdges(polygon), false);
        }

        /// <summary>Returns only pieces inside a finite positive-size world-X/Z rectangle.</summary>
        public static Mesh InsideRect(Mesh source, Transform transform, Rect rect)
        {
            if (!Finite(rect.x) || !Finite(rect.y) || !Finite(rect.width) || !Finite(rect.height) ||
                rect.width <= 0 || rect.height <= 0 || !Finite(rect.xMax) || !Finite(rect.yMax))
                throw new ArgumentException("Rectangle must be finite with positive width and height.", nameof(rect));
            var polygon = new[] {
                new Vector2(rect.xMin,rect.yMin), new Vector2(rect.xMax,rect.yMin),
                new Vector2(rect.xMax,rect.yMax), new Vector2(rect.xMin,rect.yMax)
            };
            return Derive(source, transform, MakeEdges(polygon), true);
        }

        static bool Finite(double n) => !double.IsNaN(n) && !double.IsInfinity(n);
        static bool Finite(Vector3 v) => Finite(v.x) && Finite(v.y) && Finite(v.z);
        static bool Finite(Vector4 v) => Finite(v.x) && Finite(v.y) && Finite(v.z) && Finite(v.w);
        static double Cross(Vector2 a, Vector2 b, Vector2 c) =>
            ((double)b.x-a.x)*((double)c.y-a.y) - ((double)b.y-a.y)*((double)c.x-a.x);

        static Edge[] MakeEdges(Vector2[] input)
        {
            if (input == null) throw new ArgumentNullException(nameof(input));
            int count = input.Length;
            if (count > 3 && input[0].x == input[count-1].x && input[0].y == input[count-1].y) count--;
            if (count < 3) throw new ArgumentException("A polygon needs at least three distinct vertices.", nameof(input));
            var points = new Vector2[count]; Array.Copy(input,points,count);
            double area2 = 0;
            for (int i=0; i<count; i++)
            {
                if (!Finite(points[i].x) || !Finite(points[i].y))
                    throw new ArgumentException("Polygon coordinates must be finite.", nameof(input));
                for (int j=0; j<i; j++)
                {
                    double dx=(double)points[i].x-points[j].x, dz=(double)points[i].y-points[j].y;
                    if (dx*dx+dz*dz <= MinimumEdgeLength*MinimumEdgeLength)
                        throw new ArgumentException("Polygon has repeated or indistinguishable vertices.", nameof(input));
                }
                if (i>0 && i<count-1) area2 += Cross(points[0],points[i],points[i+1]);
            }
            if (!Finite(area2) || Math.Abs(area2) <= MinimumDoubleArea)
                throw new ArgumentException("Polygon has degenerate projected area.", nameof(input));
            if (area2 < 0) Array.Reverse(points);
            var edges = new Edge[count];
            for (int i=0; i<count; i++)
            {
                Vector2 a=points[i], b=points[(i+1)%count];
                double dx=(double)b.x-a.x, dz=(double)b.y-a.y;
                double length=Math.Sqrt(dx*dx+dz*dz);
                if (length <= MinimumEdgeLength) throw new ArgumentException("Polygon has a degenerate edge.", nameof(input));
                edges[i]=new Edge{x=a.x,z=a.y,nx=-dz/length,nz=dx/length};
                // Every other point must be on this CCW edge's left side. Unlike
                // turn-sign alone, this also rejects self-crossing/star contours.
                for (int j=0; j<count; j++)
                    if (Cross(a,b,points[j]) < 0)
                        throw new ArgumentException("Polygon must be simple, ordered and convex.", nameof(input));
            }
            return edges;
        }

        static Matrix4x4 ReadTransform(Transform transform)
        {
            if (transform == null) throw new ArgumentNullException(nameof(transform));
            Matrix4x4 m=transform.localToWorldMatrix;
            for (int i=0; i<16; i++) if (!Finite(m[i]))
                throw new ArgumentException("Transform matrix must be finite.", nameof(transform));
            if (m.m30!=0 || m.m31!=0 || m.m32!=0 || m.m33!=1)
                throw new ArgumentException("Transform must be affine.", nameof(transform));
            double det=(double)m.m00*((double)m.m11*m.m22-(double)m.m12*m.m21)
                      -(double)m.m01*((double)m.m10*m.m22-(double)m.m12*m.m20)
                      +(double)m.m02*((double)m.m10*m.m21-(double)m.m11*m.m20);
            if (!Finite(det) || det==0) throw new ArgumentException("Transform must be nonsingular.", nameof(transform));
            return m;
        }

        static VertexAttribute TexCoord(int channel) => (VertexAttribute)((int)VertexAttribute.TexCoord0+channel);

        static Channels Read(Mesh source)
        {
            if (source == null) throw new ArgumentNullException(nameof(source));
            if (!source.isReadable) throw new ArgumentException("Source mesh must be readable.", nameof(source));
            if (source.blendShapeCount!=0 || source.bindposes.Length!=0 ||
                source.HasVertexAttribute(VertexAttribute.BlendWeight) || source.HasVertexAttribute(VertexAttribute.BlendIndices))
                throw new ArgumentException("Only static unskinned terrain meshes are supported.", nameof(source));
            foreach (var attr in source.GetVertexAttributes())
                if (attr.attribute!=VertexAttribute.Position && attr.attribute!=VertexAttribute.Normal &&
                    attr.attribute!=VertexAttribute.Tangent && attr.attribute!=VertexAttribute.Color &&
                    ((int)attr.attribute<(int)VertexAttribute.TexCoord0 || (int)attr.attribute>(int)VertexAttribute.TexCoord7))
                    throw new ArgumentException("Unsupported source vertex attribute: "+attr.attribute, nameof(source));
            var positions=source.vertices; var normals=source.normals; var tangents=source.tangents; var colors=source.colors;
            var result=new Channels{normals=source.HasVertexAttribute(VertexAttribute.Normal),tangents=source.HasVertexAttribute(VertexAttribute.Tangent)};
            if (source.HasVertexAttribute(VertexAttribute.Position) && source.GetVertexAttributeDimension(VertexAttribute.Position)!=3)
                throw new ArgumentException("Positions must have three components.", nameof(source));
            if (result.normals && (source.GetVertexAttributeDimension(VertexAttribute.Normal)!=3 || normals.Length!=positions.Length))
                throw new ArgumentException("Malformed normal channel.", nameof(source));
            if (result.tangents && (source.GetVertexAttributeDimension(VertexAttribute.Tangent)!=4 || tangents.Length!=positions.Length))
                throw new ArgumentException("Malformed tangent channel.", nameof(source));
            if (source.HasVertexAttribute(VertexAttribute.Color))
            {
                result.colors=source.GetVertexAttributeDimension(VertexAttribute.Color);
                if (result.colors<1 || result.colors>4 || colors.Length!=positions.Length)
                    throw new ArgumentException("Malformed color channel.", nameof(source));
            }
            var uv=new List<Vector4>[8];
            for (int c=0;c<8;c++)
            {
                uv[c]=new List<Vector4>();
                if (!source.HasVertexAttribute(TexCoord(c))) continue;
                result.uvDimensions[c]=source.GetVertexAttributeDimension(TexCoord(c));
                if (result.uvDimensions[c]<1 || result.uvDimensions[c]>4)
                    throw new ArgumentException("Unsupported UV dimension.", nameof(source));
                source.GetUVs(c,uv[c]);
                if (uv[c].Count!=positions.Length) throw new ArgumentException("Malformed UV channel.", nameof(source));
            }
            Vector4 UV(int c,int i) => result.uvDimensions[c]>0 ? uv[c][i] : Vector4.zero;
            result.vertices=new Vertex[positions.Length];
            for (int i=0;i<positions.Length;i++)
            {
                var vertex=new Vertex{x=positions[i].x,y=positions[i].y,z=positions[i].z,
                    normal=result.normals?normals[i]:Vector3.zero,tangent=result.tangents?tangents[i]:Vector4.zero,
                    color=result.colors>0?colors[i]:Color.clear,
                    u0=UV(0,i),u1=UV(1,i),u2=UV(2,i),u3=UV(3,i),u4=UV(4,i),u5=UV(5,i),u6=UV(6,i),u7=UV(7,i)};
                if (!Finite(positions[i]) || !Finite(vertex.normal) || !Finite(vertex.tangent) ||
                    !Finite(new Vector4(vertex.color.r,vertex.color.g,vertex.color.b,vertex.color.a)))
                    throw new ArgumentException("Nonfinite source vertex attribute.", nameof(source));
                for(int c=0;c<8;c++) if (!Finite(vertex.UV(c)))
                    throw new ArgumentException("Nonfinite source UV.", nameof(source));
                result.vertices[i]=vertex;
            }
            result.triangles=new int[source.subMeshCount][];
            for(int s=0;s<source.subMeshCount;s++)
            {
                if(source.GetTopology(s)!=MeshTopology.Triangles) throw new ArgumentException("All submeshes must use triangle topology.",nameof(source));
                int[] triangles=source.GetTriangles(s); // Includes the source submesh base vertex.
                if(triangles.Length%3!=0) throw new ArgumentException("Malformed triangle index count.",nameof(source));
                foreach(int index in triangles) if(index<0 || index>=positions.Length)
                    throw new ArgumentException("Triangle index outside the vertex buffer.",nameof(source));
                result.triangles[s]=triangles;
            }
            return result;
        }

        static double WorldDistanceSquared(Vertex a,Vertex b,Matrix4x4 m)
        {
            double x=a.x-b.x,y=a.y-b.y,z=a.z-b.z;
            double wx=m.m00*x+m.m01*y+m.m02*z, wy=m.m10*x+m.m11*y+m.m12*z, wz=m.m20*x+m.m21*y+m.m22*z;
            return wx*wx+wy*wy+wz*wz;
        }

        static List<Vertex> Half(List<Vertex> polygon,Edge edge,Matrix4x4 m,bool inside)
        {
            var output=new List<Vertex>(polygon.Count+1);
            if(polygon.Count==0) return output;
            Vertex a=polygon[polygon.Count-1];double da=edge.Distance(a,m);
            bool keepA=inside?da>=0:da<0;
            foreach(Vertex b in polygon)
            {
                double db=edge.Distance(b,m);bool keepB=inside?db>=0:db<0;
                if(keepA!=keepB)
                {
                    double t=da/(da-db);
                    if(!Finite(t)) throw new ArithmeticException("Nonfinite clipping intersection.");
                    output.Add(Vertex.Mix(a,b,Math.Max(0,Math.Min(1,t))));
                }
                if(keepB) output.Add(b);
                a=b;da=db;keepA=keepB;
            }
            for(int i=output.Count-1;i>0;i--)
                if(WorldDistanceSquared(output[i],output[i-1],m)<=DuplicateDistanceSquared) output.RemoveAt(i);
            if(output.Count>1 && WorldDistanceSquared(output[0],output[output.Count-1],m)<=DuplicateDistanceSquared)
                output.RemoveAt(output.Count-1);
            return output;
        }

        static bool Degenerate(Vertex va,Vertex vb,Vertex vc,Matrix4x4 m)
        {
            // Use the final float-quantized local positions: a triangle must remain
            // nondegenerate after being stored, including nonuniform/mirrored transforms.
            Vector3 a=va.Position,b=vb.Position,c=vc.Position;
            double ux=(double)b.x-a.x,uy=(double)b.y-a.y,uz=(double)b.z-a.z;
            double vx=(double)c.x-a.x,vy=(double)c.y-a.y,vz=(double)c.z-a.z;
            double ax=m.m00*ux+m.m01*uy+m.m02*uz, ay=m.m10*ux+m.m11*uy+m.m12*uz, az=m.m20*ux+m.m21*uy+m.m22*uz;
            double bx=m.m00*vx+m.m01*vy+m.m02*vz, by=m.m10*vx+m.m11*vy+m.m12*vz, bz=m.m20*vx+m.m21*vy+m.m22*vz;
            double cx=ay*bz-az*by,cy=az*bx-ax*bz,cz=ax*by-ay*bx;
            return cx*cx+cy*cy+cz*cz<=MinimumDoubleArea*MinimumDoubleArea;
        }

        static void Add(List<Vertex> polygon,List<Vertex> vertices,List<int> indices,Matrix4x4 m)
        {
            for(int k=1;k<polygon.Count-1;k++)
            {
                if(Degenerate(polygon[0],polygon[k],polygon[k+1],m)) continue;
                indices.Add(vertices.Count);vertices.Add(polygon[0]);
                indices.Add(vertices.Count);vertices.Add(polygon[k]);
                indices.Add(vertices.Count);vertices.Add(polygon[k+1]);
            }
        }

        static Mesh Derive(Mesh source,Transform transform,Edge[] edges,bool inside)
        {
            Matrix4x4 matrix=ReadTransform(transform);Channels channels=Read(source);
            var vertices=new List<Vertex>();var submeshes=new int[channels.triangles.Length][];
            for(int sub=0;sub<submeshes.Length;sub++)
            {
                var indices=new List<int>();int[] old=channels.triangles[sub];
                for(int i=0;i<old.Length;i+=3)
                {
                    var remainder=new List<Vertex>{channels.vertices[old[i]],channels.vertices[old[i+1]],channels.vertices[old[i+2]]};
                    foreach(Edge edge in edges)
                    {
                        if(remainder.Count<3) break;
                        if(!inside) Add(Half(remainder,edge,matrix,false),vertices,indices,matrix);
                        remainder=Half(remainder,edge,matrix,true);
                    }
                    if(inside) Add(remainder,vertices,indices,matrix);
                }
                submeshes[sub]=indices.ToArray();
            }
            return Build(source.name+(inside?"_InsideRect":"_OutsideConvex"),vertices,submeshes,channels);
        }

        static void Write(float[] data,ref int cursor,Vector4 value,int dimension)
        {
            for(int i=0;i<dimension;i++) data[cursor++]=value[i];
        }

        static Mesh Build(string name,List<Vertex> vertices,int[][] submeshes,Channels channels)
        {
            // Float32 values retain the source's interpreted attributes and every UV
            // component/dimension (including 1D and optional UV4..7). Original packed
            // storage formats and vertex sharing are intentionally not reproduced.
            var descriptors=new List<VertexAttributeDescriptor>{new VertexAttributeDescriptor(VertexAttribute.Position,VertexAttributeFormat.Float32,3)};
            int stride=3;
            void Channel(VertexAttribute attr,int dimension)
            {
                if(dimension==0)return;
                descriptors.Add(new VertexAttributeDescriptor(attr,VertexAttributeFormat.Float32,dimension));stride+=dimension;
            }
            Channel(VertexAttribute.Normal,channels.normals?3:0);
            Channel(VertexAttribute.Tangent,channels.tangents?4:0);
            Channel(VertexAttribute.Color,channels.colors);
            for(int c=0;c<8;c++)Channel(TexCoord(c),channels.uvDimensions[c]);
            var packed=new float[checked(vertices.Count*stride)];int cursor=0;
            foreach(Vertex v in vertices)
            {
                Vector3 p=v.Position;Write(packed,ref cursor,new Vector4(p.x,p.y,p.z,0),3);
                if(channels.normals)Write(packed,ref cursor,new Vector4(v.normal.x,v.normal.y,v.normal.z,0),3);
                if(channels.tangents)Write(packed,ref cursor,v.tangent,4);
                if(channels.colors>0)Write(packed,ref cursor,new Vector4(v.color.r,v.color.g,v.color.b,v.color.a),channels.colors);
                for(int c=0;c<8;c++)if(channels.uvDimensions[c]>0)Write(packed,ref cursor,v.UV(c),channels.uvDimensions[c]);
            }
            var result=new Mesh{name=name,indexFormat=IndexFormat.UInt32};
            try
            {
                result.SetVertexBufferParams(vertices.Count,descriptors.ToArray());
                if(result.GetVertexBufferStride(0)!=stride*sizeof(float))throw new InvalidOperationException("Unexpected output vertex packing.");
                if(packed.Length>0)result.SetVertexBufferData(packed,0,0,packed.Length,0,MeshUpdateFlags.Default);
                result.subMeshCount=submeshes.Length;
                for(int i=0;i<submeshes.Length;i++)result.SetTriangles(submeshes[i],i,false);
                result.RecalculateBounds();
                // Streaming metrics support UV0/UV1. Higher TexCoord channels
                // remain preserved above; they are not valid native metric indices.
                if(vertices.Count>0)
                    for(int c=0;c<2;c++)if(channels.uvDimensions[c]>=2)result.RecalculateUVDistributionMetric(c);
                return result;
            }
            catch
            {
                UnityEngine.Object.DestroyImmediate(result); // Only this unpublished transient output.
                throw;
            }
        }
    }
}
#endif
