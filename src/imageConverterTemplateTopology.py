"""Preserve native template contacts independently of description translation."""
import numpy as np


def _segments(shape):
    if 'radius' in shape:
        t=np.linspace(0,2*np.pi,129)[:-1]
        points=np.column_stack((np.cos(t),np.sin(t)))*shape['radius']+shape['center']
    elif 'ellipse_axes' in shape:
        t=np.linspace(0,2*np.pi,129)[:-1]
        points=np.column_stack((np.cos(t),np.sin(t)))@shape['ellipse_axes']+shape['center']
    else:
        points=shape['points']
    return list(zip(points,np.roll(points,-1,axis=0))) if len(points)>2 else [(points[0],points[1])]


def _contacts(left,right,tolerance):
    left,right=np.asarray(left),np.asarray(right)
    a,b=left[:,0,None,:],left[:,1,None,:]
    c,d=right[None,:,0,:],right[None,:,1,:]
    def cross(u,v): return u[...,0]*v[...,1]-u[...,1]*v[...,0]
    u,v=b-a,d-c
    determinant=cross(u,v)
    denominator=np.where(abs(determinant)>1e-12,determinant,1.)
    t,s=cross(c-a,v)/denominator,cross(c-a,u)/denominator
    if np.any((abs(determinant)>1e-12)&(t>=0)&(t<=1)&(s>=0)&(s<=1)): return True
    def point(p,x,y):
        delta=y-x
        t=np.clip(np.sum((p-x)*delta,axis=-1)/np.maximum(1e-20,np.sum(delta*delta,axis=-1)),0,1)
        return np.linalg.norm(p-x-t[...,None]*delta,axis=-1)
    return bool(any(np.any(dist<=tolerance) for dist in
                    (point(a,c,d),point(b,c,d),point(c,a,b),point(d,a,b))))


def _graph(svg,width,height):
    from src.iCCModules.imageCompositeConverterDescriptionScene import native_scene_geometry
    shapes=[s for s in native_scene_geometry(svg,viewport=(width,height),ignore_canvas_background=True)
            if s.get('paint_visible',True)]
    if not shapes or len(shapes)>20: raise ValueError('unsupported_template_topology')
    segments=[_segments(s) for s in shapes]
    # Geometry is in displayed pixels; stroke tensors include transforms.
    radii=[.5*float(np.sqrt(max(0,np.linalg.eigvalsh(s['stroke_tensor']).max())))
           if s.get('paint',{}).get('stroke','none')!='none' else 0. for s in shapes]
    graph=np.zeros((len(shapes),len(shapes)),dtype=bool)
    for i in range(len(shapes)):
        for j in range(i):
            tolerance=radii[i]+radii[j]+.1
            contact=_contacts(segments[i],segments[j],tolerance)
            graph[i,j]=graph[j,i]=contact
    return shapes,graph


class TemplateTopology:
    def __init__(self,svg,width,height):
        self.width,self.height=width,height
        try:
            self.shapes,self.graph=_graph(svg,width,height)
        except (ValueError,KeyError,TypeError):
            self.shapes,self.graph=None,None

    def error(self,svg):
        # Unsupported native encodings retain the existing inventory/image gates.
        if self.shapes is None: return ''
        try:
            shapes,graph=_graph(svg,self.width,self.height)
        except (ValueError,KeyError,TypeError): return 'template_topology:unverifiable_candidate'
        if len(shapes)!=len(self.shapes): return 'template_topology:changed_parts'
        choices={i:[j for j,s in enumerate(shapes) if s['kinds'] & old['kinds'] and
                    graph[j].sum()>=self.graph[i].sum()] for i,old in enumerate(self.shapes)}
        order=sorted(choices,key=lambda i:len(choices[i]))
        mapping={};used=set();visits=0
        def assign(depth):
            nonlocal visits
            visits+=1
            if visits>10000: return False
            if depth==len(order): return True
            i=order[depth]
            for j in choices[i]:
                if j in used or any(self.graph[i,k] and not graph[j,v] for k,v in mapping.items()): continue
                mapping[i]=j;used.add(j)
                if assign(depth+1): return True
                used.remove(j);del mapping[i]
            return False
        return '' if assign(0) else 'template_topology:broken_contacts'
