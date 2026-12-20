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
    if not left or not right: return False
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


def _opaque_fill(shape):
    fill=shape.get('paint',{}).get('fill','none').casefold()
    return (fill not in {'none','transparent'} and not fill.startswith('url(')
            and shape.get('fill_opacity',1.)>=1.
            and not fill.startswith(('rgba(', 'hsla('))
            and (not fill.startswith('#') or len(fill) in {4,7}))


def _point_inside(point,edges):
    a,b=edges[:,0],edges[:,1]
    x,y=point
    crossing=(a[:,1]>y)!=(b[:,1]>y)
    denominator=np.where(crossing,b[:,1]-a[:,1],1.)
    return bool(np.count_nonzero(crossing & (x<a[:,0]+(y-a[:,1])*(b[:,0]-a[:,0])/denominator))%2)


def _outside_segments(segment,closed):
    """Clip a straight connector's centreline against a later opaque fill."""
    edges=np.asarray(_segments(closed))
    if len(edges)<3: return [segment]
    a,b=np.asarray(segment)
    u=b-a
    c,d=edges[:,0],edges[:,1]
    v=d-c
    def cross(x,y): return x[...,0]*y[...,1]-x[...,1]*y[...,0]
    denominator=cross(u,v)
    safe=np.where(abs(denominator)>1e-12,denominator,1.)
    t,s=cross(c-a,v)/safe,cross(c-a,u)/safe
    hits=t[(abs(denominator)>1e-12)&(t>=0)&(t<=1)&(s>=0)&(s<=1)]
    stops=sorted(set([0.,1.,*hits.tolist()]))
    return [(a+lo*u,a+hi*u) for lo,hi in zip(stops,stops[1:])
            if hi-lo>1e-12 and not _point_inside(a+(lo+hi)*.5*u,edges)]


def _graph(svg,width,height):
    from src.iCCModules.imageCompositeConverterDescriptionScene import native_scene_geometry
    shapes=[s for s in native_scene_geometry(svg,viewport=(width,height),ignore_canvas_background=True,split_open_paths=True)
            if s.get('paint_visible',True)]
    if not shapes or len(shapes)>20: raise ValueError('unsupported_template_topology')
    segments=[_segments(s) for s in shapes]
    for i,shape in enumerate(shapes):
        if 'line' not in shape['kinds'] or len(shape.get('points',[]))!=2:
            continue
        for closed in shapes[i+1:]:
            if 'line' not in closed['kinds'] and 'text' not in closed['kinds'] and _opaque_fill(closed):
                segments[i]=[part for segment in segments[i] for part in _outside_segments(segment,closed)]
    # Geometry is in displayed pixels; stroke tensors include transforms.
    radii=[.5*float(np.sqrt(max(0,np.linalg.eigvalsh(s['stroke_tensor']).max())))
           if s.get('paint',{}).get('stroke','none')!='none' else 0. for s in shapes]
    # A butt cap has no ink beyond its endpoint. The old capsule distance
    # added half the stroke width in every direction and hid visible gaps.
    # Expand straight strokes into their transformed footprint instead.
    for i,shape in enumerate(shapes):
        points=shape.get('points',[])
        if 'line' not in shape['kinds'] or len(points)!=2 or not radii[i]:
            continue
        cap=shape.get('paint',{}).get('stroke-linecap','butt')
        if cap not in {'butt','square'}:
            continue  # Round caps retain the capsule distance.
        direction=points[1]-points[0]
        length=np.linalg.norm(direction)
        if length<=1e-12:
            continue
        unit=direction/length
        normal=np.array([-unit[1],unit[0]])
        tensor=shape['stroke_tensor']
        thickness=float(normal@tensor@normal)
        if thickness<=1e-20:
            continue
        offset=tensor@normal/(2*np.sqrt(thickness))
        extension=(unit*np.sqrt(max(0,float(np.linalg.det(tensor)))/thickness)/2
                   if cap=='square' else np.zeros(2))
        footprint=[]
        for a,b in segments[i]:
            corners=[a-extension+offset,b+extension+offset,b+extension-offset,a-extension-offset]
            footprint.extend(zip(corners,np.roll(corners,-1,axis=0)))
        segments[i]=footprint
        radii[i]=0.
    graph=np.zeros((len(shapes),len(shapes)),dtype=bool)
    for i in range(len(shapes)):
        for j in range(i):
            tolerance=radii[i]+radii[j]+.1
            contact=_contacts(segments[i],segments[j],tolerance)
            graph[i,j]=graph[j,i]=contact
    return shapes,graph


def _inside_endpoint(line, closed, tolerance):
    """Which segment endpoints lie visibly beyond a closed contour's stroke?"""
    if len(line.get('points', [])) != 2 or 'line' not in line['kinds']:
        return None
    if 'line' in closed['kinds'] or 'text' in closed['kinds']:
        return None
    edges = np.asarray(_segments(closed))
    vertices = edges[:, 0]
    if len(vertices) < 3:
        return None
    result = []
    direction = line['points'][1]-line['points'][0]
    length = np.linalg.norm(direction)
    unit = direction/max(length,1e-20)
    transverse = np.array([-unit[1],unit[0]])
    tensor = line.get('stroke_tensor',np.zeros((2,2)))
    if line.get('paint',{}).get('stroke','none')=='none':
        tensor = np.zeros((2,2))
    thickness = float(transverse@tensor@transverse)
    offset = tensor@transverse/(2*np.sqrt(thickness)) if thickness>1e-20 else np.zeros(2)
    cap = line.get('paint',{}).get('stroke-linecap','butt')
    for point in line['points']:
        a, b = edges[:, 0], edges[:, 1]
        delta = b-a
        t = np.clip(np.sum((point-a)*delta, axis=1)/np.maximum(1e-20,np.sum(delta*delta,axis=1)),0,1)
        vectors = point-a-t[:,None]*delta
        distances = np.linalg.norm(vectors,axis=1)
        nearest = int(np.argmin(distances))
        distance = distances[nearest]
        normal = vectors[nearest]/max(distance,1e-20)
        if cap in {'butt','square'}:
            extent = abs(float(normal@offset))
            if cap=='square' and thickness>1e-20:
                extension = unit*np.sqrt(max(0.,float(np.linalg.det(tensor)))/thickness)/2
                extent += abs(float(normal@extension))
        else:
            extent = .5*np.sqrt(max(0.,float(normal@tensor@normal)))
        inside = _point_inside(point,edges)
        result.append(bool(inside and distance>tolerance+extent))
    return tuple(sorted(result))


def _endpoint_attachments(shapes):
    attachments = {}
    radii = [0.5*float(np.sqrt(max(0,np.linalg.eigvalsh(s['stroke_tensor']).max())))
             if s.get('paint',{}).get('stroke','none')!='none' else 0. for s in shapes]
    for i,line in enumerate(shapes):
        if 'line' not in line['kinds'] or len(line.get('points',[]))!=2:
            continue
        for j,closed in enumerate(shapes):
            if i == j or 'line' in closed['kinds'] or 'text' in closed['kinds']:
                continue
            role = _inside_endpoint(line,closed,radii[j]+.1)
            if role is not None:
                # A connector drawn underneath an opaque panel may end well
                # inside it without painting through its visible surface.
                if i<j and _opaque_fill(closed):
                    role=(False,False)
                attachments[i,j] = role
    return attachments


def _parallel_pairs(left,right,tolerance):
    """Count parallel straight native edges; shared affine transforms preserve them."""
    if any('radius' in shape or 'ellipse_axes' in shape for shape in (left,right)):
        return 0
    def directions(shape):
        edges=np.asarray(_segments(shape))
        vectors=edges[:,1]-edges[:,0]
        lengths=np.linalg.norm(vectors,axis=1)
        return vectors[lengths>1e-8]/lengths[lengths>1e-8,None]
    a,b=directions(left),directions(right)
    cross=a[:,None,0]*b[None,:,1]-a[:,None,1]*b[None,:,0]
    return int(np.count_nonzero(abs(cross)<=tolerance))


class TemplateTopology:
    def __init__(self,svg,width,height):
        self.width,self.height=width,height
        try:
            self.shapes,self.graph=_graph(svg,width,height)
            self.attachments=_endpoint_attachments(self.shapes)
            self.parallels={(i,j):_parallel_pairs(a,b,1e-6)
                            for i,a in enumerate(self.shapes) for j,b in enumerate(self.shapes) if i<j}
        except (ValueError,KeyError,TypeError):
            self.shapes,self.graph=None,None

    def error(self,svg):
        # Unsupported native encodings retain the existing inventory/image gates.
        if self.shapes is None: return ''
        try:
            shapes,graph=_graph(svg,self.width,self.height)
        except (ValueError,KeyError,TypeError): return 'template_topology:unverifiable_candidate'
        # A partial start must not lock the search to its missing inventory.
        # Match every original part injectively; additional parts are subject
        # to the caller's description inventory gates.
        if len(shapes)<len(self.shapes): return 'template_topology:changed_parts'
        attachments=_endpoint_attachments(shapes)
        parallels={(i,j):_parallel_pairs(a,b,.01)
                   for i,a in enumerate(shapes) for j,b in enumerate(shapes) if i<j}
        choices={i:[j for j,s in enumerate(shapes) if s['kinds'] & old['kinds'] and
                    ('text' not in old['kinds'] or s.get('label')==old.get('label')) and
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
                # Preserve exact inter-part alignments from the active template.
                # A mirrored pair alone can still tilt both outer edges. Pairing
                # their straight edges with the shaft prevents that deformation
                # while allowing a shared rotation, translation or affine fit.
                if any(parallels.get(tuple(sorted((j,v))),0)<self.parallels.get(tuple(sorted((i,k))),0)
                       for k,v in mapping.items()):
                    continue
                # Endpoint roles are independent of IDs, vertex order and a
                # shared transform. A boundary connector must not become a
                # visible segment ending inside an unrelated filled part.
                # Removing an existing intrusion is a repair, not a topology
                # violation. Only newly visible interior endpoints are barred.
                if any(sum(attachments.get((c,d)) or ()) > sum(self.attachments.get((a,b)) or ())
                       for k,v in mapping.items()
                       for a,b,c,d in ((i,k,j,v),(k,i,v,j))):
                    continue
                mapping[i]=j;used.add(j)
                if assign(depth+1): return True
                used.remove(j);del mapping[i]
            return False
        return '' if assign(0) else 'template_topology:broken_contacts'
